# Data Mart de ventas multicanal

Caso práctico del examen complexivo
Componente: Inteligencia de Negocios
Subcomponente: Data Warehouse y modelado dimensional

**Autor:** Katherine Cacuango
**Universidad Central del Ecuador** - Facultad de Ingeniería y Ciencias Aplicadas - Sistemas de Información

## Descripción

Solución de Inteligencia de Negocios que integra las ventas de tres canales (tienda física, comercio electrónico y distribuidores) en un Data Mart en PostgreSQL con esquema en estrella, y la presenta en un dashboard de Power BI. Incluye el perfilado de calidad de las fuentes, un ETL reproducible, la carga al Data Mart, consultas de validación y un reporte HTML de calidad de datos.

Los datos son **sintéticos**: los genera el script `scripts/generador_datos.py` con una semilla fija, por lo que siempre se obtienen los mismos archivos.

## Estructura del proyecto

```
DataMartVentas/
├── dashboard_ventas.pbix         Dashboard en Power BI (2 páginas)
├── requirements.txt              Dependencias de Python
├── data/
│   ├── raw/                      Fuentes originales (3 CSV)
│   └── processed/                ventas_limpias.csv (salida del ETL)
├── scripts/
│   ├── generador_datos.py        Genera las 3 fuentes
│   ├── perfilamiento_calidad.py  Perfilado de las fuentes crudas
│   ├── etl_ventas.py             Integra, limpia, valida y calcula medidas
│   ├── cargar_datamart.py        Carga el modelo en PostgreSQL
│   └── generar_reporte_html.py   Reporte HTML de calidad de datos
├── sql/
│   ├── crear_datamart.sql        Crea las tablas del modelo en estrella
│   └── consultas.sql             Validación, análisis y KPI
└── reports/                      Resultados generados (CSV, JSON y HTML)
```

## Requisitos

- Python 3.10 o superior (probado con 3.12 y 3.13)
- PostgreSQL y pgAdmin
- Power BI Desktop (solo para abrir el dashboard)

Instalar las dependencias de Python:

```
pip install -r requirements.txt
```

## Orden de ejecución

Ejecutar los comandos desde la carpeta raíz del proyecto.

1. Generar las fuentes:
   ```
   python scripts/generador_datos.py
   ```
   Produce los 3 CSV en `data/raw/`.

2. Perfilar las fuentes:
   ```
   python scripts/perfilamiento_calidad.py
   ```
   Produce `reports/perfilamiento_calidad.csv`.

3. Ejecutar el ETL:
   ```
   python scripts/etl_ventas.py
   ```
   Produce `data/processed/ventas_limpias.csv`, `reports/registros_rechazados.csv` y `reports/conciliacion_etl.csv`.

4. En pgAdmin, crear la base de datos `datamart_ventas` y ejecutar `sql/crear_datamart.sql`.
   Crea las 6 tablas del modelo.

5. Cargar el Data Mart:
   ```
   python scripts/cargar_datamart.py
   ```
   Carga las dimensiones y la tabla de hechos.

6. En pgAdmin, ejecutar `sql/consultas.sql`.
   Valida la carga y calcula los KPI.

7. Generar el reporte de calidad:
   ```
   python scripts/generar_reporte_html.py
   ```
   Produce `reports/Reporte_calidad_datos.html` y `reports/integridad_referencial.json`.

8. Abrir `dashboard_ventas.pbix` en Power BI Desktop.

Notas de ejecución:

- Los pasos 5 y 7 piden la contraseña de PostgreSQL por teclado. No se guarda en ningún archivo.
- La conexión usa `localhost`, puerto `5432`, base `datamart_ventas` y usuario `postgres`. El paso 7 también acepta las variables de entorno `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` y `PGPASSWORD`.
- Si PostgreSQL no está disponible, el reporte del paso 7 se genera igual, pero la sección de integridad referencial queda como pendiente.
- Si cambia la conexión a PostgreSQL, hay que actualizar el origen de datos del dashboard en Power BI.

## Resultados esperados

Conciliación del ETL (`reports/conciliacion_etl.csv`):

- Registros originales: 5.545
- Duplicados exactos eliminados: 45
- Registros rechazados: 16
- Registros válidos cargados: 5.484

Tras la carga, `fact_ventas` debe tener 5.484 filas y la integridad referencial debe ser del 100 %.

## Modelo dimensional

**Grano:** una fila por línea de producto vendida en una transacción de un canal.

- `fact_ventas` (hechos): claves de las dimensiones, `id_venta`, `fuente`, cantidad, precio, descuento, costo, venta bruta, venta neta, costo total y margen bruto.
- `dim_fecha`: fecha, año, trimestre, mes, nombre del mes y día.
- `dim_producto`: código, producto y categoría.
- `dim_cliente`: cliente y segmento (el par es único).
- `dim_canal`: canal.
- `dim_ubicacion`: sucursal y ciudad (el par es único).

## KPI del dashboard

1. Ventas Netas
2. Margen Bruto %
3. Unidades Vendidas
4. Descuento %
5. Crecimiento de Ventas % (frente al mismo período del año anterior)
6. Margen Bruto USD

## Supuestos y limitaciones

- Los datos son sintéticos y los problemas de calidad se inyectaron de forma controlada.
- Los descuentos faltantes se imputan en 0. Es un supuesto y no un valor confirmado.
- El comercio electrónico usa la sucursal virtual `WEB-CENTRAL`; su ciudad es la de envío del pedido.
- El segmento se trata como una clasificación asociada a la venta, no como un atributo único del cliente.
- Las cantidades negativas se rechazan con su motivo, porque en un sistema real podrían ser devoluciones.
- Agosto de 2026 contiene datos parciales (hasta el 23). Las comparaciones entre años usan enero a julio.
- Umbral de alerta de margen: caída de 5 puntos porcentuales frente al mismo período del año anterior.
