 
-- ============================================
-- DATA MART DE VENTAS MULTICANAL
-- MODELO ESTRELLA
-- ============================================

-- 1. DIMENSION FECHA
CREATE TABLE IF NOT EXISTS dim_fecha (
    fecha_key INTEGER PRIMARY KEY,
    fecha DATE NOT NULL UNIQUE,
    anio INTEGER NOT NULL,
    trimestre INTEGER NOT NULL,
    mes INTEGER NOT NULL,
    nombre_mes VARCHAR(20) NOT NULL,
    dia INTEGER NOT NULL
);

-- 2. DIMENSION PRODUCTO
CREATE TABLE IF NOT EXISTS dim_producto (
    producto_key INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_producto VARCHAR(20) NOT NULL UNIQUE,
    producto VARCHAR(120) NOT NULL,
    categoria VARCHAR(60) NOT NULL
);

-- 3. DIMENSION CLIENTE
CREATE TABLE IF NOT EXISTS dim_cliente (
    cliente_key INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cliente VARCHAR(30) NOT NULL,
    segmento VARCHAR(40) NOT NULL,
    UNIQUE (id_cliente, segmento)
);

-- 4. DIMENSION CANAL
CREATE TABLE IF NOT EXISTS dim_canal (
    canal_key INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    canal VARCHAR(40) NOT NULL UNIQUE
);

-- 5. DIMENSION UBICACION
CREATE TABLE IF NOT EXISTS dim_ubicacion (
    ubicacion_key INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_sucursal VARCHAR(30) NOT NULL,
    ciudad VARCHAR(60) NOT NULL,
    UNIQUE (id_sucursal, ciudad)
);

-- 6. TABLA DE HECHOS
CREATE TABLE IF NOT EXISTS fact_ventas (
    venta_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    fecha_key INTEGER NOT NULL REFERENCES dim_fecha(fecha_key),
    producto_key INTEGER NOT NULL REFERENCES dim_producto(producto_key),
    cliente_key INTEGER NOT NULL REFERENCES dim_cliente(cliente_key),
    canal_key INTEGER NOT NULL REFERENCES dim_canal(canal_key),
    ubicacion_key INTEGER NOT NULL REFERENCES dim_ubicacion(ubicacion_key),

    id_venta VARCHAR(50) NOT NULL,
    fuente VARCHAR(100) NOT NULL,

    cantidad INTEGER NOT NULL,
    precio_unitario NUMERIC(14,2) NOT NULL,
    descuento NUMERIC(14,2) NOT NULL,
    costo_unitario NUMERIC(14,2) NOT NULL,

    venta_bruta NUMERIC(16,2) NOT NULL,
    venta_neta NUMERIC(16,2) NOT NULL,
    costo_total NUMERIC(16,2) NOT NULL,
    margen_bruto NUMERIC(16,2) NOT NULL,

    CONSTRAINT chk_cantidad_positiva CHECK (cantidad > 0),
    CONSTRAINT chk_venta_neta CHECK (venta_neta >= 0)
);

-- INDICES PARA CONSULTAS
CREATE INDEX IF NOT EXISTS idx_fact_fecha
    ON fact_ventas(fecha_key);

CREATE INDEX IF NOT EXISTS idx_fact_producto
    ON fact_ventas(producto_key);

CREATE INDEX IF NOT EXISTS idx_fact_cliente
    ON fact_ventas(cliente_key);

CREATE INDEX IF NOT EXISTS idx_fact_canal
    ON fact_ventas(canal_key);

CREATE INDEX IF NOT EXISTS idx_fact_ubicacion
    ON fact_ventas(ubicacion_key);
