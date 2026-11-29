"""Exporta la base y el análisis a un Excel navegable.

Uso: python exportar_excel.py <carpeta_db> <carpeta_analisis> <salida.xlsx>
"""
import sys, json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.comments import Comment

DB, D, OUT = sys.argv[1:4]
S = pd.read_csv(f"{DB}/snapshots.csv"); P = pd.read_csv(f"{DB}/proyectos.csv"); K = pd.read_csv(f"{DB}/kpis_mensuales.csv")
st = pd.read_csv(f"{D}/alm_mensual.csv"); R = json.load(open(f"{D}/resumen.json"))
NAVY = "10234E"; ORANGE = "FF6700"
H = Font(name="Arial", bold=True, color="FFFFFF", size=10)
HF = PatternFill("solid", fgColor=NAVY)
F = Font(name="Arial", size=10)
B = Font(name="Arial", size=10, bold=True)
BLUE = Font(name="Arial", size=10, color="0000FF")
thin = Side(style="thin", color="D0D5E0")
wb = Workbook()


def sheet(name, df, widths=None, fmt=None, note=None):
    ws = wb.create_sheet(name)
    r0 = 1
    if note:
        ws.cell(1, 1, note).font = Font(name="Arial", size=9, italic=True, color="555555")
        r0 = 3
    for j, c in enumerate(df.columns, 1):
        cell = ws.cell(r0, j, c); cell.font = H; cell.fill = HF
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), r0 + 1):
        for j, v in enumerate(row, 1):
            if isinstance(v, float) and pd.isna(v):
                v = None
            c = ws.cell(i, j, v); c.font = F
            if fmt and df.columns[j - 1] in fmt:
                c.number_format = fmt[df.columns[j - 1]]
    ws.freeze_panes = ws.cell(r0 + 1, 2)
    ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(df.columns))}{r0 + len(df)}"
    for j, c in enumerate(df.columns, 1):
        w = (widths or {}).get(c) or min(45, max(10, len(str(c)) + 2, int(df[c].astype(str).str.len().quantile(0.9)) + 2 if len(df) else 10))
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[r0].height = 32
    return ws, r0


NUM = "#,##0;(#,##0);-"; DEC = "#,##0.0"; PCT = "0.0%"

