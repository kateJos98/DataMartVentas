
import pandas as pd
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

FUENTES = {
    "ventas_tienda_fisica.csv": {
        "fecha": "fecha_venta",
        "formato": "%d/%m/%Y",
        "cantidad": "cantidad",
        "precio": "precio_unitario",
        "costo": "costo_unitario",
        "descuento": "descuento",
        "producto": "id_producto",
        "categoria": "categoria",
        "cliente": "id_cliente",
    },
    "ventas_ecommerce.csv": {
        "fecha": "fecha",
        "formato": "%Y-%m-%d",
        "cantidad": "unidades",
        "precio": "precio",
        "costo": "costo",
        "descuento": "descuento_usd",
        "producto": "sku",
        "categoria": "categoria",
        "cliente": "cliente",
    },
    "ventas_distribuidor.csv": {
        "fecha": "Fecha",
        "formato": "%d-%m-%y",
        "cantidad": "Cantidad",
        "precio": "Precio Unit",
        "costo": "Costo Unit",
        "descuento": "Descuento",
        "producto": "Cod Producto",
        "categoria": "Categoria",
        "cliente": "Cod Cliente",
    },
}


# ==========================================================
# 2. CATALOGO MAESTRO
# ==========================================================

CATALOGO = {
    "P001": ("Electronica", 480.0),
    "P002": ("Electronica", 190.0),
    "P003": ("Electronica", 22.0),
    "P004": ("Hogar", 33.0),
    "P005": ("Hogar", 44.0),
    "P006": ("Muebles", 70.0),
    "P007": ("Muebles", 105.0),
    "P008": ("Calzado", 36.0),
    "P009": ("Accesorios", 17.0),
    "P010": ("Electronica", 58.0),
}


# ==========================================================
# 3. FUNCIONES AUXILIARES
# ==========================================================

def convertir_numero(serie):
    texto = serie.astype("string").str.strip()
    texto = texto.str.replace(",", ".", regex=False)

    return pd.to_numeric(texto, errors="coerce")


def normalizar_categoria(valor):
    if pd.isna(valor):
        return None

    texto = str(valor).strip().lower()

    texto = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )

    return texto


def identificar_formato_cliente(valor):
    if pd.isna(valor) or not str(valor).strip():
        return "VACIO"

    texto = str(valor).strip()

    if texto.isdigit() and len(texto) == 4:
        return "NUMERICO_4_DIGITOS"

    if texto.startswith("C-") and texto[2:].isdigit():
        return "PREFIJO_C_NUMERICO"

    if texto.isdigit():
        return "NUMERICO_OTRA_LONGITUD"

    return "FORMATO_NO_RECONOCIDO"


# ==========================================================
# 4. PERFILAMIENTO POR FUENTE
# ==========================================================

resultados = []
detalle_nulos = []
detalle_ids = []

