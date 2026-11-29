"""Excel de la base histórica (ene-2021 → último reporte), con hojas de control de calidad y decisiones.

Uso: python exportar_excel_v2.py <carpeta_db> <carpeta_datos_demoras> <salida.xlsx>
"""
import sys, os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.comments import Comment

D, DM, OUT = sys.argv[1:4]
F = "Arial"
H_FILL = PatternFill("solid", fgColor="10234E"); H_FONT = Font(name=F, bold=True, color="FFFFFF", size=10)
B_FONT = Font(name=F, size=10); T_FONT = Font(name=F, bold=True, size=14, color="10234E")
OR = PatternFill("solid", fgColor="FFE5D1"); thin = Side(style="thin", color="D0D5E0")


def leer(n, base=D):
    p = os.path.join(base, n)
    return pd.read_csv(p, low_memory=False) if os.path.exists(p) else pd.DataFrame()


def hoja(wb, nombre, df, desc, anchos=None, num=None):
    ws = wb.create_sheet(nombre)
    ws["A1"] = nombre.replace("_", " "); ws["A1"].font = T_FONT
    ws["A2"] = desc; ws["A2"].font = Font(name=F, italic=True, size=10, color="555555")
    r0 = 4
    for j, c in enumerate(df.columns, 1):
        x = ws.cell(r0, j, c); x.font = H_FONT; x.fill = H_FILL; x.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), r0 + 1):
        for j, v in enumerate(row, 1):
            if pd.isna(v) if not isinstance(v, (list, dict)) else False:
                continue
            if hasattr(v, "item"):
                v = v.item()
            c = ws.cell(i, j, v); c.font = B_FONT
    ws.freeze_panes = ws.cell(r0 + 1, 2)
    if len(df):
        ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(df.columns))}{r0 + len(df)}"
    for j, c in enumerate(df.columns, 1):
        w = (anchos or {}).get(c)
        if w is None:
            s = df[c].astype(str).head(300).str.len()
            w = min(55, max(10, len(str(c)) * 0.9, (s.quantile(0.9) if len(s) else 10) * 0.95))
        ws.column_dimensions[get_column_letter(j)].width = w
        if num and c in num:
            for i in range(r0 + 1, r0 + 1 + len(df)):
                ws.cell(i, j).number_format = num[c]
    ws.row_dimensions[r0].height = 30
    return ws


P = leer("proyectos.csv"); S = leer("snapshots.csv"); CH = leer("cod_historial.csv"); K = leer("kpis_mensuales.csv")
Q = leer("control_calidad.csv"); DEC = leer("decisiones.csv"); CU = leer("cuadre_kpis.csv"); V = leer("vinculos_continuidad.csv")
FU = leer("fusiones.csv"); T = leer("totales_tabla.csv")
DP = leer("demoras_por_proyecto.csv", DM); RS = leer("resumen_demoras_por_grupo.csv", DM); TI = leer("demoras_por_titular.csv", DM)
RE = leer("demoras_por_region.csv", DM); TA = leer("demoras_por_tamano.csv", DM); PA = leer("demoras_por_anio_prometido.csv", DM)
PR = leer("meses_en_pruebas_por_grupo_anio.csv", DM)
if "D22" not in set(DEC.get("codigo", [])):
    DEC = pd.concat([DEC, pd.DataFrame([dict(
        codigo="D22", regla="En la comparación de capacidad total proyectada a 3 meses vs real, se excluyen las ventanas en que la capacidad informada bajó (ene–mar 2024).",
        justificacion="La caída no proviene de proyectos que no llegaron sino de retiros o ajustes de registro; incluirlas mezclaría dos efectos.",
        impacto="Promedio de realización calculado sobre 38 de 41 ventanas.")])])

