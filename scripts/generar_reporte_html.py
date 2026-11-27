"""Genera reports/Reporte_calidad_datos.html desde CSV reales.
Ejecutar: python scripts/generar_reporte_html.py
Requiere pandas y psycopg2-binary. Consulta PostgreSQL en localhost:5432.
"""
from pathlib import Path
from datetime import datetime
import html, json, unicodedata
import pandas as pd

ROOT=Path(__file__).resolve().parent.parent
RAW=ROOT/'data'/'raw'; PROC=ROOT/'data'/'processed'; REPORT=ROOT/'reports'
REPORT.mkdir(exist_ok=True,parents=True)
SRC={
 'ventas_tienda_fisica.csv':('Tienda física','🏬',{'date':'fecha_venta','product':'id_producto','client':'id_cliente','qty':'cantidad','price':'precio_unitario','cost':'costo_unitario','discount':'descuento','category':'categoria'},'%d/%m/%Y'),
 'ventas_ecommerce.csv':('E-commerce','🛒',{'date':'fecha','product':'sku','client':'cliente','qty':'unidades','price':'precio','cost':'costo','discount':'descuento_usd','category':'categoria'},'%Y-%m-%d'),
 'ventas_distribuidor.csv':('Distribuidores','🚚',{'date':'Fecha','product':'Cod Producto','client':'Cod Cliente','qty':'Cantidad','price':'Precio Unit','cost':'Costo Unit','discount':'Descuento','category':'Categoria'},'%d-%m-%y')}
CAT={'P001':('Electronica',480),'P002':('Electronica',190),'P003':('Electronica',22),'P004':('Hogar',33),'P005':('Hogar',44),'P006':('Muebles',70),'P007':('Muebles',105),'P008':('Calzado',36),'P009':('Accesorios',17),'P010':('Electronica',58)}
def esc(x):return html.escape(str(x))
def num(s):return pd.to_numeric(s.astype('string').str.strip().str.replace(',','.',regex=False),errors='coerce')
def norm(x):
 if pd.isna(x):return ''
 return ''.join(c for c in unicodedata.normalize('NFD',str(x).strip().lower()) if unicodedata.category(c)!='Mn')
def fmt(n):return f'{int(n):,}'.replace(',','.')
def pc(n,d):return round(n*100/d,2) if d else 0
def perc(v):return f'{v:.2f}'.replace('.',',')+' %'
def required(s):return s.notna() & s.astype('string').str.strip().ne('')
def valid_customer(s):return required(s) & ~s.astype('string').str.upper().eq('DESCONOCIDO')
def meter(title,before,after):
 return f'<div class="metric"><div class="ring" style="--p:{after:.4f}"><div><strong>{perc(after)}</strong></div></div><b>{title}</b><small>Antes: {perc(before)}</small></div>'

profile_path=REPORT/'perfilamiento_calidad.csv'; clean_path=PROC/'ventas_limpias.csv'; reconcile_path=REPORT/'conciliacion_etl.csv'
for f in [profile_path,clean_path,reconcile_path]:
 if not f.exists():raise SystemExit(f'Falta {f}. Ejecuta primero perfilamiento_calidad.py y etl_ventas.py.')
profile=pd.read_csv(profile_path); clean=pd.read_csv(clean_path,dtype='string'); recon=pd.read_csv(reconcile_path)
recon_d=dict(zip(recon['concepto'],recon['filas']))
original=int(recon_d.get('Registros originales',profile['registros'].sum())); loaded=len(clean)
removed=int(recon_d.get('Duplicados eliminados',0)); rejected=int(recon_d.get('Registros rechazados',0))
if original!=loaded+removed+rejected:raise SystemExit('Error de conciliación: registros originales no coinciden con cargados + excluidos.')

