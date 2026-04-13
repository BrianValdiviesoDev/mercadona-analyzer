"""
main.py
Orquestador del tracker de tickets Mercadona.

Uso:
  # Importar histórico completo desde Gmail
  python main.py --gmail

  # Procesar un PDF concreto
  python main.py --file ticket.pdf

  # Procesar todos los PDFs de un directorio
  python main.py --dir ./pdfs

  # Ver resumen de la BD actual
  python main.py --stats
"""

import argparse
import sys
from pathlib import Path

import db
import pdf_parser


def process_pdf(pdf_path: str, db_path: str = None) -> None:
    print(f"  Procesando: {pdf_path}")
    try:
        ticket = pdf_parser.parse(pdf_path)
        inserted = db.insert_ticket(ticket, db_path)
        if inserted:
            print(f"  ✓ Insertado — {ticket.date.strftime('%d/%m/%Y')} | "
                  f"{len(ticket.items)} productos | {ticket.total:.2f}€")
        else:
            print(f"  → Ya existía — saltado (idempotente)")
    except Exception as e:
        print(f"  ✗ Error: {e}")


def cmd_file(args):
    db.init_db()
    process_pdf(args.file)


def cmd_dir(args):
    db.init_db()
    pdfs = list(Path(args.dir).glob("*.pdf"))
    print(f"Encontrados {len(pdfs)} PDFs en {args.dir}")
    for pdf in sorted(pdfs):
        process_pdf(str(pdf))
    print(f"\nTotal tickets en BD: {db.ticket_count()}")


def cmd_gmail(args):
    from gmail_extractor import download_all_tickets
    db.init_db()
    print("Conectando a Gmail...")
    count_new = 0
    for pdf_path in download_all_tickets():
        ticket = pdf_parser.parse(str(pdf_path))
        if db.insert_ticket(ticket):
            count_new += 1
            print(f"  ✓ {ticket.date.strftime('%d/%m/%Y')} | {ticket.total:.2f}€")
        else:
            print(f"  → Ya existía: {pdf_path.name}")

    print(f"\nNuevos tickets insertados: {count_new}")
    print(f"Total tickets en BD: {db.ticket_count()}")


def cmd_stats(args):
    conn = db.get_connection()
    print("\n=== RESUMEN DE LA BASE DE DATOS ===\n")

    total_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    total_gasto = conn.execute("SELECT SUM(total) FROM tickets").fetchone()[0] or 0
    print(f"Tickets totales:   {total_tickets}")
    print(f"Gasto total:       {total_gasto:.2f}€")

    print("\n--- Gasto por mes ---")
    rows = conn.execute("""
        SELECT strftime('%Y-%m', date) as mes, COUNT(*) as visitas, SUM(total) as gasto
        FROM tickets
        GROUP BY mes
        ORDER BY mes DESC
        LIMIT 12
    """).fetchall()
    for r in rows:
        print(f"  {r['mes']}   {r['visitas']} visitas   {r['gasto']:.2f}€")

    print("\n--- Top 10 productos por gasto total ---")
    rows = conn.execute("""
        SELECT name, COUNT(*) as veces, SUM(total_price) as gasto_total
        FROM items
        GROUP BY name
        ORDER BY gasto_total DESC
        LIMIT 10
    """).fetchall()
    for r in rows:
        print(f"  {r['name']:<30} {r['veces']:>3}x   {r['gasto_total']:.2f}€")

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Tracker de tickets Mercadona")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--gmail", action="store_true", help="Importar histórico desde Gmail")
    group.add_argument("--file", metavar="PDF", help="Procesar un PDF concreto")
    group.add_argument("--dir",  metavar="DIR", help="Procesar todos los PDFs de un directorio")
    group.add_argument("--stats", action="store_true", help="Ver resumen de la BD")

    args = parser.parse_args()

    if args.gmail:
        cmd_gmail(args)
    elif args.file:
        cmd_file(args)
    elif args.dir:
        cmd_dir(args)
    elif args.stats:
        cmd_stats(args)


if __name__ == "__main__":
    main()