wb = Workbook(); ws = wb.active; ws.title = "LEEME"
txt = [
    ("Base histórica de proyectos del sector energía de Chile — ene-2021 a " + str(S.mes.max())[:7], T_FONT),
    ("Fuente: Ministerio de Energía, 'Reporte de proyectos en Construcción e Inversión en el Sector Energía' (70 reportes mensuales).", B_FONT),
    ("Elaboración: Energy and Transport. Base reconstruida automáticamente desde los PDF (scripts/actualizar_v2.py).", B_FONT),
    ("", B_FONT),
    ("HOJAS", Font(name=F, bold=True, size=11)),
    ("Tablero — conteos y MW por estado, calculados con fórmulas sobre la hoja Proyectos (se actualizan solos si se pega una base nueva).", B_FONT),
    ("Proyectos — maestro: una fila por proyecto con hitos, fecha prometida inicial, vigente, atraso y estado.", B_FONT),
    ("Snapshots — dato crudo: una fila por proyecto, mes y tabla del reporte (con página para trazar a la fuente).", B_FONT),
    ("COD_historial — cada cambio de fecha estimada de interconexión observado.", B_FONT),
    ("Demoras_proyecto — atraso de interconexión, meses en pruebas y promesa→operación por proyecto (generación y BESS).", B_FONT),
    ("Resumen_demoras / Por_titular / Por_region / Por_tamano / Por_anio / Pruebas_anio — tablas del análisis de demoras.", B_FONT),
    ("KPIs_mensuales — cifras de la lámina Resumen de cada reporte.  Cuadre — tablas vs resumen, mes a mes, con clasificación.", B_FONT),
    ("Control_calidad — cada hallazgo automático (inconsistencias de la fuente, correcciones aplicadas, alertas para revisar).", B_FONT),
    ("Decisiones — reglas de tratamiento de datos con su justificación (para revisión del usuario).", B_FONT),
    ("Vinculos / Fusiones — uniones de proyectos que cambiaron de nombre, para auditar la identidad de proyectos.", B_FONT),
    ("", B_FONT),
    ("DEFINICIONES CLAVE", Font(name=F, bold=True, size=11)),
    ("Atraso de interconexión = primer mes en 'pruebas' − fecha estimada de interconexión de la 1ª vez que el proyecto figura en construcción.", B_FONT),
    ("Atraso mínimo censurado = para proyectos aún en construcción con fecha vencida: último reporte − fecha prometida.", B_FONT),
    ("Meses en pruebas = mes en que figura como nuevo en operación − mes de entrada a pruebas.", B_FONT),
    ("Cohorte 'en_curso_al_inicio' = ya estaba en construcción en ene-2021: su fecha 'inicial' puede incluir postergaciones previas.", B_FONT),
    ("BESS con detalle por proyecto desde mar-2024 (antes el reporte no los listaba por separado).", B_FONT),
    ("", B_FONT),
    ("ACTUALIZAR", Font(name=F, bold=True, size=11)),
    ("1) Dejar el PDF nuevo en reportes_pdf/  2) python scripts/actualizar_v2.py  3) Revisar Control_calidad (filtrar severidad 'alta' y el mes nuevo).", B_FONT),
]
for i, (t, f) in enumerate(txt, 1):
    ws.cell(i, 1, t).font = f
ws.column_dimensions["A"].width = 150

# ---------- Tablero con fórmulas ----------
tb = wb.create_sheet("Tablero")
tb["A1"] = "Tablero (fórmulas sobre la hoja Proyectos)"; tb["A1"].font = T_FONT
n = len(P) + 4
cidx = {c: get_column_letter(i + 1) for i, c in enumerate(P.columns)}
cat, est, mw = cidx["categoria"], cidx["estado_actual"], cidx["mw"]
rng = lambda c: f"Proyectos!${c}$5:${c}${n}"
hdr = ["Estado actual", "Generación (n)", "Generación (MW)", "Almacenamiento (n)", "Almacenamiento (MW)"]
for j, h in enumerate(hdr, 1):
    c = tb.cell(3, j, h); c.font = H_FONT; c.fill = H_FILL
estados = ["construccion", "pruebas", "operacion", "operacion_inferida", "salio_sin_registro", "dividido_en_etapas"]
for i, e in enumerate(estados, 4):
    tb.cell(i, 1, e).font = B_FONT
    for j, ct in enumerate(["generacion", "almacenamiento"]):
        tb.cell(i, 2 + 2 * j, f'=COUNTIFS({rng(cat)},"{ct}",{rng(est)},$A{i})').font = B_FONT
        c = tb.cell(i, 3 + 2 * j, f'=SUMIFS({rng(mw)},{rng(cat)},"{ct}",{rng(est)},$A{i})'); c.font = B_FONT; c.number_format = "#,##0"