# Métricas calculadas con definiciones explícitas sobre filas, no suma de incidencias.
raw_complete=raw_unique=raw_valid=raw_consistent=0
all_rules=[]; cards=[]; bars=[]; raw_count=0
for file,(name,emoji,c,date_format) in SRC.items():
 path=RAW/file
 if not path.exists():raise SystemExit(f'Falta CSV de origen: {path}')
 df=pd.read_csv(path,dtype='string'); n=len(df); raw_count+=n
 p=df[c['product']].astype('string').str.strip().str.upper(); client=df[c['client']].astype('string').str.strip(); discount=num(df[c['discount']]); qty=num(df[c['qty']]); price=num(df[c['price']]); cost=num(df[c['cost']]); date=pd.to_datetime(df[c['date']],format=date_format,errors='coerce')
 category=df[c['category']].map(norm); expected=p.map({k:norm(v[0]) for k,v in CAT.items()}); ecost=p.map({k:v[1] for k,v in CAT.items()})
 filled=(required(p)&required(client)&required(df[c['discount']])&required(df[c['date']])&required(df[c['qty']])&required(df[c['price']])&required(df[c['cost']])&required(df[c['category']]))
 unique=~df.duplicated()
 validity=date.notna()&qty.gt(0).fillna(False)&price.gt(0).fillna(False)&cost.ge(0).fillna(False)&discount.ge(0).fillna(False)&discount.le(qty*price).fillna(False)
 consistency=expected.notna() & category.eq(expected).fillna(False) & cost.sub(ecost).abs().le(0.01).fillna(False) & valid_customer(client)
 raw_complete+=int(filled.sum());raw_unique+=int(unique.sum());raw_valid+=int(validity.sum());raw_consistent+=int(consistency.sum())
 rules=[('Completitud','Código de producto faltante',int((~required(p)).sum())),('Completitud','Descuento faltante',int(discount.isna().sum())),('Completitud','Cliente sin ID',int((~required(client)).sum())),('Unicidad','Filas duplicadas',int(df.duplicated().sum())),('Validez','Fechas inválidas',int(date.isna().sum())),('Validez','Cantidad ≤ 0 o ausente',int((~qty.gt(0).fillna(False)).sum())),('Validez','Precio ≤ 0 o ausente',int((~price.gt(0).fillna(False)).sum())),('Validez','Costo negativo o ausente',int((~cost.ge(0).fillna(False)).sum())),('Validez','Descuento negativo',int(discount.lt(0).fillna(False).sum())),('Validez','Descuento excesivo',int(discount.gt(qty*price).fillna(False).sum())),('Consistencia','Categoría distinta del catálogo',int((expected.notna() & category.ne(expected).fillna(False)).sum())),('Consistencia','Costo distinto del catálogo',int((ecost.notna() & cost.sub(ecost).abs().gt(.01).fillna(False)).sum()))]
 nulls=df.isna().sum(); nulls=nulls[nulls>0]
 nr=''.join(f'<tr><td>{esc(col)}</td><td>{fmt(v)}</td><td>{perc(pc(v,n))}</td></tr>' for col,v in nulls.items()) or '<tr><td colspan="3">Sin valores nulos</td></tr>'
 rr=''.join(f'<tr><td>{esc(dim)}</td><td>{esc(rule)}</td><td>{fmt(v)}</td></tr>' for dim,rule,v in rules)
 agg={d:sum(v for dd,r,v in rules if dd==d) for d in ['Completitud','Unicidad','Validez','Consistencia']}; maxv=max(1,*agg.values())
 issues=''.join(f'<div class="issue-row"><span>{esc(dim)}</span><div class="track"><i style="width:{pc(v,maxv):.2f}%"></i></div><b>{fmt(v)}</b></div>' for dim,v in agg.items())
 kept=int((clean['fuente']==file).sum())
 cards.append(f'''<article class="source-card"><div class="source-head"><div><span class="source-icon">{emoji}</span><h3>{name}</h3></div><span class="pill">{fmt(n)} registros</span></div><div class="source-statline"><span>Originales<b>{fmt(n)}</b></span><span>Después del ETL<b>{fmt(kept)}</b></span><span>Duplicados<b>{fmt(int(df.duplicated().sum()))}</b></span></div><div class="source-content"><h4>Incidencias por dimensión</h4>{issues}<details><summary>Reglas evaluadas <span>⌄</span></summary><div class="table-scroll"><table><thead><tr><th>Dimensión</th><th>Regla</th><th>Casos</th></tr></thead><tbody>{rr}</tbody></table></div></details><details><summary>Nulos por columna <span>⌄</span></summary><div class="table-scroll"><table><thead><tr><th>Columna</th><th>Nulos</th><th>%</th></tr></thead><tbody>{nr}</tbody></table></div></details></div></article>''')
 bars.append((name,n,kept))

