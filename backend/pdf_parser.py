"""
pdf_parser.py
Extrae datos estructurados de un ticket PDF de Mercadona.
"""

import re
import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
import pdfplumber


@dataclass
class TicketItem:
    name: str
    quantity: float
    unit_price: Optional[float]
    total_price: float


@dataclass
class Ticket:
    ticket_id: str           # SHA-256 del PDF (idempotencia)
    invoice_number: str      # FACTURA SIMPLIFICADA
    date: datetime
    store_address: str
    store_city: str
    total: float
    items: list[TicketItem] = field(default_factory=list)
    raw_pdf_path: str = ""


# Líneas a ignorar durante el parseo de items
_SKIP_PATTERNS = [
    re.compile(r'^ENTRADA\s+\d+:\d+', re.IGNORECASE),
    re.compile(r'^TOTAL\s*\(', re.IGNORECASE),
    re.compile(r'^TARJETA\s+BANCARIA', re.IGNORECASE),
    re.compile(r'^IVA\s+BASE', re.IGNORECASE),
    re.compile(r'^\d+%\s+\d'),        # filas IVA: "4% 14,16 ..."
    re.compile(r'^TOTAL\s+\d'),        # fila total IVA
    re.compile(r'^TARJ\.\s+BANCARIA', re.IGNORECASE),
    re.compile(r'^N\.C:', re.IGNORECASE),
    re.compile(r'^AID:', re.IGNORECASE),
    re.compile(r'^Verificado', re.IGNORECASE),
    re.compile(r'^Importe:', re.IGNORECASE),
    re.compile(r'^SE ADMITEN', re.IGNORECASE),
    re.compile(r'^DISPONE', re.IGNORECASE),
    re.compile(r'^PARA RETIRAR', re.IGNORECASE),
    re.compile(r'^Descripci', re.IGNORECASE),   # cabecera de columnas
]

# Línea de item: qty  NOMBRE [p.unit]  importe
# Qty puede ser entero o decimal (ej: 0,750 para peso)
_ITEM_RE = re.compile(
    r'^(\d+(?:[,.]\d+)?)\s+'        # cantidad
    r'(.+?)\s+'                      # nombre (no greedy)
    r'(?:(\d+[,.]\d+)\s+)?'         # precio unitario (opcional)
    r'(\d+[,.]\d+)$'                 # importe total
)


def _to_float(s: str) -> float:
    """Convierte '1.234,56' o '1,56' a float."""
    return float(s.replace('.', '').replace(',', '.'))


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def parse(pdf_path: str) -> Ticket:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {pdf_path}")

    ticket_id = _sha256(pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)

    lines = [l.strip() for l in text.splitlines() if l.strip()]

    # --- Cabecera ---
    store_address = lines[1] if len(lines) > 1 else ""
    store_city_line = lines[2] if len(lines) > 2 else ""
    store_city = re.sub(r'^\d{5}\s+', '', store_city_line).strip()

    # Fecha y hora: "12/03/2026 19:27 OP: 1748714"
    date = datetime.now()
    invoice_number = ""
    for line in lines:
        m = re.search(r'(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2})', line)
        if m:
            date = datetime.strptime(f"{m.group(1)} {m.group(2)}", "%d/%m/%Y %H:%M")
        m2 = re.search(r'FACTURA SIMPLIFICADA:\s*([\w\-]+)', line, re.IGNORECASE)
        if m2:
            invoice_number = m2.group(1)

    # Total
    total = 0.0
    for line in lines:
        m = re.match(r'TOTAL\s*\(€\)\s+([\d,.]+)', line, re.IGNORECASE)
        if m:
            total = _to_float(m.group(1))
            break

    # --- Items ---
    # Zona de items: entre "Descripción P. Unit Importe" y "ENTRADA"
    in_items = False
    items: list[TicketItem] = []

    for line in lines:
        if re.match(r'^Descripci', line, re.IGNORECASE):
            in_items = True
            continue
        if re.match(r'^ENTRADA\s+\d', line, re.IGNORECASE):
            in_items = False
            continue

        if not in_items:
            continue

        if any(p.match(line) for p in _SKIP_PATTERNS):
            continue

        m = _ITEM_RE.match(line)
        if m:
            qty = _to_float(m.group(1))
            name = m.group(2).strip()
            unit_price = _to_float(m.group(3)) if m.group(3) else None
            total_price = _to_float(m.group(4))

            # Ignorar líneas no-producto como PARKING (precio 0)
            # pero sí guardarlas si quieres, solo las excluimos del análisis
            if name.upper() == "PARKING":
                continue

            items.append(TicketItem(
                name=name,
                quantity=qty,
                unit_price=unit_price,
                total_price=total_price,
            ))
        else:
            # Línea que no matchea — loguear para debug
            print(f"  [WARN] Línea no parseada: {repr(line)}")

    return Ticket(
        ticket_id=ticket_id,
        invoice_number=invoice_number,
        date=date,
        store_address=store_address,
        store_city=store_city,
        total=total,
        items=items,
        raw_pdf_path=str(path.resolve()),
    )