r = 4 + len(estados)
tb.cell(r, 1, "Total").font = Font(name=F, bold=True)
for j in range(2, 6):
    L = get_column_letter(j)
    c = tb.cell(r, j, f"=SUM({L}4:{L}{r - 1})"); c.font = Font(name=F, bold=True); c.number_format = "#,##0"
r += 2
tb.cell(r, 1, "Atraso de interconexión (proyectos terminados)").font = Font(name=F, bold=True, size=11)
a = cidx.get("atraso_real_meses")
for k, (lbl, f) in enumerate([
        ("Proyectos con atraso medido", f"=COUNT(Proyectos!${a}$5:${a}${n})"),
        ("Atraso promedio [meses]", f"=AVERAGE(Proyectos!${a}$5:${a}${n})"),
        ("Atraso mediano [meses]", f"=MEDIAN(Proyectos!${a}$5:${a}${n})"),
        ("% interconectados en la fecha o antes", f'=COUNTIF(Proyectos!${a}$5:${a}${n},"<=0")/COUNT(Proyectos!${a}$5:${a}${n})')], r + 1):
    tb.cell(k, 1, lbl).font = B_FONT
    c = tb.cell(k, 2, f); c.font = B_FONT; c.number_format = "0.0%" if "%" in lbl else "0.0"
tb.cell(r + 6, 1, "Nota: el atraso de esta tabla no incluye los proyectos que siguen esperando; el análisis con supervivencia está en Resumen_demoras.").font = Font(name=F, italic=True, size=9)
tb.column_dimensions["A"].width = 46
for L in "BCDE":
    tb.column_dimensions[L].width = 20

orden_p = ["proyecto_id", "nombre", "categoria", "tecnologia", "titular", "region", "comuna", "mw", "mwh", "horas", "inversion_usdmm",
           "estado_actual", "primer_mes", "ultimo_mes", "meses_reportado", "mes_seia_admitido", "mes_seia_aprobado",
           "mes_inicio_construccion_obs", "cohorte_construccion", "cod_prometido_inicial", "mes_cod_inicial_reportado", "cod_heredado_de",
           "cod_vigente", "n_cambios_cod", "postergacion_cod_meses", "mes_entrada_pruebas", "mes_entrada_operacion", "operacion_inferida",
           "mes_interconexion_real", "atraso_real_meses", "atraso_minimo_censurado_meses", "meses_construccion_obs", "meses_en_pruebas",
           "meses_en_pruebas_censurado", "pmgd", "nombre_menciona_bess", "dividido_en", "lat", "lon", "precision_geo", "historial", "nombres_alternativos"]
P2 = P[[c for c in orden_p if c in P.columns] + [c for c in P.columns if c not in orden_p]]
# re-generar tablero con las columnas en el orden final
wb.remove(tb)
tb = wb.create_sheet("Tablero", 1)
tb["A1"] = "Tablero (fórmulas sobre la hoja Proyectos)"; tb["A1"].font = T_FONT
cidx = {c: get_column_letter(i + 1) for i, c in enumerate(P2.columns)}
cat, est, mw, a = cidx["categoria"], cidx["estado_actual"], cidx["mw"], cidx["atraso_real_meses"]
for j, h in enumerate(hdr, 1):
    c = tb.cell(3, j, h); c.font = H_FONT; c.fill = H_FILL
for i, e in enumerate(estados, 4):
    tb.cell(i, 1, e).font = B_FONT
    for j, ct in enumerate(["generacion", "almacenamiento"]):
        tb.cell(i, 2 + 2 * j, f'=COUNTIFS({rng(cat)},"{ct}",{rng(est)},$A{i})').font = B_FONT
        c = tb.cell(i, 3 + 2 * j, f'=SUMIFS({rng(mw)},{rng(cat)},"{ct}",{rng(est)},$A{i})'); c.font = B_FONT; c.number_format = "#,##0"
r = 4 + len(estados)
tb.cell(r, 1, "Total").font = Font(name=F, bold=True)
for j in range(2, 6):
    L = get_column_letter(j)
    c = tb.cell(r, j, f"=SUM({L}4:{L}{r - 1})"); c.font = Font(name=F, bold=True); c.number_format = "#,##0"