if raw_count!=original:raise SystemExit('Los CSV originales no coinciden con la conciliación ETL.')
clean_complete=(clean[['fecha','id_producto','id_cliente','cantidad','precio_unitario','costo_unitario','descuento','categoria']].apply(required).all(axis=1))
clean_unique=~clean.duplicated(subset=['fuente','id_venta'])
clean_qty=num(clean['cantidad']);clean_price=num(clean['precio_unitario']);clean_cost=num(clean['costo_unitario']);clean_discount=num(clean['descuento']);clean_date=pd.to_datetime(clean['fecha'],errors='coerce')
clean_valid=clean_date.notna()&clean_qty.gt(0).fillna(False)&clean_price.gt(0).fillna(False)&clean_cost.ge(0).fillna(False)&clean_discount.ge(0).fillna(False)&clean_discount.le(clean_qty*clean_price).fillna(False)
clean_prod=clean['id_producto'].str.upper();clean_cat=clean['categoria'].map(norm)
clean_consistent=clean_prod.isin(CAT)&clean_cat.eq(clean_prod.map({k:norm(v[0]) for k,v in CAT.items()})).fillna(False)&valid_customer(clean['id_cliente'])

# DIAGNOSTICO DE CONSISTENCIA - SOLO LECTURA

expected_cat = clean_prod.map({
    k: norm(v[0]) for k, v in CAT.items()
})

expected_cost = clean_prod.map({
    k: v[1] for k, v in CAT.items()
})

clean_cost = num(clean["costo_unitario"])

# Evaluar las reglas por separado
falla_producto = ~clean_prod.isin(CAT)

falla_categoria = ~clean_cat.eq(
    expected_cat
).fillna(False)

falla_cliente = ~valid_customer(
    clean["id_cliente"]
).fillna(False)

falla_costo = ~clean_cost.sub(
    expected_cost
).abs().le(0.01).fillna(False)

# Reglas originales del reporte HTML
fallas_originales = (
    falla_producto |
    falla_categoria |
    falla_cliente
)

# Reglas incluyendo costo del catalogo
fallas_completas = (
    fallas_originales |
    falla_costo
)

print("\n========== DIAGNOSTICO DE CONSISTENCIA ==========")

print("Total de registros:", len(clean))
print("Productos fuera del catalogo:", int(falla_producto.sum()))
print("Categorias inconsistentes:", int(falla_categoria.sum()))
print("Clientes invalidos:", int(falla_cliente.sum()))
print("Costos inconsistentes:", int(falla_costo.sum()))

print("\nInconsistentes segun HTML original:",
      int(fallas_originales.sum()))

print("Inconsistentes incluyendo costo:",
      int(fallas_completas.sum()))

print("\nPORCENTAJE SEGUN HTML ORIGINAL:",
      pc(int((~fallas_originales).sum()), len(clean)), "%")

print("\nREGISTROS INCONSISTENTES:")

columnas = [
    "fuente",
    "id_venta",
    "id_producto",
    "categoria",
    "id_cliente",
    "costo_unitario"
]

detalle = clean.loc[
    fallas_completas, columnas
].copy()

