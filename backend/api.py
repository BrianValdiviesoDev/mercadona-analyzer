"""
api.py
FastAPI REST API para Mercadona Tracker.
"""

import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

DEFAULT_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mercadona:mercadona@localhost:5432/mercadona"
)

app = FastAPI(title="Mercadona Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

_engine: Optional[Engine] = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(DEFAULT_DB_URL)
    return _engine


# ── Schemas ───────────────────────────────────────────────────────────────────

class TicketRow(BaseModel):
    id: str
    invoice_number: str
    date: str
    store_address: Optional[str]
    store_city: Optional[str]
    total: float
    item_count: int


class ItemRow(BaseModel):
    id: int
    name: str
    quantity: float
    unit_price: Optional[float]
    total_price: float


class TicketDetail(BaseModel):
    id: str
    invoice_number: str
    date: str
    store_address: Optional[str]
    store_city: Optional[str]
    total: float
    items: list[ItemRow]


class AlimentoRow(BaseModel):
    id: int
    name: str
    primera_compra: str
    ultima_compra: Optional[str]
    ultimo_precio: Optional[float]
    precio_mas_alto: Optional[float]
    precio_mas_bajo: Optional[float]
    precio_medio: Optional[float]
    unidades_compradas: Optional[float]
    frecuencia_media_dias: Optional[float]
    categoria: Optional[str]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/tickets", response_model=list[TicketRow])
def list_tickets():
    eng = get_engine()
    with eng.connect() as conn:
        rows = conn.execute(text("""
            SELECT
                t.id,
                t.invoice_number,
                to_char(t.date AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS date,
                t.store_address,
                t.store_city,
                t.total::float,
                COUNT(i.id)::int AS item_count
            FROM tickets t
            LEFT JOIN items i ON i.ticket_id = t.id
            GROUP BY t.id
            ORDER BY t.date DESC
        """)).mappings().all()
    return [dict(r) for r in rows]


@app.get("/api/tickets/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: str):
    eng = get_engine()
    with eng.connect() as conn:
        ticket = conn.execute(text("""
            SELECT
                id,
                invoice_number,
                to_char(date AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS date,
                store_address,
                store_city,
                total::float
            FROM tickets
            WHERE id = :id
        """), {"id": ticket_id}).mappings().fetchone()

        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket no encontrado")

        items = conn.execute(text("""
            SELECT id, name, quantity::float, unit_price::float, total_price::float
            FROM items
            WHERE ticket_id = :id
            ORDER BY id
        """), {"id": ticket_id}).mappings().all()

    return {**dict(ticket), "items": [dict(i) for i in items]}


@app.get("/api/alimentos", response_model=list[AlimentoRow])
def list_alimentos():
    eng = get_engine()
    with eng.connect() as conn:
        rows = conn.execute(text("""
            SELECT
                id,
                name,
                to_char(primera_compra AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS primera_compra,
                to_char(ultima_compra  AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS ultima_compra,
                ultimo_precio::float,
                precio_mas_alto::float,
                precio_mas_bajo::float,
                precio_medio::float,
                unidades_compradas::float,
                frecuencia_media_dias::float,
                categoria
            FROM alimentos
            ORDER BY name
        """)).mappings().all()
    return [dict(r) for r in rows]
