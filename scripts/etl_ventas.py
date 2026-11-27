
from pathlib import Path
import unicodedata
import pandas as pd

# ==========================================================
# 1. RUTAS DEL PROYECTO
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================================
# 2. CATALOGO MAESTRO DE PRODUCTOS
# ==========================================================

# codigo: (nombre, categoria, costo)
PRODUCTOS = {
    "P001": ("Laptop 14 pulgadas", "Electronica", 480.0),
    "P002": ("Smartphone A20", "Electronica", 190.0),
    "P003": ("Auriculares BT", "Electronica", 22.0),
    "P004": ("Licuadora 600W", "Hogar", 33.0),
    "P005": ("Cafetera", "Hogar", 44.0),
    "P006": ("Silla de oficina", "Muebles", 70.0),
    "P007": ("Escritorio", "Muebles", 105.0),
    "P008": ("Zapatillas deportivas", "Calzado", 36.0),
    "P009": ("Mochila", "Accesorios", 17.0),
    "P010": ("Reloj inteligente", "Electronica", 58.0),
}

SUCURSALES = {
    "S01": "Quito",
    "S02": "Guayaquil",
    "S03": "Cuenca",
    "S04": "Ambato",
}


# ==========================================================
# 3. FUNCIONES DE NORMALIZACION
# ==========================================================

def normalizar_texto(valor):
    if pd.isna(valor):
        return ""

    texto = str(valor).strip().lower()

    texto = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )

    return " ".join(texto.split())


def convertir_numero(serie):
    return pd.to_numeric(
        serie.astype("string")
        .str.strip()
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )


def normalizar_cliente(valor):
    if pd.isna(valor):
        return "DESCONOCIDO"

    texto = str(valor).strip().upper()

    if texto.startswith("C-"):
        texto = texto[2:]

    if texto.isdigit():
        return f"C-{int(texto):04d}"

    return "DESCONOCIDO"


# ==========================================================
# 4. CONFIGURACION DE FUENTES
# ==========================================================

FUENTES = [
    {
        "archivo": "ventas_tienda_fisica.csv",
        "canal": "Tienda fisica",
        "formato_fecha": "%d/%m/%Y",
        "columnas": {
            "fecha_venta": "fecha",
            "id_venta": "id_venta",
            "id_producto": "id_producto",
            "producto": "producto",
            "categoria": "categoria",
            "id_cliente": "id_cliente",
            "segmento_cliente": "segmento",
            "id_sucursal": "id_sucursal",
            "ciudad": "ciudad",
            "cantidad": "cantidad",
            "precio_unitario": "precio_unitario",
            "descuento": "descuento",
            "costo_unitario": "costo_unitario",
        },
    },
    {
        "archivo": "ventas_ecommerce.csv",
        "canal": "Ecommerce",
        "formato_fecha": "%Y-%m-%d",
        "columnas": {
            "fecha": "fecha",
            "orden": "id_venta",
            "sku": "id_producto",
            "nombre_producto": "producto",
            "categoria": "categoria",
            "cliente": "id_cliente",
            "segmento": "segmento",
            "ciudad_envio": "ciudad",
            "unidades": "cantidad",
            "precio": "precio_unitario",
            "descuento_usd": "descuento",
            "costo": "costo_unitario",
        },
    },
    {
        "archivo": "ventas_distribuidor.csv",
        "canal": "Distribuidor",
        "formato_fecha": "%d-%m-%y",
        "columnas": {
            "Fecha": "fecha",
            "ID Venta": "id_venta",
            "Cod Producto": "id_producto",
            "Producto": "producto",
            "Categoria": "categoria",
            "Cod Cliente": "id_cliente",
            "Segmento": "segmento",
            "Sucursal": "id_sucursal",
            "Ciudad": "ciudad",
            "Cantidad": "cantidad",
            "Precio Unit": "precio_unitario",
            "Descuento": "descuento",
            "Costo Unit": "costo_unitario",
        },
    },
]


# ==========================================================
# 5. EXTRAER Y HOMOLOGAR LAS FUENTES
# ==========================================================

total_originales = 0
total_duplicados = 0

ventas = []