detalle["falla_producto"] = falla_producto[fallas_completas].values
detalle["falla_categoria"] = falla_categoria[fallas_completas].values
detalle["falla_cliente"] = falla_cliente[fallas_completas].values
detalle["falla_costo"] = falla_costo[fallas_completas].values

print(detalle.to_string(index=False))

print("=================================================\n")


metrics=[('Completitud',pc(raw_complete,original),pc(int(clean_complete.sum()),loaded)),('Unicidad',pc(raw_unique,original),pc(int(clean_unique.sum()),loaded)),('Validez',pc(raw_valid,original),pc(int(clean_valid.sum()),loaded)),('Consistencia',pc(raw_consistent,original),pc(int(clean_consistent.sum()),loaded))]

# Integridad referencial: consultar SIEMPRE PostgreSQL al generar el HTML.
# No reutilizar un JSON antiguo como si fuera una validación actual.
import os
integrity = None
try:
 import psycopg2
 from psycopg2 import sql
 db_host = os.getenv('PGHOST', 'localhost')
 db_port = int(os.getenv('PGPORT', '5432'))
 db_name = os.getenv('PGDATABASE', 'datamart_ventas')
 db_user = os.getenv('PGUSER', 'postgres')
 db_password = os.getenv('PGPASSWORD')
 if not db_password:
  from getpass import getpass
  db_password = getpass('Contraseña de PostgreSQL (no se guarda): ')
 with psycopg2.connect(host=db_host, port=db_port, dbname=db_name,
                       user=db_user, password=db_password, connect_timeout=8) as conn:
  with conn.cursor() as cur:
   cur.execute("""
    SELECT COUNT(*) AS total_ventas,
           COUNT(*) FILTER (WHERE d.fecha_key IS NOT NULL
                             AND p.producto_key IS NOT NULL
                             AND c.cliente_key IS NOT NULL
                             AND ca.canal_key IS NOT NULL
                             AND u.ubicacion_key IS NOT NULL) AS ventas_integras
    FROM fact_ventas f
    LEFT JOIN dim_fecha d ON f.fecha_key = d.fecha_key
    LEFT JOIN dim_producto p ON f.producto_key = p.producto_key
    LEFT JOIN dim_cliente c ON f.cliente_key = c.cliente_key
    LEFT JOIN dim_canal ca ON f.canal_key = ca.canal_key
    LEFT JOIN dim_ubicacion u ON f.ubicacion_key = u.ubicacion_key
   """)
   t, good = map(int, cur.fetchone())
   if t != loaded:
    raise ValueError(f'PostgreSQL tiene {t} ventas, pero el CSV procesado tiene {loaded}. Revisa la carga antes de generar el reporte.')
   if t <= 0:
    raise ValueError('La tabla fact_ventas está vacía.')
   integrity = {'total':t,'good':good,'bad':t-good,'pct':pc(good,t)}
   (REPORT/'integridad_referencial.json').write_text(
      json.dumps({'total_ventas':t,'ventas_integras':good,
                  'ventas_con_error':t-good,'integridad_porcentaje':pc(good,t)},
                 ensure_ascii=False,indent=2),encoding='utf-8')
except Exception as exc:
 raise SystemExit(f'No se pudo verificar la integridad en PostgreSQL: {exc}\n'
                  'Verifica que PostgreSQL esté encendido, las credenciales y las claves del modelo. '
                  'No se generó un reporte con datos de integridad obsoletos.')

