"""
categorize.py
Categoriza los alimentos de la tabla usando Claude.

Estrategia:
- Carga los alimentos sin categoría (o todos con --force)
- Recoge las categorías ya existentes en la BD para que el LLM las reutilice
- Manda todos los nombres en un solo batch → respuesta JSON
- Normaliza (title case) y guarda en BD

Uso:
  python categorize.py                          # solo los NULL
  python categorize.py --force                  # todos, sobreescribe
  python categorize.py --dry-run                # imprime sin guardar
  python categorize.py --batch-size 100         # controla el tamaño del batch (default: 200)

Variables de entorno:
  ANTHROPIC_API_KEY   (requerida)
  DATABASE_URL        (opcional, default: postgresql://mercadona:mercadona@localhost:5432/mercadona)
"""

import argparse
import json
import os
import re

import anthropic
from sqlalchemy import create_engine, text

DEFAULT_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mercadona:mercadona@localhost:5432/mercadona",
)
DEFAULT_BATCH_SIZE = 200


# ── Carga de datos ────────────────────────────────────────────────────────────

def load_uncategorized(engine, force: bool) -> list[dict]:
    """Devuelve lista de {id, name} a categorizar."""
    where = "" if force else "WHERE categoria IS NULL"
    with engine.connect() as conn:
        rows = conn.execute(
            text(f"SELECT id, name FROM alimentos {where} ORDER BY name")
        ).fetchall()
    return [{"id": row[0], "name": row[1]} for row in rows]


def load_existing_categories(engine) -> list[str]:
    """Devuelve las categorías ya usadas en la BD, para que el LLM las reutilice."""
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT DISTINCT categoria
                FROM alimentos
                WHERE categoria IS NOT NULL
                ORDER BY categoria
            """)
        ).fetchall()
    return [row[0] for row in rows]


# ── Llamada al LLM ────────────────────────────────────────────────────────────

def build_prompt(names: list[str], existing_categories: list[str]) -> str:
    existing_block = ""
    if existing_categories:
        cats = "\n".join(f"  - {c}" for c in existing_categories)
        existing_block = f"""
Categorías ya en uso en la base de datos (reutilízalas si encajan, no inventes variantes):
{cats}

"""

    names_block = "\n".join(f"  - {n}" for n in names)

    return f"""Eres un asistente de clasificación de productos de supermercado.
Tu tarea es asignar una categoría a cada producto de la lista.

Reglas:
1. La categoría debe ser concisa (1-3 palabras), en español, en Title Case.
2. Agrupa productos similares bajo la misma categoría.
3. Si alguna de las categorías ya existentes encaja bien, úsala exactamente igual.
4. Solo propón una categoría nueva si ninguna existente encaja.
5. Responde ÚNICAMENTE con un objeto JSON válido: un objeto donde cada clave es
   el nombre exacto del producto y el valor es la categoría asignada.
   Sin texto adicional, sin bloques de código, sin explicaciones.

{existing_block}Productos a categorizar:
{names_block}"""


def call_llm(names: list[str], existing_categories: list[str]) -> dict[str, str]:
    """
    Llama a Claude con el batch completo.
    Devuelve un dict {nombre_producto: categoria}.
    """
    client = anthropic.Anthropic()

    prompt = build_prompt(names, existing_categories)

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Limpiar posibles bloques de código que el LLM añada
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"El LLM no devolvió JSON válido:\n{raw}\n\nError: {e}")

    return result


def normalize_category(cat: str) -> str:
    """Title case + strip."""
    return cat.strip().title()


# ── Escritura en BD ───────────────────────────────────────────────────────────

def save_categories(engine, updates: list[dict]) -> int:
    """
    updates: lista de {id, name, categoria}
    Retorna el número de filas actualizadas.
    """
    with engine.begin() as conn:
        updated = 0
        for row in updates:
            result = conn.execute(
                text("""
                    UPDATE alimentos
                    SET categoria  = :categoria,
                        updated_at = now()
                    WHERE id = :id
                """),
                {"id": row["id"], "categoria": row["categoria"]},
            )
            updated += result.rowcount
    return updated


# ── Entrypoint ────────────────────────────────────────────────────────────────

def run(force: bool, dry_run: bool, batch_size: int, db_url: str) -> None:
    print("=== Mercadona — Categorización de alimentos ===\n")

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise EnvironmentError(
            "ANTHROPIC_API_KEY no está definida. "
            "Exporta la variable antes de ejecutar el script."
        )

    engine = create_engine(db_url)

    alimentos = load_uncategorized(engine, force)
    if not alimentos:
        print("No hay alimentos pendientes de categorizar.")
        return

    existing_categories = load_existing_categories(engine)

    mode = "todos (--force)" if force else "solo sin categoría"
    print(f"Alimentos a categorizar ({mode}): {len(alimentos)}")
    if existing_categories:
        print(f"Categorías existentes en BD: {', '.join(existing_categories)}\n")
    else:
        print("No hay categorías previas — el LLM las definirá desde cero.\n")

    # Procesar en batches para no superar el contexto en historiales grandes
    all_updates: list[dict] = []
    batches = [alimentos[i:i + batch_size] for i in range(0, len(alimentos), batch_size)]

    for batch_num, batch in enumerate(batches, 1):
        names = [a["name"] for a in batch]
        print(f"Batch {batch_num}/{len(batches)} — {len(names)} productos...", end=" ", flush=True)

        raw_result = call_llm(names, existing_categories)

        batch_updates = []
        for alimento in batch:
            raw_cat = raw_result.get(alimento["name"])
            if not raw_cat:
                print(f"\n  [WARN] Sin categoría para: {alimento['name']}")
                continue
            categoria = normalize_category(raw_cat)
            batch_updates.append({**alimento, "categoria": categoria})

            # Actualizar lista de categorías conocidas para los siguientes batches
            if categoria not in existing_categories:
                existing_categories.append(categoria)
                existing_categories.sort()

        all_updates.extend(batch_updates)
        print(f"OK ({len(batch_updates)} asignadas)")

    print(f"\nTotal asignaciones: {len(all_updates)}")

    # ── Resumen de categorías resultantes ────────────────────────────────────
    from collections import Counter
    cat_counts = Counter(u["categoria"] for u in all_updates)
    print("\nDistribución de categorías:")
    for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        print(f"  {cat:<35} {count:>3} productos")

    if dry_run:
        print("\n[DRY RUN] No se ha guardado nada en la BD.")
        return

    updated = save_categories(engine, all_updates)
    print(f"\n✓ {updated} alimentos actualizados en BD.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Categoriza alimentos via LLM")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Sobreescribe categorías ya asignadas",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Imprime el resultado sin guardar en BD",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Productos por llamada al LLM (default: {DEFAULT_BATCH_SIZE})",
    )
    parser.add_argument(
        "--db-url",
        default=DEFAULT_DB_URL,
        help="PostgreSQL connection URL",
    )
    args = parser.parse_args()

    run(
        force=args.force,
        dry_run=args.dry_run,
        batch_size=args.batch_size,
        db_url=args.db_url,
    )