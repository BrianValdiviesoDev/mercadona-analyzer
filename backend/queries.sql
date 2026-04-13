-- ============================================================
-- queries.sql — Consultas listas para mercadona.db
-- Uso: sqlite3 mercadona.db < queries.sql
--      o pega cada bloque en DB Browser for SQLite
-- ============================================================


-- ── GASTO MENSUAL ───────────────────────────────────────────
-- Gasto total y número de visitas por mes
SELECT
    strftime('%Y-%m', date)  AS mes,
    COUNT(*)                 AS visitas,
    ROUND(SUM(total), 2)     AS gasto_total,
    ROUND(AVG(total), 2)     AS ticket_medio
FROM tickets
GROUP BY mes
ORDER BY mes DESC;


-- ── GASTO SEMANAL ───────────────────────────────────────────
SELECT
    strftime('%Y-W%W', date) AS semana,
    COUNT(*)                 AS visitas,
    ROUND(SUM(total), 2)     AS gasto_total
FROM tickets
GROUP BY semana
ORDER BY semana DESC;


-- ── TOP PRODUCTOS POR GASTO ACUMULADO ───────────────────────
SELECT
    name,
    COUNT(*)                          AS veces_comprado,
    ROUND(SUM(total_price), 2)        AS gasto_total,
    ROUND(AVG(total_price), 2)        AS gasto_medio_por_compra
FROM items
GROUP BY name
ORDER BY gasto_total DESC
LIMIT 20;


-- ── PRODUCTOS MÁS FRECUENTES ────────────────────────────────
SELECT
    name,
    COUNT(*)                          AS veces_comprado,
    ROUND(AVG(quantity), 2)           AS cantidad_media,
    ROUND(AVG(unit_price), 2)         AS precio_unitario_medio
FROM items
GROUP BY name
ORDER BY veces_comprado DESC
LIMIT 20;


-- ── EVOLUCIÓN PRECIO DE UN PRODUCTO ─────────────────────────
-- Cambia 'GAZPACHO FRESCO' por el producto que quieras seguir
SELECT
    t.date,
    i.quantity,
    i.unit_price,
    i.total_price
FROM items i
JOIN tickets t ON t.id = i.ticket_id
WHERE i.name LIKE '%GAZPACHO%'
ORDER BY t.date;


-- ── GASTO POR TIENDA ────────────────────────────────────────
SELECT
    store_city,
    store_address,
    COUNT(*)                 AS visitas,
    ROUND(SUM(total), 2)     AS gasto_total,
    ROUND(AVG(total), 2)     AS ticket_medio
FROM tickets
GROUP BY store_city, store_address
ORDER BY gasto_total DESC;


-- ── DETALLE DE UN TICKET CONCRETO ───────────────────────────
-- Cambia la fecha por la que quieras
SELECT
    t.date,
    t.store_city,
    t.total,
    i.name,
    i.quantity,
    i.unit_price,
    i.total_price
FROM items i
JOIN tickets t ON t.id = i.ticket_id
WHERE date(t.date) = '2026-03-12'
ORDER BY i.total_price DESC;


-- ── PRODUCTOS COMPRADOS UNA SOLA VEZ ────────────────────────
-- Útil para detectar pruebas o compras puntuales
SELECT name, total_price, t.date
FROM items i
JOIN tickets t ON t.id = i.ticket_id
WHERE i.name IN (
    SELECT name FROM items GROUP BY name HAVING COUNT(*) = 1
)
ORDER BY t.date DESC;


-- ── GASTO TOTAL HISTÓRICO ────────────────────────────────────
SELECT
    COUNT(DISTINCT id)       AS total_tickets,
    ROUND(SUM(total), 2)     AS gasto_total,
    ROUND(AVG(total), 2)     AS ticket_medio,
    MIN(date(date))          AS primer_ticket,
    MAX(date(date))          AS ultimo_ticket
FROM tickets;
