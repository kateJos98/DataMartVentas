
from pathlib import Path
from getpass import getpass

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# ==========================================
# 1. CONFIGURACION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "processed" / "ventas_limpias.csv"

if not CSV_PATH.exists():
    raise FileNotFoundError(f"No existe: {CSV_PATH}")

# Leer ventas limpias
df = pd.read_csv(
    CSV_PATH,
    dtype={
        "id_venta": "string",
        "id_producto": "string",
        "id_cliente": "string",
        "id_sucursal": "string"
    }
)

df["fecha"] = pd.to_datetime(df["fecha"])

print(f"Ventas limpias encontradas: {len(df)}")

# Conexion con PostgreSQL
conexion = psycopg2.connect(
    host="localhost",
    port="5432",
    database="datamart_ventas",
    user="postgres",
    password=getpass("Contrasena de PostgreSQL: ")
)

try:
    with conexion.cursor() as cursor:

        # ==========================================
        # 2. LIMPIAR CARGA ANTERIOR
        # ==========================================
        # Permite ejecutar nuevamente el script
        # sin duplicar registros.

        cursor.execute("""
            TRUNCATE TABLE
                fact_ventas,
                dim_fecha,
                dim_producto,
                dim_cliente,
                dim_canal,
                dim_ubicacion
            RESTART IDENTITY CASCADE;
        """)

        # ==========================================
        # 3. DIMENSION FECHA
        # ==========================================

        fechas = df[["fecha"]].drop_duplicates().copy()

        fechas["fecha_key"] = (
            fechas["fecha"].dt.strftime("%Y%m%d").astype(int)
        )
        fechas["anio"] = fechas["fecha"].dt.year
        fechas["trimestre"] = fechas["fecha"].dt.quarter
        fechas["mes"] = fechas["fecha"].dt.month

        MESES = {
            1: "Enero", 2: "Febrero", 3: "Marzo",
            4: "Abril", 5: "Mayo", 6: "Junio",
            7: "Julio", 8: "Agosto", 9: "Septiembre",
            10: "Octubre", 11: "Noviembre",
            12: "Diciembre"
        }

        fechas["nombre_mes"] = fechas["mes"].map(MESES)
        fechas["dia"] = fechas["fecha"].dt.day

        filas = [
            (
                int(r.fecha_key),
                r.fecha.date(),
                int(r.anio),
                int(r.trimestre),
                int(r.mes),
                r.nombre_mes,
                int(r.dia)
            )
            for r in fechas.itertuples()
        ]

        execute_values(cursor, """
            INSERT INTO dim_fecha
            (fecha_key, fecha, anio, trimestre,
             mes, nombre_mes, dia)
            VALUES %s
        """, filas)

        # ==========================================
        # 4. DIMENSION PRODUCTO
        # ==========================================

        productos = df[
            ["id_producto", "producto", "categoria"]
        ].drop_duplicates()

        execute_values(cursor, """
            INSERT INTO dim_producto
            (id_producto, producto, categoria)
            VALUES %s
        """, list(productos.itertuples(index=False, name=None)))

        # ==========================================
        # 5. DIMENSION CLIENTE
        # ==========================================

        # La combinacion cliente + segmento es unica.
        clientes = df[
            ["id_cliente", "segmento"]
        ].drop_duplicates()

        execute_values(cursor, """
            INSERT INTO dim_cliente
            (id_cliente, segmento)
            VALUES %s
        """, list(clientes.itertuples(index=False, name=None)))

        # ==========================================
        # 6. DIMENSION CANAL
        # ==========================================

        canales = df[["canal"]].drop_duplicates()

        execute_values(cursor, """
            INSERT INTO dim_canal (canal)
            VALUES %s
        """, [(canal,) for canal in canales["canal"]])

        # ==========================================
        # 7. DIMENSION UBICACION
        # ==========================================

        ubicaciones = df[
            ["id_sucursal", "ciudad"]
        ].drop_duplicates()

        execute_values(cursor, """
            INSERT INTO dim_ubicacion
            (id_sucursal, ciudad)
            VALUES %s
        """, list(ubicaciones.itertuples(index=False, name=None)))

        # ==========================================
        # 8. OBTENER CLAVES SUSTITUTAS
        # ==========================================

        cursor.execute("""
            SELECT producto_key, id_producto
            FROM dim_producto
        """)
        mapa_producto = {
            codigo: clave for clave, codigo in cursor.fetchall()
        }

        cursor.execute("""
            SELECT cliente_key, id_cliente, segmento
            FROM dim_cliente
        """)
        mapa_cliente = {
            (cliente, segmento): clave
            for clave, cliente, segmento in cursor.fetchall()
        }

        cursor.execute("""
            SELECT canal_key, canal
            FROM dim_canal
        """)
        mapa_canal = {
            canal: clave for clave, canal in cursor.fetchall()
        }

        cursor.execute("""
            SELECT ubicacion_key, id_sucursal, ciudad
            FROM dim_ubicacion
        """)
        mapa_ubicacion = {
            (sucursal, ciudad): clave
            for clave, sucursal, ciudad in cursor.fetchall()
        }

        # ==========================================
        # 9. TABLA DE HECHOS
        # ==========================================

        hechos = []

        for r in df.itertuples(index=False):
            fecha_key = int(r.fecha.strftime("%Y%m%d"))

            hechos.append((
                fecha_key,
                mapa_producto[r.id_producto],
                mapa_cliente[(r.id_cliente, r.segmento)],
                mapa_canal[r.canal],
                mapa_ubicacion[(r.id_sucursal, r.ciudad)],
                r.id_venta,
                r.fuente,
                int(r.cantidad),
                float(r.precio_unitario),
                float(r.descuento),
                float(r.costo_unitario),
                float(r.venta_bruta),
                float(r.venta_neta),
                float(r.costo_total),
                float(r.margen_bruto)
            ))

        execute_values(cursor, """
            INSERT INTO fact_ventas (
                fecha_key,
                producto_key,
                cliente_key,
                canal_key,
                ubicacion_key,
                id_venta,
                fuente,
                cantidad,
                precio_unitario,
                descuento,
                costo_unitario,
                venta_bruta,
                venta_neta,
                costo_total,
                margen_bruto
            )
            VALUES %s
        """, hechos, page_size=1000)

        # ==========================================
        # 10. VERIFICACION
        # ==========================================

        cursor.execute("""
            SELECT COUNT(*) FROM fact_ventas
        """)
        total_cargado = cursor.fetchone()[0]

        if total_cargado != len(df):
            raise ValueError(
                f"Error de conciliacion: CSV={len(df)}, "
                f"PostgreSQL={total_cargado}"
            )

        cursor.execute("""
            SELECT 'dim_fecha', COUNT(*) FROM dim_fecha
            UNION ALL
            SELECT 'dim_producto', COUNT(*) FROM dim_producto
            UNION ALL
            SELECT 'dim_cliente', COUNT(*) FROM dim_cliente
            UNION ALL
            SELECT 'dim_canal', COUNT(*) FROM dim_canal
            UNION ALL
            SELECT 'dim_ubicacion', COUNT(*) FROM dim_ubicacion
            UNION ALL
            SELECT 'fact_ventas', COUNT(*) FROM fact_ventas
        """)

        resultados = cursor.fetchall()

    conexion.commit()

    print("\n" + "=" * 50)
    print("CARGA DEL DATA MART FINALIZADA")
    print("=" * 50)

    for tabla, cantidad in resultados:
        print(f"{tabla}: {cantidad} registros")

    print(f"\nConciliacion correcta: {total_cargado} ventas")

except Exception:
    conexion.rollback()
    raise

finally:
    conexion.close()
