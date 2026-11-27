
-- ==========================================================
-- DATA MART DE VENTAS MULTICANAL
-- CONSULTAS DE VALIDACION, ANALISIS Y KPI
-- Periodo: enero 2025 - agosto 2026
-- ==========================================================


-- ==========================================================
-- CONSULTA 1. VALIDACION DE REGISTROS
-- Objetivo: verificar la cantidad de registros y la
-- unicidad de las claves de la tabla de hechos.
-- ==========================================================

SELECT
    COUNT(*) AS total_registros,
    COUNT(DISTINCT venta_key) AS claves_unicas
FROM fact_ventas;


-- ==========================================================
-- CONSULTA 2. REGISTROS POR CANAL
-- Objetivo: conocer cuantas lineas de venta tiene cada canal.
-- ==========================================================

SELECT
    c.canal,
    COUNT(*) AS total_ventas
FROM fact_ventas f
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
GROUP BY c.canal
ORDER BY c.canal;


-- ==========================================================
-- CONSULTA 3. INDICADORES DE VENTAS POR CANAL
-- Objetivo: comparar ingresos, descuentos, costos,
-- volumen y rentabilidad entre canales.
-- ==========================================================

SELECT
    c.canal,
    COUNT(*) AS lineas_venta,
    SUM(f.cantidad) AS unidades_vendidas,
    ROUND(SUM(f.venta_bruta), 2) AS venta_bruta,
    ROUND(SUM(f.descuento), 2) AS descuentos,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.costo_total), 2) AS costo_total,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
GROUP BY c.canal
ORDER BY venta_neta DESC;


-- ==========================================================
-- CONSULTA 4. COMPARACION ANUAL POR CANAL
-- Objetivo: evaluar las ventas y la rentabilidad
-- de cada canal en 2025 y 2026.
-- Nota: 2026 contiene datos hasta agosto.
-- ==========================================================

SELECT
    d.anio,
    c.canal,
    COUNT(*) AS lineas_venta,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.descuento), 2) AS descuentos,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_fecha d
    ON f.fecha_key = d.fecha_key
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
GROUP BY d.anio, c.canal
ORDER BY d.anio, c.canal;


-- ==========================================================
-- CONSULTA 5. EVOLUCION MENSUAL DE VENTAS POR CANAL
-- Objetivo: analizar las tendencias de ingresos
-- y rentabilidad de cada canal a lo largo del tiempo.
-- ==========================================================

SELECT
    d.anio,
    d.mes,
    d.nombre_mes,
    c.canal,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_fecha d
    ON f.fecha_key = d.fecha_key
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
GROUP BY
    d.anio,
    d.mes,
    d.nombre_mes,
    c.canal
ORDER BY
    d.anio,
    d.mes,
    c.canal;


-- ==========================================================
-- CONSULTA 6. RENTABILIDAD POR CATEGORIA
-- Objetivo: identificar categorias con menor
-- rentabilidad y analizar su volumen de ventas.
-- ==========================================================

SELECT
    p.categoria,
    SUM(f.cantidad) AS unidades_vendidas,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_producto p
    ON f.producto_key = p.producto_key
GROUP BY p.categoria
ORDER BY margen_porcentaje ASC;


-- ==========================================================
-- CONSULTA 7. DETERIORO DEL MARGEN EN DISTRIBUIDOR
-- Objetivo: investigar el problema de rentabilidad
-- del canal Distribuidor en la categoria Electronica.
-- ==========================================================

SELECT
    d.anio,
    c.canal,
    p.categoria,
    ROUND(SUM(f.venta_bruta), 2) AS venta_bruta,
    ROUND(SUM(f.descuento), 2) AS descuentos,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.descuento)
        / NULLIF(SUM(f.venta_bruta), 0),
        2
    ) AS descuento_porcentaje,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_fecha d
    ON f.fecha_key = d.fecha_key
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
INNER JOIN dim_producto p
    ON f.producto_key = p.producto_key
WHERE c.canal = 'Distribuidor'
  AND p.categoria = 'Electronica'
GROUP BY
    d.anio,
    c.canal,
    p.categoria
ORDER BY d.anio;


-- ==========================================================
-- CONSULTA 8. CINCO KPI GENERALES
-- Objetivo: validar los indicadores globales
-- que se utilizaran en el dashboard de Power BI.
--
-- KPI 1: Ventas Netas (USD)
-- KPI 2: Margen Bruto (%)
-- KPI 3: Unidades Vendidas
-- KPI 4: Descuento (%)
-- KPI 6: Margen Bruto (USD)
--
-- KPI 5 se calcula en la consulta 10 porque
-- requiere comparar periodos equivalentes.
-- ==========================================================

SELECT
    ROUND(
        SUM(venta_neta), 2
    ) AS ventas_netas,

    ROUND(
        100.0 * SUM(margen_bruto)
        / NULLIF(SUM(venta_neta), 0),
        2
    ) AS margen_bruto_pct,

    SUM(cantidad) AS unidades_vendidas,

    ROUND(
        100.0 * SUM(descuento)
        / NULLIF(SUM(venta_bruta), 0),
        2
    ) AS descuento_pct,

    ROUND(
        SUM(venta_neta) - SUM(costo_total),
        2
    ) AS margen_bruto_usd

FROM fact_ventas;


