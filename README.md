# Mercadona Tracker

Analiza tus tickets de Mercadona: convierte PDFs en una base de datos PostgreSQL, mantiene un catálogo de alimentos con métricas de consumo y precios, y genera queries de gasto mensual, productos frecuentes, evolución de precios, etc.

## Requisitos

- Docker + Docker Compose
- Python 3.11+

```bash
pip install -r requirements.txt
```

## Arrancar la base de datos

```bash
docker compose up -d
```

Levanta PostgreSQL 16 en `localhost:5432` y Adminer en `http://localhost:8080`.
El schema se aplica automáticamente la primera vez que se crea el volumen.

**Credenciales por defecto:** usuario `mercadona`, contraseña `mercadona`, base de datos `mercadona`.
Sobreescribibles con la variable de entorno `DATABASE_URL`:

```bash
export DATABASE_URL=postgresql://user:pass@localhost:5432/mercadona
```

## Importar tickets

### Un ticket manualmente

```bash
python main.py --file ticket.pdf
```

### Un directorio de PDFs

```bash
python main.py --dir ./pdfs
```

### Histórico completo desde Gmail

**Setup OAuth (una sola vez):**

1. Ve a [Google Cloud Console](https://console.cloud.google.com)
2. Crea un proyecto → APIs → habilita **Gmail API**
3. Credenciales → **OAuth 2.0 Client ID** → tipo "Desktop app"
4. Descarga el JSON → guárdalo como `credentials.json` en este directorio
5. La primera ejecución abrirá el navegador para autorizar

```bash
python main.py --gmail
```

Busca todos los emails de `ticket_digital@mail.mercadona.com` con adjunto PDF.

### Ver resumen rápido de la BD

```bash
python main.py --stats
```

## Calcular métricas de alimentos

Después de importar tickets, ejecuta el job de análisis para calcular las métricas de la tabla `alimentos`:

```bash
python analytics.py
```

El job hace un **full refresh**: recalcula todas las métricas de todos los alimentos leyendo el histórico completo de `items`. Imprime en consola un resumen con el top 10 por gasto y una muestra de precios actuales.

Se recomienda ejecutarlo después de cada importación de tickets:

```bash
python main.py --gmail && python analytics.py
```

## Queries SQL directas

```bash
# Con psql
psql postgresql://mercadona:mercadona@localhost:5432/mercadona -f queries.sql

# O abre Adminer en http://localhost:8080
# Sistema: PostgreSQL | Server: postgres | User: mercadona | Pass: mercadona
```

## Estructura de la BD

```
tickets
  id              TEXT        — SHA-256 del PDF (idempotencia)
  invoice_number  TEXT        — número de factura simplificada
  date            TIMESTAMPTZ
  store_address   TEXT
  store_city      TEXT
  total           NUMERIC(10,2)
  raw_pdf_path    TEXT
  created_at      TIMESTAMPTZ

items
  id          BIGSERIAL
  ticket_id   TEXT        → tickets.id
  food_id     BIGINT      → alimentos.id
  name        TEXT
  quantity    NUMERIC(8,3)
  unit_price  NUMERIC(8,2)   — NULL si qty=1 y Mercadona no imprime precio unitario
  total_price NUMERIC(8,2)

alimentos
  id                          BIGSERIAL
  name                        TEXT UNIQUE
  primera_compra              TIMESTAMPTZ — fecha más antigua conocida del producto
  -- métricas (NULL hasta que corra analytics.py)
  ultimo_precio               NUMERIC(8,2)
  precio_mas_alto             NUMERIC(8,2)
  precio_mas_bajo             NUMERIC(8,2)
  precio_medio                NUMERIC(8,2)
  unidades_compradas          NUMERIC(10,3)  — total histórico
  unidades_medias_ticket      NUMERIC(8,3)   — media por visita
  unidades_medias_mensuales   NUMERIC(8,3)   — total / meses con al menos una compra
  frecuencia_media_dias       NUMERIC(8,1)   — días histórico / número de compras
  categoria                   TEXT           — asignación manual o futura categorización
  updated_at                  TIMESTAMPTZ
```

## Idempotencia

El `ticket_id` es el SHA-256 del PDF. Puedes reimportar el histórico sin duplicar datos.

La tabla `alimentos` usa `ON CONFLICT (name) DO UPDATE SET primera_compra = LEAST(...)` — si importas tickets desordenados en el tiempo, la fecha de primera compra siempre converge a la más antigua conocida.

## Flujo completo

```
Gmail → download PDFs → pdf_parser → db.insert_ticket
                                          ├── INSERT tickets
                                          ├── UPSERT alimentos (nombre + primera_compra)
                                          └── INSERT items (con food_id resuelto)

analytics.py → lee items + tickets + alimentos
             → calcula métricas con pandas
             → UPDATE alimentos (métricas)
```

## Siguientes pasos

- Categorización automática de productos (LLM o diccionario)
- Dashboard web con gráficos de gasto mensual
- Trigger automático cuando llega un email nuevo (Gmail Push Notifications)
- Detección de cambios de precio en productos recurrentes
- Sugerencias de recetas basadas en patrones de compra

## Categorizar alimentos

Asigna una categoría a cada alimento usando Claude. Las categorías son libres (el LLM las propone) pero el script pasa siempre las categorías ya existentes en la BD para que tienda a reutilizarlas antes de crear nuevas, evitando fragmentación ("Lácteos" vs "lacteos" vs "Productos lácteos").

**Requisito:** exportar la API key de Anthropic:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

### Uso

```bash
# Categorizar solo los alimentos sin categoría (modo normal)
python categorize.py

# Sobreescribir todas las categorías existentes
python categorize.py --force

# Previsualizar sin guardar en BD
python categorize.py --dry-run

# Controlar el tamaño de batch (default: 200 productos por llamada)
python categorize.py --batch-size 50
```

### Comportamiento

- Manda todos los nombres en un **único batch** al LLM para minimizar coste y latencia. Si tienes más productos que `--batch-size`, los divide en múltiples llamadas pasando las categorías ya vistas como contexto acumulado.
- Normaliza la salida a **Title Case** para garantizar consistencia.
- Con `--force`, recategoriza todo desde cero — útil si quieres refinar el catálogo de categorías.

### Flujo recomendado tras importar tickets

```bash
python main.py --gmail       # importar nuevos tickets
python analytics.py          # recalcular métricas
python categorize.py         # categorizar solo los nuevos alimentos
```