for fuente in FUENTES:
    ruta = RAW_DIR / fuente["archivo"]

    if not ruta.exists():
        raise FileNotFoundError(f"No se encontro: {ruta}")

    df = pd.read_csv(ruta, dtype="string")
    total_originales += len(df)

    # Eliminar duplicados exactos antes de transformar
    cantidad_duplicados = int(df.duplicated().sum())
    total_duplicados += cantidad_duplicados
    df = df.drop_duplicates().copy()

    # Unificar nombres de columnas
    df = df.rename(columns=fuente["columnas"])

    # Conservar la fuente para auditoria
    df["fuente"] = fuente["archivo"]
    df["canal"] = fuente["canal"]

    # Fecha: interpretar segun formato original
    df["fecha"] = pd.to_datetime(
        df["fecha"],
        format=fuente["formato_fecha"],
        errors="coerce"
    )

    # Convertir importes y cantidades
    for columna in [
        "cantidad", "precio_unitario",
        "descuento", "costo_unitario"
    ]:
        df[columna] = convertir_numero(df[columna])

    # Completar columnas que no existen en alguna fuente
    if "id_sucursal" not in df.columns:
        df["id_sucursal"] = "WEB-CENTRAL"

    ventas.append(df)

    print(
        f"{fuente['archivo']}: "
        f"{len(df)} filas unicas | "
        f"{cantidad_duplicados} duplicados eliminados"
    )

df = pd.concat(ventas, ignore_index=True)


# ==========================================================
# 6. LIMPIEZA Y NORMALIZACION
# ==========================================================

# Normalizar identificadores de cliente
df["id_cliente"] = df["id_cliente"].map(normalizar_cliente)

# Normalizar codigos de producto
df["id_producto"] = (
    df["id_producto"].astype("string").str.strip().str.upper()
)

# Recuperar codigos faltantes mediante nombre del producto
PRODUCTOS_POR_NOMBRE = {
    normalizar_texto(datos[0]): codigo
    for codigo, datos in PRODUCTOS.items()
}

codigos_por_nombre = df["producto"].map(
    lambda valor: PRODUCTOS_POR_NOMBRE.get(normalizar_texto(valor))
)

df["id_producto"] = df["id_producto"].fillna(codigos_por_nombre)

# Homologar nombre y categoria con el catalogo maestro
df["producto"] = df["id_producto"].map(
    {codigo: datos[0] for codigo, datos in PRODUCTOS.items()}
)

df["categoria"] = df["id_producto"].map(
    {codigo: datos[1] for codigo, datos in PRODUCTOS.items()}
)

# Corregir costos alterados con el costo maestro
df["costo_unitario"] = df["id_producto"].map(
    {codigo: datos[2] for codigo, datos in PRODUCTOS.items()}
)

# Descuentos faltantes: imputar 0
df["descuento"] = df["descuento"].fillna(0)

# Normalizar sucursales
df["id_sucursal"] = (
    df["id_sucursal"].astype("string").str.strip().str.upper()
)

# Recuperar ciudad desde sucursal cuando falta
ciudades_por_sucursal = df["id_sucursal"].map(SUCURSALES)

df["ciudad"] = df["ciudad"].fillna(ciudades_por_sucursal)

# Normalizar nombres de ciudad
CIUDADES = {
    "quito": "Quito",
    "guayaquil": "Guayaquil",
    "cuenca": "Cuenca",
    "ambato": "Ambato",
}

df["ciudad"] = df["ciudad"].map(
    lambda valor: CIUDADES.get(
        normalizar_texto(valor), "Desconocida"
    )
)

# Normalizar segmentos
SEGMENTOS = {
    "consumidor": "Consumidor",
    "corporativo": "Corporativo",
    "mayorista": "Mayorista",
}

df["segmento"] = df["segmento"].map(
    lambda valor: SEGMENTOS.get(
        normalizar_texto(valor), "Desconocido"
    )
)


# ==========================================================
# 7. VALIDAR REGISTROS
# ==========================================================

# Descuento es importe total por linea
descuento_maximo = df["cantidad"] * df["precio_unitario"]