-- ==========================================================
-- CONSULTA 9. COMPARACION DE PERIODOS EQUIVALENTES
-- Objetivo: comparar enero-agosto de 2025 y 2026
-- en Distribuidor / Electronica.
--
-- Se evita comparar 2025 completo con 2026 parcial.
-- ==========================================================

SELECT
    d.anio,
    ROUND(SUM(f.venta_neta), 2) AS venta_neta,
    ROUND(SUM(f.descuento), 2) AS descuentos,
    ROUND(SUM(f.margen_bruto), 2) AS margen_bruto,
    ROUND(
        100.0 * SUM(f.descuento)
        / NULLIF(SUM(f.venta_bruta), 0),
        2
    ) AS descuento_porcentaje,
    ROUND(
        100.0 * SUM(f.margen_bruto)
        / NULLIF(SUM(f.venta_neta), 0),
        2
    ) AS margen_porcentaje
FROM fact_ventas f
INNER JOIN dim_fecha d
    ON f.fecha_key = d.fecha_key
INNER JOIN dim_canal c
    ON f.canal_key = c.canal_key
INNER JOIN dim_producto p
    ON f.producto_key = p.producto_key
WHERE c.canal = 'Distribuidor'
  AND p.categoria = 'Electronica'
  AND d.anio IN (2025, 2026)
  AND d.mes BETWEEN 1 AND 7
GROUP BY d.anio
ORDER BY d.anio;


-- ==========================================================
-- CONSULTA 10. SEIS KPI MENSUALES
-- Objetivo: calcular los seis KPI por mes.
--
-- KPI 1: Ventas Netas (USD)
-- KPI 2: Margen Bruto (%)
-- KPI 3: Unidades Vendidas
-- KPI 4: Descuento (%)
-- KPI 5: Crecimiento Interanual de Ventas (%)
-- KPI 6: Margen Bruto (USD)
--
-- El crecimiento compara cada mes con el mismo
-- mes del anio anterior.
--
-- En 2025 el crecimiento sera NULL porque
-- no existen datos de 2024.
-- ==========================================================

WITH mensual AS (
    SELECT
        d.anio,
        d.mes,
        SUM(f.venta_neta) AS ventas_netas,
        SUM(f.venta_bruta) AS venta_bruta,
        SUM(f.descuento) AS descuento,
        SUM(f.costo_total) AS costo_total,
        SUM(f.margen_bruto) AS margen_bruto,
        SUM(f.cantidad) AS unidades
    FROM fact_ventas f
    INNER JOIN dim_fecha d
        ON d.fecha_key = f.fecha_key
    GROUP BY
        d.anio,
        d.mes
)

SELECT
    m.anio,
    m.mes,

    ROUND(
        m.ventas_netas, 2
    ) AS ventas_netas,

    ROUND(
        100.0 * m.margen_bruto
        / NULLIF(m.ventas_netas, 0),
        2
    ) AS margen_bruto_pct,

    m.unidades AS unidades_vendidas,

    ROUND(
        100.0 * m.descuento
        / NULLIF(m.venta_bruta, 0),
        2
    ) AS descuento_pct,

    ROUND(
        100.0 * (m.ventas_netas - p.ventas_netas)
        / NULLIF(p.ventas_netas, 0),
        2
    ) AS crecimiento_ventas_pct,

    ROUND(
        m.ventas_netas - m.costo_total,
        2
    ) AS margen_bruto_usd

FROM mensual m

LEFT JOIN mensual p
    ON p.anio = m.anio - 1
   AND p.mes = m.mes

ORDER BY
    m.anio,
    m.mes;


SELECT
    MIN(fecha) AS fecha_inicio,
    MAX(fecha) AS fecha_fin,
    COUNT(*) AS fechas_registradas,
    MAX(fecha) - MIN(fecha) + 1 AS dias_calendario
FROM dim_fecha;



-- ==========================================================
-- CONSULTA 11: VALIDACION DE INTEGRIDAD REFERENCIAL
-- ==========================================================

SELECT
    COUNT(*) AS total_ventas,

    COUNT(*) FILTER (
        WHERE d.fecha_key IS NOT NULL
          AND p.producto_key IS NOT NULL
          AND c.cliente_key IS NOT NULL
          AND ca.canal_key IS NOT NULL
          AND u.ubicacion_key IS NOT NULL
    ) AS ventas_integras,

    COUNT(*) FILTER (
        WHERE d.fecha_key IS NULL
           OR p.producto_key IS NULL
           OR c.cliente_key IS NULL
           OR ca.canal_key IS NULL
           OR u.ubicacion_key IS NULL
    ) AS ventas_con_error,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE d.fecha_key IS NOT NULL
              AND p.producto_key IS NOT NULL
              AND c.cliente_key IS NOT NULL
              AND ca.canal_key IS NOT NULL
              AND u.ubicacion_key IS NOT NULL
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS integridad_porcentaje

FROM fact_ventas f
LEFT JOIN dim_fecha d
    ON f.fecha_key = d.fecha_key
LEFT JOIN dim_producto p
    ON f.producto_key = p.producto_key
LEFT JOIN dim_cliente c
    ON f.cliente_key = c.cliente_key
LEFT JOIN dim_canal ca
    ON f.canal_key = ca.canal_key
LEFT JOIN dim_ubicacion u
    ON f.ubicacion_key = u.ubicacion_key;