maxbar=max(x[1] for x in bars)
bar_html=''.join(f'<div class="bar-row"><div class="bar-label">{esc(name)}</div><div class="bar-pair"><div class="bar original" style="width:{max(8,pc(n,maxbar)):.2f}%">{fmt(n)}</div><div class="bar clean" style="width:{max(8,pc(kept,maxbar)):.2f}%">{fmt(kept)}</div></div></div>' for name,n,kept in bars)
metric_html=''.join(meter(name,b,a) for name,b,a in metrics)
if integrity:
 metric_html+=f'<div class="metric"><div class="ring" style="--p:{integrity["pct"]}"><div><strong>{perc(integrity["pct"])}</strong></div></div><b>Integridad referencial</b><small>Validada en PostgreSQL</small></div>'
 integrity_html=f'<span class="tag">✓ Verificada</span></div><div class="verified"><div><small>Ventas evaluadas</small><strong>{fmt(integrity["total"])}</strong></div><div><small>Ventas íntegras</small><strong>{fmt(integrity["good"])}</strong></div><div><small>Con error</small><strong>{fmt(integrity["bad"])}</strong></div><div><small>Integridad</small><strong>{perc(integrity["pct"])}</strong></div></div>'
else:
 metric_html+='<div class="metric"><div class="ring" style="--p:0"><div><strong>—</strong></div></div><b>Integridad referencial</b><small>Falta resultado SQL</small></div>'
 integrity_html='<span class="tag pending">Pendiente</span></div><p class="note">Agrega el resultado de PostgreSQL en <code>reports/integridad_referencial.json</code>.</p>'
comparison=''.join(f'<tr><td><b>{name}</b></td><td>{perc(b)}</td><td class="good">{perc(a)}</td><td>{"+" if a-b>0 else ""}{(f"{a-b:.2f}").replace(".",",")} pp</td></tr>' for name,b,a in metrics)
comparison+=f'<tr><td><b>Integridad referencial</b></td><td>—</td><td class="good">{perc(integrity["pct"]) if integrity else "Pendiente"}</td><td>—</td></tr>'

