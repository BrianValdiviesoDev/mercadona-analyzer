"""
analytics.py
Job de cálculo de métricas para la tabla alimentos.

Estrategia: full refresh.
Lee todos los items con sus tickets, calcula todas las métricas
por alimento con pandas y hace un UPDATE masivo en alimentos.

Uso:
  python analytics.py
  python analytics.py --db-url postgresql://user:pass@localhost:5432/mercadona
"""

import argparse
import os
from datetime import timezone

import pandas as pd
from sqlalchemy import create_engine, text

DEFAULT_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mercadona:mercadona@localhost:5432/mercadona"
)


# ── Carga de datos ────────────────────────────────────────────────────────────

def load_data(engine) -> pd.DataFrame:
    """
    Carga todos los items con su fecha de ticket y food_id.
    Retorna un DataFrame con una fila por item comprado.
    """
    query = """
        SELECT
            i.food_id,
            a.name,
            t.date                          AS ticket_date,
            i.quantity,
            i.unit_price,
            i.total_price
        FROM items i
        JOIN tickets t  ON t.id  = i.ticket_id
        JOIN alimentos a ON a.id = i.food_id
        WHERE i.food_id IS NOT NULL
        ORDER BY i.food_id, t.date
    """
    df = pd.read_sql(query, engine)
    df["ticket_date"] = pd.to_datetime(df["ticket_date"], utc=True)
    return df


# ── Cálculo de métricas ───────────────────────────────────────────────────────

def compute_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula todas las métricas por food_id.
    Retorna un DataFrame con una fila por alimento.
    """
    if df.empty:
        return pd.DataFrame()

    results = []

    for food_id, group in df.groupby("food_id"):
        group = group.sort_values("ticket_date")
        name = group["name"].iloc[0]

        # ── Precios ──────────────────────────────────────────────────────────
        # unit_price puede ser null (qty=1 sin precio unitario en el ticket)
        # Usamos total_price / quantity como precio unitario efectivo
        group = group.copy()
        group["effective_unit_price"] = group.apply(
            lambda r: r["unit_price"] if pd.notna(r["unit_price"])
                      else (r["total_price"] / r["quantity"] if r["quantity"] else None),
            axis=1,
        )

        prices = group["effective_unit_price"].dropna()
        ultimo_precio         = prices.iloc[-1]  if not prices.empty else None
        precio_mas_alto       = prices.max()      if not prices.empty else None
        precio_mas_bajo       = prices.min()      if not prices.empty else None
        precio_medio          = prices.mean()     if not prices.empty else None

        # ── Unidades ─────────────────────────────────────────────────────────
        unidades_compradas    = group["quantity"].sum()

        # Unidades medias por ticket: media de quantity por ticket
        # (un alimento puede aparecer varias veces en el mismo ticket)
        unidades_por_ticket   = group.groupby(
            group["ticket_date"].dt.date
        )["quantity"].sum()
        unidades_medias_ticket = unidades_por_ticket.mean()

        # Unidades medias mensuales: total / meses con al menos una compra
        meses_con_compra = group["ticket_date"].dt.to_period("M").nunique()
        unidades_medias_mensuales = (
            unidades_compradas / meses_con_compra if meses_con_compra > 0 else None
        )

        # ── Frecuencia ───────────────────────────────────────────────────────
        # Media de los intervalos entre compras consecutivas.
        # Con N compras hay N-1 intervalos; necesitamos al menos 2 compras.
        fechas_unicas = sorted(group["ticket_date"].dt.date.unique())

        if len(fechas_unicas) > 1:
            intervalos = [
                (fechas_unicas[i] - fechas_unicas[i - 1]).days
                for i in range(1, len(fechas_unicas))
            ]
            frecuencia_media_dias = sum(intervalos) / len(intervalos)
        else:
            frecuencia_media_dias = None  # sin histórico suficiente

        results.append({
            "food_id":                  food_id,
            "ultimo_precio":            _round(ultimo_precio),
            "precio_mas_alto":          _round(precio_mas_alto),
            "precio_mas_bajo":          _round(precio_mas_bajo),
            "precio_medio":             _round(precio_medio),
            "unidades_compradas":       _round(unidades_compradas, 3),
            "unidades_medias_ticket":   _round(unidades_medias_ticket, 3),
            "unidades_medias_mensuales":_round(unidades_medias_mensuales, 3),
            "frecuencia_media_dias":    _round(frecuencia_media_dias, 1),
        })

    return pd.DataFrame(results)


def _round(value, decimals: int = 2):
    if value is None or pd.isna(value):
        return None
    return round(float(value), decimals)


# ── Escritura en BD ───────────────────────────────────────────────────────────

def update_alimentos(metrics: pd.DataFrame, engine) -> int:
    """
    Actualiza las métricas en la tabla alimentos.
    Retorna el número de filas actualizadas.
    """
    if metrics.empty:
        return 0

    with engine.begin() as conn:
        updated = 0
        for _, row in metrics.iterrows():
            result = conn.execute(
                text("""
                    UPDATE alimentos SET
                        ultimo_precio             = :ultimo_precio,
                        precio_mas_alto           = :precio_mas_alto,
                        precio_mas_bajo           = :precio_mas_bajo,
                        precio_medio              = :precio_medio,
                        unidades_compradas        = :unidades_compradas,
                        unidades_medias_ticket    = :unidades_medias_ticket,
                        unidades_medias_mensuales = :unidades_medias_mensuales,
                        frecuencia_media_dias     = :frecuencia_media_dias,
                        updated_at                = now()
                    WHERE id = :food_id
                """),
                row.to_dict(),
            )
            updated += result.rowcount

    return updated


# ── Entrypoint ────────────────────────────────────────────────────────────────

def run(db_url: str) -> None:
    print("=== Mercadona Analytics — Full Refresh ===\n")
    engine = create_engine(db_url)

    print("Cargando datos...")
    df = load_data(engine)

    if df.empty:
        print("No hay items con food_id asignado. Nada que calcular.")
        return

    n_alimentos = df["food_id"].nunique()
    n_items     = len(df)
    print(f"  {n_items} items | {n_alimentos} alimentos únicos\n")

    print("Calculando métricas...")
    metrics = compute_metrics(df)

    print("Actualizando tabla alimentos...")
    updated = update_alimentos(metrics, engine)
    print(f"  {updated} alimentos actualizados\n")

    # ── Resumen en consola ────────────────────────────────────────────────────
    print("── Top 10 por gasto total ──────────────────────────────")
    summary = (
        df.groupby("name")["total_price"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    summary.columns = ["alimento", "gasto_total"]
    summary["gasto_total"] = summary["gasto_total"].map("{:.2f}€".format)
    print(summary.to_string(index=False))

    print("\n── Precios actuales (muestra) ──────────────────────────")
    sample = metrics.sort_values("ultimo_precio", ascending=False).head(10)
    cols   = ["food_id", "ultimo_precio", "precio_medio", "frecuencia_media_dias"]
    print(sample[cols].to_string(index=False))

    print("\n✓ Job completado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calcula métricas de alimentos")
    parser.add_argument(
        "--db-url",
        default=DEFAULT_DB_URL,
        help="PostgreSQL connection URL (o set DATABASE_URL env var)",
    )
    args = parser.parse_args()
    run(args.db_url)