# ---------------- LEEME ----------------
ws = wb.active; ws.title = "LEEME"
lines = [
    ("Base de proyectos de energía de Chile: almacenamiento, generación y transmisión", B),
    ("Energy and Transport · construida a partir de los «Reportes de proyectos en Construcción e Inversión en el Sector Energía» (Ministerio de Energía).", F),
    (f"Cobertura: {S.mes.min()[:7]} a {S.mes.max()[:7]} ({S.mes.nunique()} reportes mensuales). {len(P)} proyectos únicos, {len(S)} registros mes-proyecto.", F),
    ("", F),
    ("Cómo actualizar cada mes", B),
    ("1. Descargar el nuevo reporte mensual (PDF) desde energia.gob.cl y guardarlo en la carpeta reportes_pdf/.", F),
    ("2. Ejecutar:  python scripts/actualizar.py   (reconstruye base, análisis, gráficos, mapas y este Excel).", F),
    ("3. Revisar la hoja Control_calidad: compara los totales leídos de las tablas con los publicados en el resumen del reporte.", F),
    ("4. Opcional: completar coordenadas exactas en db/coordenadas_manual.csv (proyecto_id, nombre, lat, lon, fuente); la base las usa en lugar del centroide comunal.", F),
    ("", F),
    ("Hojas", B),
    ("Almacenamiento_mensual: stock por etapa (operación, pruebas, construcción, declarado CNE sin obras, SEIA), duración y costos unitarios. Columnas en azul = datos; negras = fórmulas.", F),
    ("Alm_foto_actual: cada sistema de almacenamiento con su etapa vigente, fechas, atraso de COD y ubicación.", F),
    ("Gen_foto_actual: centrales de generación (pruebas, construcción, aprobadas e ingresadas a SEIA, nuevas en operación).", F),
    ("Proyectos: maestro de todos los proyectos (generación, almacenamiento, transmisión, hidrógeno) con su historial de etapas.", F),
    ("Snapshots: cada fila de cada tabla de cada reporte (dato bruto normalizado). Es la tabla base: todo lo demás se deriva de ella.", F),
    ("KPIs_reporte: indicadores del resumen y del texto de cada reporte (capacidad instalada, inversión, SEIA, metas).", F),
    ("Inversion_mensual, SEIA_mensual, Revisiones_COD, Proyeccion_almacenamiento: tablas de análisis.", F),
    ("Control_calidad: totales de tablas vs resumen del reporte, e inconsistencias detectadas en la fuente.", F),
    ("", F),
    ("Definiciones clave", B),
    ("Etapas: seia_admitido → seia_aprobado → construccion → pruebas → nuevo_en_operacion. «Operación» de almacenamiento = stock total del país informado por el Ministerio.", F),
    ("Ejecución (Ministerio) = declarado en construcción ante la CNE + construcción física + pruebas + operación. Declarado CNE sin obras = ejecución − operación − pruebas − construcción.", F),
    ("SEIA almacenamiento: solo proyectos stand-alone. Los BESS asociados a parques solares/eólicos se tramitan dentro del proyecto de generación.", F),
    ("proyecto_id: identificador estable entre meses. Se vincula por nombre normalizado, alias «(Ex-…)» y similitud de nombre + región + MW.", F),
    ("Ubicación: punto representativo de la comuna (cartografía BCN). precision_geo indica si es comuna, región o coordenada manual.", F),
    ("", F),
    ("Fuentes", B),
    ("Ministerio de Energía, División de Desarrollo de Proyectos: reportes mensuales oct-2025 a oct-2026, que a su vez citan CEN (Infotécnica, PGP, seguimiento de obras), CNE (declaración en construcción, capacidad instalada) y SEA (e-SEIA).", F),
    ("Cartografía comunal y regional: Biblioteca del Congreso Nacional (vía paquete react-chile-map, licencia MIT).", F),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(i, 1, t); c.font = f; c.alignment = Alignment(wrap_text=True, vertical="top")
ws.cell(1, 1).font = Font(name="Arial", bold=True, size=14, color=NAVY)
ws.column_dimensions["A"].width = 150

# ---------------- Almacenamiento mensual (con fórmulas) ----------------
cols = ["mes", "operacion_mw", "nuevo_op_mw", "nuevo_op_mwh", "pruebas_mw", "pruebas_mwh", "pruebas_n", "construccion_mw",
        "construccion_mwh", "construccion_n", "construccion_inversion_usdmm", "ejecucion_total_mw", "seia_eval_mw", "seia_eval_mwh",
        "seia_eval_n", "aprobado_sin_construir_mw", "aprobado_sin_construir_n"]
df = st[cols].copy()
ws, r0 = sheet("Almacenamiento_mensual", df, fmt={c: NUM for c in cols[1:]},
               note="Datos en azul (leídos de los reportes). Columnas a la derecha = fórmulas. MW = capacidad; MWh = energía almacenada.")
n = len(df); first, last = r0 + 1, r0 + n
for i in range(first, last + 1):
    for j in range(2, len(cols) + 1):
        ws.cell(i, j).font = BLUE
extra = [("declarado_cne_sin_obras_mw", "=MAX(0,L{r}-B{r}-E{r}-H{r})", NUM),
         ("fisico_total_mw", "=B{r}+E{r}+H{r}", NUM),
         ("avance_meta_6000", "=B{r}/Meta!$B$2", PCT),
         ("horas_construccion", "=IFERROR(I{r}/H{r},\"\")", DEC),
         ("horas_pruebas", "=IFERROR(F{r}/E{r},\"\")", DEC),
         ("usd_por_kw_construccion", "=IFERROR(K{r}*1000/H{r},\"\")", NUM),
         ("usd_por_kwh_construccion", "=IFERROR(K{r}*1000/I{r},\"\")", NUM)]
for k, (name, f, nf) in enumerate(extra):
    j = len(cols) + 1 + k
    c = ws.cell(r0, j, name); c.font = H; c.fill = HF; c.alignment = Alignment(wrap_text=True)
    ws.column_dimensions[get_column_letter(j)].width = 14
    for i in range(first, last + 1):
        c = ws.cell(i, j, f.format(r=i)); c.font = F; c.number_format = nf
ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(cols) + len(extra))}{last}"
ws.cell(r0, 2).comment = Comment("Stock total de almacenamiento operativo del país según el texto del reporte. Meses sin dato: mes anterior + nuevos en operación.", "E&T")
wm = wb.create_sheet("Meta")
wm["A1"] = "Parámetro"; wm["B1"] = "Valor"; wm["C1"] = "Fuente"
for c in ("A1", "B1", "C1"):
    wm[c].font = H; wm[c].fill = HF
wm["A2"] = "Meta almacenamiento (MW)"; wm["B2"] = 6000; wm["B2"].font = BLUE; wm["B2"].number_format = NUM
wm["C2"] = "Ministerio de Energía: meta de 6.000 MW de almacenamiento al 2030 (reportes abr-26 en adelante; antes «al 2050»)."
wm["A3"] = "Meta previa (MW)"; wm["B3"] = 2000; wm["B3"].font = BLUE; wm["B3"].number_format = NUM
wm["C3"] = "Meta 2.000 MW al 2030, cumplida el 31-mar-2026 (reporte mar-26)."
for c in ("A2", "A3", "C2", "C3"):
    wm[c].font = F
