-- schema.sql
-- Schema completo para mercadona-tracker en PostgreSQL.
-- Ejecutar una sola vez: psql -U mercadona -d mercadona -f schema.sql

-- ── Extensiones ───────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "pgcrypto";  -- para gen_random_uuid si se necesita

-- ── Tablas ────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS tickets (
    id              TEXT        PRIMARY KEY,          -- SHA-256 del PDF
    invoice_number  TEXT        NOT NULL,
    date            TIMESTAMPTZ NOT NULL,
    store_address   TEXT,
    store_city      TEXT,
    total           NUMERIC(10,2) NOT NULL,
    raw_pdf_path    TEXT,
    created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS alimentos (
    id                          BIGSERIAL   PRIMARY KEY,
    name                        TEXT        UNIQUE NOT NULL,
    primera_compra              TIMESTAMPTZ NOT NULL,
    ultima_compra               TIMESTAMPTZ NOT NULL,
    -- métricas (null hasta que corra el job de analytics)
    ultimo_precio               NUMERIC(8,2),
    precio_mas_alto             NUMERIC(8,2),
    precio_mas_bajo             NUMERIC(8,2),
    precio_medio                NUMERIC(8,2),
    unidades_compradas          NUMERIC(10,3),
    unidades_medias_ticket      NUMERIC(8,3),
    unidades_medias_mensuales   NUMERIC(8,3),
    frecuencia_media_dias       NUMERIC(8,1),
    categoria                   TEXT,
    updated_at                  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS items (
    id          BIGSERIAL   PRIMARY KEY,
    ticket_id   TEXT        NOT NULL REFERENCES tickets(id),
    food_id     BIGINT      REFERENCES alimentos(id),   -- nullable hasta resolución
    name        TEXT        NOT NULL,
    quantity    NUMERIC(8,3) NOT NULL,
    unit_price  NUMERIC(8,2),
    total_price NUMERIC(8,2) NOT NULL
);

-- ── Índices ───────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_items_ticket_id  ON items(ticket_id);
CREATE INDEX IF NOT EXISTS idx_items_food_id    ON items(food_id);
CREATE INDEX IF NOT EXISTS idx_items_name       ON items(name);
CREATE INDEX IF NOT EXISTS idx_tickets_date     ON tickets(date);
CREATE INDEX IF NOT EXISTS idx_alimentos_name   ON alimentos(name);