CSS='''
.pbi-frame{width:100%;height:min(76vh,850px);min-height:540px;border:1px solid var(--line);border-radius:12px;background:#f5faf6}.pbi-open{color:#0b6548;font-weight:700;font-size:13px;text-decoration:none}.pbi-open:hover{text-decoration:underline}@media(max-width:650px){.pbi-frame{min-height:460px;height:68vh}}

:root{--green:#07563d;--green2:#168357;--mint:#dff5e7;--bg:#f1f7f3;--text:#123a2e;--muted:#647c72;--line:#dceae1}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--text)}.hero{background:linear-gradient(115deg,#063f31,#0d6347 65%,#8fd6a6);color:#fff;padding:25px 34px}.hero h1{margin:6px 0;font-size:29px}.hero p{margin:0;color:#d8f5e5}.brand{font-size:12px;letter-spacing:1px;font-weight:800}.layout{display:grid;grid-template-columns:205px minmax(0,1fr)}aside{background:#e5f3e9;border-right:1px solid var(--line);padding:20px 12px;position:sticky;top:0;height:100vh}aside a{display:block;text-decoration:none;color:#215a44;padding:13px;border-radius:11px;font-size:13px;font-weight:700}aside a:hover,aside a:first-child{background:#0b6548;color:#fff}main{padding:23px;max-width:1700px;width:100%;margin:auto}section{scroll-margin-top:18px;margin-bottom:22px}.grid{display:grid;gap:13px}.kpis{grid-template-columns:repeat(4,minmax(0,1fr))}.card,.source-card{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:0 3px 14px #174b2b09;min-width:0}.card{padding:18px}.kpi .ico{font-size:24px;color:#0b764b}.kpi .caption{color:var(--muted);font-size:13px;margin:10px 0 7px}.kpi strong{font-size:31px}.section-title{font-size:19px;margin:0 0 15px;color:var(--green)}.metrics{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}.metric{text-align:center}.ring{width:min(120px,100%);aspect-ratio:1;border-radius:50%;background:conic-gradient(#26a563 calc(var(--p)*1%),#e4efe7 0);display:grid;place-items:center;margin:4px auto 12px}.ring>div{background:white;border-radius:50%;width:78%;height:78%;display:grid;place-items:center}.ring strong{font-size:17px}.metric b{display:block;font-size:13px}.metric small{display:block;color:var(--muted);font-size:11px;margin-top:5px}.two{grid-template-columns:1.1fr 1fr}.bar-row{display:grid;grid-template-columns:110px 1fr;gap:10px;align-items:center;margin:16px 0}.bar-label{font-size:12px;font-weight:700}.bar-pair{display:grid;gap:4px}.bar{height:20px;border-radius:0 6px 6px 0;display:flex;align-items:center;justify-content:flex-end;padding-right:8px;color:#fff;font-size:11px;font-weight:700}.bar.original{background:#0b6548}.bar.clean{background:#66c889}.legend{color:var(--muted);font-size:11px}.verified{background:#e4f7e9;border-radius:12px;padding:20px;display:grid;grid-template-columns:repeat(4,1fr);gap:8px;text-align:center}.verified small{display:block;font-size:11px;color:#527b62}.verified strong{display:block;font-size:23px;margin-top:8px}.tag{background:#d5f3de;color:#12653e;padding:7px 11px;border-radius:8px;font-size:12px;font-weight:800}.tag.pending{background:#fff2d9;color:#8c5900}.cardhead{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:16px}.cardhead h2{margin:0;font-size:19px}.sources{grid-template-columns:repeat(3,minmax(0,1fr))}.source-card{overflow:hidden}.source-head{padding:15px;background:#dcf3e4;display:flex;align-items:center;justify-content:space-between;gap:7px}.source-head>div{display:flex;align-items:center;gap:7px}.source-head h3{font-size:16px;margin:0}.source-icon{font-size:22px}.pill{background:#f7fff9;border:1px solid #c6e7d1;padding:6px;border-radius:20px;font-size:10px;font-weight:700;white-space:nowrap}.source-statline{display:flex;justify-content:space-around;padding:15px 7px;border-bottom:1px solid var(--line);font-size:10px;color:var(--muted)}.source-statline b{display:block;font-size:18px;color:var(--text)}.source-content{padding:14px}.source-content h4{font-size:13px;margin:0 0 15px}.issue-row{display:grid;grid-template-columns:91px 1fr 30px;gap:7px;align-items:center;font-size:11px;margin:12px 0}.track{height:10px;border-radius:9px;background:#e7f0e9;overflow:hidden}.track i{display:block;height:100%;background:linear-gradient(90deg,#188e5a,#69c98d);border-radius:9px}.issue-row b{text-align:right}details{border-top:1px solid var(--line);margin-top:12px}summary{cursor:pointer;padding:12px 0;font-size:12px;font-weight:700;color:#17684b}.table-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:12px}th{background:#e7f4ec;color:#195b42;text-align:left}td,th{padding:10px 9px;border-bottom:1px solid #e7efe9}.good{color:#168553;font-weight:800}.etl-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.etl-stats>div{background:#e8f7ed;border-radius:12px;padding:16px;text-align:center}.etl-stats strong{font-size:26px;display:block}.etl-stats small{color:#5d7767}.note{font-size:12px;color:#5c7669;background:#f4faf5;border-left:3px solid #60bb80;padding:11px 14px;border-radius:7px;margin-top:14px}footer{text-align:center;font-size:11px;color:#71867b;padding:15px}@media(max-width:1250px){.sources{grid-template-columns:1fr 1fr}.metrics{grid-template-columns:repeat(3,1fr)}}@media(max-width:900px){.layout{grid-template-columns:1fr}aside{position:static;height:auto;display:flex;flex-wrap:wrap;padding:7px}aside a{padding:9px}.two{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}main{padding:13px}}@media(max-width:650px){.sources{grid-template-columns:1fr}.metrics{grid-template-columns:repeat(2,1fr)}.verified{grid-template-columns:repeat(2,1fr)}.hero h1{font-size:22px}}@media print{aside{display:none}.layout{display:block}.card,.source-card{break-inside:avoid}body{background:#fff}}
'''
html_out=f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Dashboard de calidad de datos | Data Mart Multicanal</title><style>{CSS}</style></head><body><header class="hero"><div class="brand">BUSINESS INTELLIGENCE · CASO 1</div><h1>Reporte de Calidad de Datos</h1><p>Data Mart Multicanal · Perfilamiento · ETL · PostgreSQL</p></header><div class="layout"><aside><a href="#resumen">◫ Resumen</a><a href="#metricas">◉ Calidad de datos</a><a href="#fuentes">▥ Por fuente</a><a href="#etl">↗ Después del ETL</a><a href="#integridad">✓ Integridad referencial</a><a href="#powerbi">▣ Power BI</a></aside><main><section id="resumen"><div class="grid kpis"><div class="card kpi"><div class="ico">▤</div><div class="caption">Registros originales</div><strong>{fmt(original)}</strong></div><div class="card kpi"><div class="ico">✓</div><div class="caption">Registros cargados</div><strong>{fmt(loaded)}</strong></div><div class="card kpi"><div class="ico">⊘</div><div class="caption">Duplicados eliminados</div><strong>{fmt(removed)}</strong></div><div class="card kpi"><div class="ico">◇</div><div class="caption">Registros rechazados</div><strong>{fmt(rejected)}</strong></div></div></section><section id="metricas"><div class="card"><h2 class="section-title">Métricas de calidad · Antes y después del ETL</h2><div class="metrics">{metric_html}</div></div></section><section class="grid two"><div class="card"><h2 class="section-title">Registros por fuente</h2>{bar_html}<p class="legend">🟩 Oscuro: originales &nbsp; 🟢 Claro: cargados</p></div><div class="card" id="integridad"><div class="cardhead"><h2>Integridad referencial · PostgreSQL</h2>{integrity_html}</div></section><section id="fuentes"><h2 class="section-title">Perfilamiento individual por fuente</h2><div class="grid sources">{''.join(cards)}</div></section><section class="grid two" id="etl"><div class="card"><h2 class="section-title">Comparación de métricas</h2><div class="table-scroll"><table><thead><tr><th>Métrica</th><th>Antes</th><th>Después</th><th>Variación</th></tr></thead><tbody>{comparison}</tbody></table></div></div><div class="card"><h2 class="section-title">Conciliación del ETL</h2><div class="etl-stats"><div><small>Origen</small><strong>{fmt(original)}</strong></div><div><small>Excluidos</small><strong>{fmt(removed+rejected)}</strong></div><div><small>Cargados</small><strong>{fmt(loaded)}</strong></div></div><p class="note">Las incidencias pueden coincidir en una fila. Un cliente «DESCONOCIDO» puede mantener una clave válida en PostgreSQL.</p></div></section><section id="powerbi"><div class="card"><div class="cardhead"><h2 class="section-title" style="margin:0">Dashboard comercial · Power BI</h2><a class="pbi-open" href="https://app.powerbi.com/view?r=eyJrIjoiODY2M2Q0MDctYTg1MS00MzM1LWEyNWQtZDRiZDE0YTBjMzg1IiwidCI6IjhjYTUyZTJiLTFkMjAtNDI3NC05YTEzLWJkNzZlY2NiODFkMSIsImMiOjR9" target="_blank" rel="noopener noreferrer">Abrir en Power BI ↗</a></div><iframe class="pbi-frame" title="dashboard_ventas" src="https://app.powerbi.com/view?r=eyJrIjoiODY2M2Q0MDctYTg1MS00MzM1LWEyNWQtZDRiZDE0YTBjMzg1IiwidCI6IjhjYTUyZTJiLTFkMjAtNDI3NC05YTEzLWJkNzZlY2NiODFkMSIsImMiOjR9" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div></section><footer>Generado desde CSV de perfilamiento, ETL y resultado SQL · {datetime.now().strftime('%d/%m/%Y %H:%M')}</footer></main></div></body></html>'''
output=REPORT/'Reporte_calidad_datos.html';output.write_text(html_out,encoding='utf-8');print('Dashboard generado:',output)
print('Métricas:',metrics)
print('Integridad:',integrity)