wm.column_dimensions["A"].width = 28; wm.column_dimensions["B"].width = 10; wm.column_dimensions["C"].width = 100

# ---------------- Fotos actuales ----------------
fa = pd.read_csv(f"{D}/alm_foto_actual.csv")
sheet("Alm_foto_actual", fa, fmt={"mw": NUM, "mwh": NUM, "horas": DEC, "inversion_usdmm": NUM, "lat": "0.000", "lon": "0.000"},
      note=f"Foto a {S.mes.max()[:7]}. Operación = solo sistemas que entraron desde oct-25 (el stock previo no se detalla por proyecto).")
ga = pd.read_csv(f"{D}/gen_foto_actual.csv")
sheet("Gen_foto_actual", ga, fmt={"mw": NUM, "inversion_usdmm": NUM, "lat": "0.000", "lon": "0.000"})
sheet("Proyectos", P, fmt={"mw": NUM, "mwh": NUM, "horas": DEC, "inversion_usdmm": NUM, "km": NUM, "lat": "0.000", "lon": "0.000"})
sheet("Snapshots", S, fmt={"mw": NUM, "mwh": NUM, "inversion_usdmm": NUM, "km": NUM})
sheet("KPIs_reporte", K)
sheet("Inversion_mensual", pd.read_csv(f"{D}/inversion_mensual.csv"), fmt={c: NUM for c in pd.read_csv(f"{D}/inversion_mensual.csv").columns[1:]})
sheet("SEIA_mensual", pd.read_csv(f"{D}/seia_mensual.csv"), fmt={c: NUM for c in pd.read_csv(f"{D}/seia_mensual.csv").columns[1:]})
sheet("Revisiones_COD", pd.read_csv(f"{D}/revisiones_cod.csv"))
pj = pd.read_csv(f"{D}/proyeccion_alm.csv")
sheet("Proyeccion_almacenamiento", pj, fmt={"base": NUM, "conservador": NUM},
      note=f"Base: pruebas → operación en {R['pruebas_mediana_meses_no_censurado']:.0f} meses (mediana observada); construcción según fecha declarada + paso por pruebas. Conservador: +3 meses en pruebas y +4 meses sobre la fecha declarada.")

# ---------------- Control de calidad ----------------
inv = pd.read_csv(f"{D}/inversion_mensual.csv")
cq = pd.DataFrame({
    "mes": st.mes,
    "alm_construccion_mw_tablas": st.construccion_mw, "alm_construccion_mw_texto": K.constr_alm_mw,
    "alm_pruebas_mw_tablas": st.pruebas_mw, "alm_pruebas_mw_texto": K.pruebas_alm_mw,
    "inversion_total_tablas": inv.total_tablas.round(0), "inversion_total_resumen": inv.total_reporte,
})
ws, r0 = sheet("Control_calidad", cq, fmt={c: NUM for c in cq.columns[1:]},
               note="Diferencias de ±2 son redondeo. Diferencias mayores están explicadas en las notas de abajo.")
j = len(cq.columns) + 1
c = ws.cell(r0, j, "dif_inversion"); c.font = H; c.fill = HF
for i in range(r0 + 1, r0 + 1 + len(cq)):
    ws.cell(i, j, f"=IFERROR(G{i}-F{i},\"\")").number_format = NUM
notas = [
    "Inconsistencias detectadas en la fuente (Ministerio de Energía):",
    "• may-26 y jul-26: la inversión total del resumen (USD 11.733 y 11.033 MM) supera en ~USD 0,8 mil millones la suma de las tablas de generación, almacenamiento y transmisión.",
    "• jun-26: el párrafo de la meta repite cifras de may-26 (2.524 MW en pruebas, 4.937 MW en construcción); las tablas muestran 2.760 y 4.705 MW. El avance informado (35%) no corresponde a 2.291 MW operativos (38%).",
    "• oct-26: el texto informa 2.917 MW de almacenamiento en pruebas; la tabla suma 2.887 MW.",
    "• jun, jul y ago-26: la tabla de nuevos sistemas de almacenamiento en operación aparece rotulada «en pruebas». La base la reclasifica como operación.",
    "• La meta de 6.000 MW se describe «al 2050» hasta mar-26 y «al 2030» desde abr-26.",
    "• Feb-26: los km de transmisión en construcción saltan de 155 a 1.501 km por el ingreso a obra de la línea HVDC Kimal–Lo Aguirre (1.342 km).",
]
for k, t in enumerate(notas):
    c = ws.cell(r0 + len(cq) + 3 + k, 1, t); c.font = B if k == 0 else F

for w in wb.worksheets:
    w.sheet_view.showGridLines = False if w.title == "LEEME" else True
wb.save(OUT)
print("ok", OUT)
