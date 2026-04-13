"""
db.py
Conexión a PostgreSQL e inserción idempotente de tickets + upsert de alimentos.
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from pdf_parser import Ticket

DEFAULT_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mercadona:mercadona@localhost:5432/mercadona"
)


def get_engine(db_url: str = None) -> Engine:
    return create_engine(db_url or DEFAULT_DB_URL)


def init_db(engine: Engine = None) -> None:
    """Crea las tablas e índices si no existen."""
    eng = engine or get_engine()
    with eng.begin() as conn:
        conn.execute(text('CREATE EXTENSION IF NOT EXISTS "pgcrypto"'))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tickets (
                id              TEXT          PRIMARY KEY,
                invoice_number  TEXT          NOT NULL,
                date            TIMESTAMPTZ   NOT NULL,
                store_address   TEXT,
                store_city      TEXT,
                total           NUMERIC(10,2) NOT NULL,
                raw_pdf_path    TEXT,
                created_at      TIMESTAMPTZ   DEFAULT now()
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS alimentos (
                id                        BIGSERIAL     PRIMARY KEY,
                name                      TEXT          UNIQUE NOT NULL,
                primera_compra            TIMESTAMPTZ   NOT NULL,
                ultima_compra             TIMESTAMPTZ   NOT NULL,
                ultimo_precio             NUMERIC(8,2),
                precio_mas_alto           NUMERIC(8,2),
                precio_mas_bajo           NUMERIC(8,2),
                precio_medio              NUMERIC(8,2),
                unidades_compradas        NUMERIC(10,3),
                unidades_medias_ticket    NUMERIC(8,3),
                unidades_medias_mensuales NUMERIC(8,3),
                frecuencia_media_dias     NUMERIC(8,1),
                categoria                 TEXT,
                updated_at                TIMESTAMPTZ   DEFAULT now()
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS items (
                id          BIGSERIAL     PRIMARY KEY,
                ticket_id   TEXT          NOT NULL REFERENCES tickets(id),
                food_id     BIGINT        REFERENCES alimentos(id),
                name        TEXT          NOT NULL,
                quantity    NUMERIC(8,3)  NOT NULL,
                unit_price  NUMERIC(8,2),
                total_price NUMERIC(8,2)  NOT NULL
            )
        """))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_items_ticket_id ON items(ticket_id)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_items_food_id   ON items(food_id)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_items_name      ON items(name)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_tickets_date    ON tickets(date)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_alimentos_name  ON alimentos(name)"))
        # Migración: añadir ultima_compra si la tabla ya existe sin ese campo
        conn.execute(text("""
            ALTER TABLE alimentos
                ADD COLUMN IF NOT EXISTS ultima_compra TIMESTAMPTZ
        """))
        conn.execute(text("""
            UPDATE alimentos a
            SET ultima_compra = (
                SELECT MAX(t.date)
                FROM items i
                JOIN tickets t ON t.id = i.ticket_id
                WHERE i.name = a.name
            )
            WHERE ultima_compra IS NULL
        """))


def insert_ticket(ticket: Ticket, engine: Engine = None) -> bool:
    """
    Inserta un ticket y sus items. Hace upsert de alimentos por cada item.
    Retorna True si el ticket es nuevo, False si ya existía.
    """
    eng = engine or get_engine()

    with eng.begin() as conn:
        existing = conn.execute(
            text("SELECT id FROM tickets WHERE id = :id"),
            {"id": ticket.ticket_id},
        ).fetchone()

        if existing:
            return False

        conn.execute(
            text("""
                INSERT INTO tickets (id, invoice_number, date, store_address, store_city, total, raw_pdf_path)
                VALUES (:id, :invoice_number, :date, :store_address, :store_city, :total, :raw_pdf_path)
            """),
            {
                "id":             ticket.ticket_id,
                "invoice_number": ticket.invoice_number,
                "date":           ticket.date.isoformat(),
                "store_address":  ticket.store_address,
                "store_city":     ticket.store_city,
                "total":          ticket.total,
                "raw_pdf_path":   ticket.raw_pdf_path,
            },
        )

        for item in ticket.items:
            # Upsert alimento: LEAST garantiza que primera_compra
            # siempre apunta a la fecha más antigua conocida,
            # independientemente del orden de ingesta de los PDFs.
            result = conn.execute(
                text("""
                    INSERT INTO alimentos (name, primera_compra, ultima_compra)
                    VALUES (:name, :fecha, :fecha)
                    ON CONFLICT (name) DO UPDATE
                        SET primera_compra = LEAST(alimentos.primera_compra, EXCLUDED.primera_compra),
                            ultima_compra  = GREATEST(alimentos.ultima_compra, EXCLUDED.ultima_compra)
                    RETURNING id
                """),
                {"name": item.name, "fecha": ticket.date.isoformat()},
            )
            food_id = result.fetchone()[0]

            conn.execute(
                text("""
                    INSERT INTO items (ticket_id, food_id, name, quantity, unit_price, total_price)
                    VALUES (:ticket_id, :food_id, :name, :quantity, :unit_price, :total_price)
                """),
                {
                    "ticket_id":   ticket.ticket_id,
                    "food_id":     food_id,
                    "name":        item.name,
                    "quantity":    item.quantity,
                    "unit_price":  item.unit_price,
                    "total_price": item.total_price,
                },
            )

        return True


def ticket_count(engine: Engine = None) -> int:
    eng = engine or get_engine()
    with eng.connect() as conn:
        return conn.execute(text("SELECT COUNT(*) FROM tickets")).scalar()