for archivo, config in FUENTES.items():

    ruta = RAW_DIR / archivo

    if not ruta.exists():
        raise FileNotFoundError(f"No existe: {ruta}")

    # Leer como texto para conservar formatos originales
    df = pd.read_csv(ruta, dtype="string")

    total = len(df)
    duplicados = int(df.duplicated().sum())

    # ------------------------------------------------------
    # NULOS POR COLUMNA
    # ------------------------------------------------------

    nulos = df.isna().sum()
    total_nulos = int(nulos.sum())

    for columna, cantidad in nulos.items():
        detalle_nulos.append({
            "fuente": archivo,
            "columna": columna,
            "registros": total,
            "nulos": int(cantidad),
            "porcentaje_nulos": round(
                cantidad / total * 100, 2
            ) if total else 0,
        })

    # ------------------------------------------------------
    # FECHAS
    # ------------------------------------------------------

    fechas = pd.to_datetime(
        df[config["fecha"]],
        format=config["formato"],
        errors="coerce"
    )

    fechas_invalidas = int(fechas.isna().sum())

    # ------------------------------------------------------
    # VALORES NUMERICOS
    # ------------------------------------------------------

    cantidades = convertir_numero(df[config["cantidad"]])
    precios = convertir_numero(df[config["precio"]])
    costos = convertir_numero(df[config["costo"]])
    descuentos = convertir_numero(df[config["descuento"]])

    cantidades_faltantes = int(cantidades.isna().sum())
    cantidades_cero = int((cantidades == 0).sum())
    cantidades_negativas = int((cantidades < 0).sum())

    precios_invalidos = int(
        (precios.isna() | (precios <= 0)).sum()
    )

    costos_invalidos = int(
        (costos.isna() | (costos < 0)).sum()
    )

    descuentos_faltantes = int(descuentos.isna().sum())
    descuentos_negativos = int((descuentos < 0).sum())

    descuentos_excesivos = int(
        (descuentos > cantidades * precios).sum()
    )

    # ------------------------------------------------------
    # PRODUCTOS Y COSTOS
    # ------------------------------------------------------

    codigos = (
        df[config["producto"]]
        .str.strip()
        .str.upper()
    )

    productos_sin_codigo = int(codigos.isna().sum())

    costos_esperados = codigos.map({
        codigo: datos[1]
        for codigo, datos in CATALOGO.items()
    })

    costos_inconsistentes = int(
        (
            costos_esperados.notna()
            & costos.notna()
            & ((costos - costos_esperados).abs() > 0.01)
        ).sum()
    )

    # ------------------------------------------------------
    # CATEGORIAS: FORMATO VS ERROR SEMANTICO
    # ------------------------------------------------------

    categorias_originales = (
        df[config["categoria"]].dropna().unique().tolist()
    )

    categorias_esperadas = codigos.map({
        codigo: datos[0]
        for codigo, datos in CATALOGO.items()
    })

    categorias_fuente = df[config["categoria"]]

    # Diferencias literales: mayusculas, espacios, tildes
    categorias_formato_diferente = int(
        (
            categorias_esperadas.notna()
            & categorias_fuente.notna()
            & (categorias_fuente != categorias_esperadas)
        ).sum()
    )

    # Errores que persisten despues de normalizar
    categorias_normalizadas = categorias_fuente.map(
        normalizar_categoria
    )

    categorias_referencia = categorias_esperadas.map(
        normalizar_categoria
    )

    categorias_inconsistentes = int(
        (
            categorias_referencia.notna()
            & categorias_normalizadas.notna()
            & (
                categorias_normalizadas
                != categorias_referencia
            )
        ).sum()
    )

    # ------------------------------------------------------
    # FORMATOS DE IDENTIFICADORES DE CLIENTE
    # ------------------------------------------------------

    formatos_cliente = df[config["cliente"]].map(
        identificar_formato_cliente
    )

    conteo_formatos = formatos_cliente.value_counts()

    for formato, cantidad in conteo_formatos.items():
        detalle_ids.append({
            "fuente": archivo,
            "formato_cliente": formato,
            "cantidad": int(cantidad),
            "porcentaje": round(
                cantidad / total * 100, 2
            ) if total else 0,
        })

    ids_no_reconocidos = int(
        (formatos_cliente == "FORMATO_NO_RECONOCIDO").sum()
    )

    ids_faltantes = int(
        (formatos_cliente == "VACIO").sum()
    )

    # ------------------------------------------------------
    # MOSTRAR RESULTADOS
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print(f"FUENTE: {archivo}")
    print("=" * 60)

    print(f"Total registros: {total}")
    print(f"Duplicados exactos: {duplicados}")
    print(f"Celdas vacias: {total_nulos}")
    print(f"Fechas invalidas: {fechas_invalidas}")
    print(f"Cantidad faltante/invalida: {cantidades_faltantes}")
    print(f"Cantidad cero: {cantidades_cero}")
    print(f"Cantidad negativa: {cantidades_negativas}")
    print(f"Precios invalidos: {precios_invalidos}")
    print(f"Costos invalidos: {costos_invalidos}")
    print(f"Costos inconsistentes: {costos_inconsistentes}")
    print(f"Descuentos faltantes: {descuentos_faltantes}")
    print(f"Descuentos negativos: {descuentos_negativos}")
    print(f"Descuentos excesivos: {descuentos_excesivos}")
    print(f"Productos sin codigo: {productos_sin_codigo}")

    print(
        "Categorias con formato diferente:",
        categorias_formato_diferente
    )
    print(
        "Categorias semanticamente incorrectas:",
        categorias_inconsistentes
    )

    print(f"Clientes sin identificador: {ids_faltantes}")
    print(f"IDs no reconocidos: {ids_no_reconocidos}")
    print(f"Categorias encontradas: {categorias_originales}")

    print("\nFormatos de identificadores de cliente:")
    print(conteo_formatos.to_string())

    print("\nColumnas con valores nulos:")
    columnas_con_nulos = nulos[nulos > 0]

    if columnas_con_nulos.empty:
        print("Ninguna")
    else:
        print(columnas_con_nulos.to_string())

    # ------------------------------------------------------
    # GUARDAR RESUMEN
    # ------------------------------------------------------

    resultados.append({
        "fuente": archivo,
        "registros": total,
        "duplicados": duplicados,
        "celdas_nulas": total_nulos,
        "fechas_invalidas": fechas_invalidas,
        "cantidades_faltantes": cantidades_faltantes,
        "cantidades_cero": cantidades_cero,
        "cantidades_negativas": cantidades_negativas,
        "precios_invalidos": precios_invalidos,
        "costos_invalidos": costos_invalidos,
        "costos_inconsistentes": costos_inconsistentes,
        "descuentos_faltantes": descuentos_faltantes,
        "descuentos_negativos": descuentos_negativos,
        "descuentos_excesivos": descuentos_excesivos,
        "productos_sin_codigo": productos_sin_codigo,
        "categorias_formato_diferente": categorias_formato_diferente,
        "categorias_inconsistentes": categorias_inconsistentes,
        "clientes_sin_id": ids_faltantes,
        "ids_no_reconocidos": ids_no_reconocidos,
    })


# ==========================================================
# 5. EXPORTAR REPORTES
# ==========================================================

reporte = pd.DataFrame(resultados)

ruta_reporte = REPORT_DIR / "perfilamiento_calidad.csv"

reporte.to_csv(
    ruta_reporte,
    index=False,
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERFILAMIENTO FINALIZADO")
print(f"Total registros analizados: {reporte['registros'].sum()}")
print(f"Reporte guardado en: {ruta_reporte}")
print("=" * 60)