condicion_valida = (
    df["fecha"].notna()
    & df["id_venta"].notna()
    & df["id_producto"].isin(PRODUCTOS.keys())
    & (df["cantidad"] > 0)
    & (df["precio_unitario"] > 0)
    & (df["costo_unitario"] >= 0)
    & (df["descuento"] >= 0)
    & (df["descuento"] <= descuento_maximo)
)

validos = df[condicion_valida].copy()
rechazados = df[~condicion_valida].copy()

# Registrar motivo del rechazo
def motivo_rechazo(fila):
    motivos = []
    

    if pd.isna(fila["fecha"]):
        motivos.append("Fecha invalida")
    if pd.isna(fila["id_venta"]):
        motivos.append("Venta sin identificador")
    if fila["id_producto"] not in PRODUCTOS:
        motivos.append("Producto no identificado")
    if pd.isna(fila["cantidad"]) or fila["cantidad"] <= 0:
        motivos.append("Cantidad invalida")
    if pd.isna(fila["precio_unitario"]) or fila["precio_unitario"] <= 0:
        motivos.append("Precio invalido")
    if pd.isna(fila["costo_unitario"]) or fila["costo_unitario"] < 0:
        motivos.append("Costo invalido")
    if pd.isna(fila["descuento"]) or fila["descuento"] < 0:
        motivos.append("Descuento invalido")
    if (
        pd.notna(fila["descuento"])
        and pd.notna(fila["cantidad"])
        and pd.notna(fila["precio_unitario"])
        and fila["descuento"] > fila["cantidad"] * fila["precio_unitario"]
    ):
        motivos.append("Descuento mayor al valor de la linea")
    

    return "; ".join(motivos)


rechazados["motivo_rechazo"] = rechazados.apply(
    motivo_rechazo, axis=1
)


# ==========================================================
# 8. CALCULAR METRICAS DE VENTAS
# ==========================================================

validos["venta_bruta"] = (
    validos["cantidad"] * validos["precio_unitario"]
)

validos["venta_neta"] = (
    validos["venta_bruta"] - validos["descuento"]
)

validos["costo_total"] = (
    validos["cantidad"] * validos["costo_unitario"]
)

validos["margen_bruto"] = (
    validos["venta_neta"] - validos["costo_total"]
)

validos["porcentaje_margen"] = (
    validos["margen_bruto"] / validos["venta_neta"]
).where(validos["venta_neta"] != 0)


# ==========================================================
# 9. EXPORTAR RESULTADOS
# ==========================================================

COLUMNAS_FINALES = [
    "fecha",
    "id_venta",
    "canal",
    "id_producto",
    "producto",
    "categoria",
    "id_cliente",
    "segmento",
    "id_sucursal",
    "ciudad",
    "cantidad",
    "precio_unitario",
    "descuento",
    "costo_unitario",
    "venta_bruta",
    "venta_neta",
    "costo_total",
    "margen_bruto",
    "porcentaje_margen",
    "fuente",
]

validos[COLUMNAS_FINALES].to_csv(
    PROCESSED_DIR / "ventas_limpias.csv",
    index=False,
    encoding="utf-8"
)

rechazados.to_csv(
    REPORT_DIR / "registros_rechazados.csv",
    index=False,
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ETL FINALIZADO")
print("=" * 60)
print(f"Registros originales: {total_originales}")
print(f"Registros sin duplicados: {len(df)}")
print(f"Registros validos: {len(validos)}")
print(f"Registros rechazados: {len(rechazados)}")
print(f"Ventas limpias: {PROCESSED_DIR / 'ventas_limpias.csv'}")
print(f"Rechazados: {REPORT_DIR / 'registros_rechazados.csv'}")

conciliacion = pd.DataFrame({
    "concepto": [
        "Registros originales",
        "Duplicados eliminados",
        "Registros rechazados",
        "Registros validos para carga"
    ],
    "filas": [
        total_originales,
        total_duplicados,
        len(rechazados),
        len(validos)
    ]
})

conciliacion.to_csv(
    REPORT_DIR / "conciliacion_etl.csv",
    index=False,
    encoding="utf-8"
)
assert total_originales == (
    total_duplicados + len(rechazados) + len(validos)
), "ERROR: La conciliacion del ETL no coincide"

print("\nCONCILIACION DEL ETL")
print(conciliacion.to_string(index=False))