r += 2
tb.cell(r, 1, "Atraso de interconexión (solo proyectos ya interconectados)").font = Font(name=F, bold=True, size=11)
for k, (lbl, f) in enumerate([
        ("Proyectos con atraso medido", f"=COUNT(Proyectos!${a}$5:${a}${n})"),
        ("Atraso promedio [meses]", f"=AVERAGE(Proyectos!${a}$5:${a}${n})"),
        ("Atraso mediano [meses]", f"=MEDIAN(Proyectos!${a}$5:${a}${n})"),
        ("% interconectados en la fecha prometida o antes", f'=COUNTIF(Proyectos!${a}$5:${a}${n},"<=0")/COUNT(Proyectos!${a}$5:${a}${n})')], r + 1):
    tb.cell(k, 1, lbl).font = B_FONT
    c = tb.cell(k, 2, f); c.font = B_FONT; c.number_format = "0.0%" if "%" in lbl else "0.0"
tb.cell(r + 6, 1, "Incluye también transmisión sin fecha (no afecta). El análisis que incluye proyectos que siguen esperando (Kaplan-Meier) está en Resumen_demoras.").font = Font(name=F, italic=True, size=9)
tb.column_dimensions["A"].width = 52
for L in "BCDE":
    tb.column_dimensions[L].width = 20

hoja(wb, "Proyectos", P2, "Una fila por proyecto. Fechas en formato AAAA-MM-01. Ver LEEME para definiciones.",
     num={"mw": "#,##0.0", "mwh": "#,##0.0", "inversion_usdmm": "#,##0.0", "horas": "0.0"})
hoja(wb, "Demoras_proyecto", DP, "Generación y BESS con fecha prometida. atraso_obs = atraso real o mínimo censurado (si interconectado = FALSO).",
     num={"mw": "#,##0.0", "horas": "0.0"})
RS = RS.rename(columns={"Unnamed: 0": "grupo"})
hoja(wb, "Resumen_demoras", RS, "Atraso mediano Kaplan-Meier (incluye censurados); pct_* = % interconectados a ese plazo desde la fecha prometida.",
     num={c: "0%" for c in RS.columns if c.startswith("pct_")} | {"mw": "#,##0"})
hoja(wb, "Por_titular", TI.rename(columns={TI.columns[0]: "titular"}), "Titulares con 5+ proyectos.", num={c: "0%" for c in TI.columns if c.startswith("pct_")})
hoja(wb, "Por_region", RE, "Centrales de generación, regiones con 8+ proyectos.", num={c: "0%" for c in RE.columns if c.startswith("pct_")})
hoja(wb, "Por_tamano", TA, "Centrales de generación por tamaño.", num={c: "0%" for c in TA.columns if c.startswith("pct_")})
hoja(wb, "Por_anio", PA, "Por año de la fecha prometida inicial.", num={c: "0%" for c in PA.columns if c.startswith("pct_")})
hoja(wb, "Pruebas_anio", PR, "Meses en pruebas por grupo y año de entrada a pruebas (solo proyectos que ya salieron de pruebas).")
hoja(wb, "COD_historial", CH, "Cada cambio de fecha estimada de interconexión observado en las tablas de construcción.")
hoja(wb, "KPIs_mensuales", K, "Cifras de la lámina Resumen de cada reporte (texto del PDF).")
hoja(wb, "Cuadre", CU, "Tablas por proyecto vs lámina Resumen del mismo reporte. Clasificación automática de cada diferencia.")
ws = hoja(wb, "Control_calidad", Q.sort_values(["severidad", "mes"]), "Hallazgos automáticos. Filtrar por severidad y tipo. 'accion' indica qué hizo la base.")
hoja(wb, "Decisiones", DEC, "Reglas de tratamiento con justificación. Cada una se puede cambiar en scripts/build_db_v2.py.", anchos={"regla": 80, "justificacion": 80, "impacto": 40})
hoja(wb, "Vinculos", V, "Proyectos unidos por continuidad (cambio de nombre no declarado). Revisar y corregir si corresponde.")
hoja(wb, "Fusiones", FU, "Fusiones por similitud de nombre dentro de una misma categoría y región.")
hoja(wb, "Totales_tabla", T, "Suma de MW / MWh / USD por mes, categoría y etapa (base para series agregadas).", num={"mw": "#,##0", "inversion_usdmm": "#,##0"})
hoja(wb, "Snapshots", S, "Dato crudo normalizado: una fila por proyecto, mes y tabla del reporte; 'pagina' permite ir a la fuente.")
wb.save(OUT)
print("ok", OUT, [s.title for s in wb.worksheets])
