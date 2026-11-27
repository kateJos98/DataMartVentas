import random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
OUT = BASE_DIR / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

# ---------- Catalogos base ----------
productos = [  # id, nombre, categoria, precio, costo
    ("P001", "Laptop 14 pulgadas", "Electronica", 620.0, 480.0),
    ("P002", "Smartphone A20", "Electronica", 250.0, 190.0),
    ("P003", "Auriculares BT", "Electronica", 35.0, 22.0),
    ("P004", "Licuadora 600W", "Hogar", 48.0, 33.0),
    ("P005", "Cafetera", "Hogar", 62.0, 44.0),
    ("P006", "Silla de oficina", "Muebles", 95.0, 70.0),
    ("P007", "Escritorio", "Muebles", 140.0, 105.0),
    ("P008", "Zapatillas deportivas", "Calzado", 55.0, 36.0),
    ("P009", "Mochila", "Accesorios", 28.0, 17.0),
    ("P010", "Reloj inteligente", "Electronica", 80.0, 58.0),
]
sucursales = [("S01", "Quito"), ("S02", "Guayaquil"), ("S03", "Cuenca"), ("S04", "Ambato")]
segmentos = ["Consumidor", "Corporativo", "Mayorista"]
clientes = [f"{i:04d}" for i in range(1, 301)]
seg_cliente = {c: random.choice(segmentos) for c in clientes}

inicio = date(2025, 1, 1)


def fecha_rand():
    return inicio + timedelta(days=random.randint(0, 599))  # ene-2025 a ago-2026


filas = {"tienda": [], "web": [], "dist": []}

# ---------- TIENDA FISICA: fechas dd/mm/yyyy ----------
for i in range(1, 2501):
    p = random.choice(productos)
    cant = random.randint(1, 6)
    s = random.choice(sucursales)
    c = random.choice(clientes)
    f = fecha_rand()
    desc = round(random.choice([0, 0, 0, 0.05, 0.1]) * p[3] * cant, 2)
    filas["tienda"].append({
        "fecha_venta": f.strftime("%d/%m/%Y"), "id_venta": f"T-{i:05d}",
        "canal": "Tienda", "id_producto": p[0], "producto": p[1], "categoria": p[2],
        "id_cliente": c, "segmento_cliente": seg_cliente[c],
        "id_sucursal": s[0], "ciudad": s[1], "cantidad": cant,
        "precio_unitario": p[3], "descuento": desc, "costo_unitario": p[4]})

# ---------- WEB: fechas ISO, columnas con otros nombres, cliente 'C-1' ----------
for i in range(1, 1801):
    p = random.choice(productos)
    cant = random.randint(1, 6)
    c = random.choice(clientes)
    f = fecha_rand()
    desc = round(random.choice([0, 0, 0.1, 0.15]) * p[3] * cant, 2)
    filas["web"].append({
        "fecha": f.isoformat(), "orden": f"W{i:05d}", "canal": "Web",
        "sku": p[0], "nombre_producto": p[1].upper(), "categoria": p[2].lower(),
        "cliente": f"C-{int(c)}", "segmento": seg_cliente[c],
        "ciudad_envio": random.choice(["Quito", "Guayaquil", "Cuenca", "Ambato", "quito", "GUAYAQUIL"]),
        "unidades": cant, "precio": p[3], "descuento_usd": desc, "costo": p[4]})

# ---------- DISTRIBUIDORES: fechas dd-mm-yy, importes como texto con coma ----------
for i in range(1, 1201):
    p = random.choice(productos)
    cant = random.randint(1, 6) * random.randint(3, 10)  # compras al por mayor
    c = random.choice(clientes)
    f = fecha_rand()
    base = random.choice([0.1, 0.15, 0.2])
    if f.year == 2026 and p[2] == "Electronica":
        base = 0.30  # <- deterioro de margen intencional
    desc = round(base * p[3] * cant, 2)
    s = random.choice(sucursales)
    filas["dist"].append({
        "Fecha": f.strftime("%d-%m-%y"), "ID Venta": f"D{i:05d}",
        "Canal": "Distribuidor", "Cod Producto": p[0], "Producto": p[1],
        "Categoria": p[2], "Cod Cliente": c, "Segmento": "Mayorista",
        "Sucursal": s[0],
        "Ciudad": s[1],
        "Cantidad": cant, "Precio Unit": f"{p[3]:.2f}".replace(".", ","),
        "Descuento": f"{desc:.2f}".replace(".", ","), "Costo Unit": f"{p[4]:.2f}".replace(".", ",")})

tienda, web, dist = (pd.DataFrame(filas[k]) for k in ("tienda", "web", "dist"))




# ==========================================================
# PROBLEMAS DE CALIDAD INTENCIONALES
# ==========================================================

# Funciones auxiliares
def duplicar(df, n):
    return pd.concat(
        [df, df.sample(n, random_state=1)],
        ignore_index=True
    )


def nulos(df, columna, n, semilla):
    indices = df.sample(n, random_state=semilla).index
    df.loc[indices, columna] = None
    return df


# ==========================================================
# 1. VALORES FALTANTES
# ==========================================================

# Tienda fisica
tienda = nulos(tienda, "id_cliente", 20, 11)
tienda = nulos(tienda, "ciudad", 5, 12)
tienda = nulos(tienda, "descuento", 20, 13)

# Ecommerce
web = nulos(web, "cliente", 15, 14)
web = nulos(web, "segmento", 6, 15)

# Distribuidores
dist = nulos(dist, "Cod Producto", 10, 16)
dist = nulos(dist, "Descuento", 15, 17)


# ==========================================================
# 2. CANTIDADES INVALIDAS
# ==========================================================

# Cantidades negativas en tienda fisica
tienda.loc[
    tienda.sample(8, random_state=21).index,
    "cantidad"
] = -1

# Cantidades iguales a cero en ecommerce
web.loc[
    web.sample(8, random_state=22).index,
    "unidades"
] = 0


# ==========================================================
# 3. COSTOS INCONSISTENTES
# ==========================================================

# Costos diferentes a los establecidos en el catalogo
tienda.loc[
    tienda.sample(8, random_state=23).index,
    "costo_unitario"
] = 999.0


# ==========================================================
# 4. CATEGORIAS CON DIFERENCIAS DE ESCRITURA
# ==========================================================

indices_electronica = tienda[
    tienda["categoria"] == "Electronica"
].sample(15, random_state=24).index

tienda.loc[
    indices_electronica[:8],
    "categoria"
] = "electronica "

tienda.loc[
    indices_electronica[8:],
    "categoria"
] = "Electrónica"


# ==========================================================
# 5. REGISTROS DUPLICADOS EXACTOS
# ==========================================================

# Se duplican al final para conservar copias identicas
tienda = duplicar(tienda, 15)
web = duplicar(web, 15)
dist = duplicar(dist, 15)



tienda.to_csv(f"{OUT}/ventas_tienda_fisica.csv", index=False, encoding="utf-8")
web.to_csv(f"{OUT}/ventas_ecommerce.csv", index=False, encoding="utf-8")
dist.to_csv(f"{OUT}/ventas_distribuidor.csv", index=False, encoding="utf-8")
print("\nCOLUMNAS DE TIENDA:")
print(tienda.columns.tolist() )

print("\nCOLUMNAS DE WEB:")
print(web.columns.tolist())

print("\nCOLUMNAS DE DISTRIBUIDORES:")
print(dist.columns.tolist())
print("tienda:", tienda.shape, "| web:", web.shape, "| distribuidores:", dist.shape)
