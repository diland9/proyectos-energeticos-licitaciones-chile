"""Gráficos con identidad Energy and Transport a partir de las tablas de análisis.

Uso: python graficos.py <carpeta_datos_analisis> <carpeta_db> <logo_png> <carpeta_salida>
"""
import sys, os, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image

D, DB, LOGO, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
for f in fm.findSystemFonts():
    if "Poppins" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Poppins"

NAVY, ORANGE, WHITE, GRID, MUTED = "#10234e", "#ff6700", "#ffffff", "#2a3d6b", "#9aa6c4"
ETAPA_COL = {
    "Operación": "#ff00ff", "Pruebas": "#ff8af7", "Construcción": "#a05ce0",
    "Declarado CNE (sin obras)": "#6c5fc7", "Aprobado SEIA (sin construir)": "#3f7fd9",
    "En evaluación SEIA": "#7f8fb0",
}
TEC_COL = {"Solar": "#ffbd00", "Eólica": "#80b918", "Hidro": "#0070c0", "Minihidro": "#00b0f0",
           "Térmica": "#fa8672", "Geotérmica": "#c6280c", "Otras ERNC": "#bc762d", "Biomasa": "#bc762d",
           "Solar CSP": "#ff6700", "Almacenamiento": "#ff00ff"}
MES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]
logo = Image.open(LOGO).convert("RGBA").crop((105, 55, 380, 195))
SRC = "Fuente: elaboración propia con datos del Ministerio de Energía (Reportes de proyectos en construcción e inversión, oct-25 a oct-26), CEN, CNE y SEA."


def mlabel(s):
    d = pd.Timestamp(s)
    return f"{MES_ES[d.month - 1]}-{str(d.year)[2:]}"


def fmt(v, _=None):
    return f"{v:,.0f}".replace(",", ".")


def canvas(title, subtitle, size=(19.2, 10.8), ax_rect=(0.07, 0.13, 0.66, 0.64)):
    fig = plt.figure(figsize=size, dpi=100, facecolor=NAVY)
    fig.text(0.05, 0.93, title, color=WHITE, fontsize=30, fontweight="bold", va="top")
    if subtitle:
        fig.text(0.05, 0.855, subtitle, color=ORANGE, fontsize=16, fontweight="medium", va="top")
    lax = fig.add_axes([0.83, 0.86, 0.14, 0.11]); lax.imshow(logo); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.05, 0.03, SRC, color=WHITE, alpha=0.55, fontsize=10)
    fig.add_artist(Line2D([0, 1], [0.004, 0.004], color=ORANGE, lw=8, transform=fig.transFigure))
    ax = fig.add_axes(ax_rect, facecolor=NAVY) if ax_rect else None
    return fig, ax


def style(ax, ylabel=None, grid="y"):
    ax.tick_params(colors=WHITE, labelsize=13, length=0, pad=6)
    for s in ax.spines.values():
        s.set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.8); ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, color=WHITE, fontsize=14, labelpad=10)


def legend_items(fig, items, x, y, fs=13, step=0.045, marker="o", title=None):
    if title:
        fig.text(x, y, title.upper(), color=WHITE, alpha=0.55, fontsize=fs * 0.85, fontweight="bold", va="center")
        y -= step
    for lbl, col in items:
        if marker == "line":
            fig.add_artist(Line2D([x, x + 0.022], [y, y], color=col, lw=3, transform=fig.transFigure))
        elif marker == "dash":
            fig.add_artist(Line2D([x, x + 0.022], [y, y], color=col, lw=2.5, ls="--", transform=fig.transFigure))
        else:
            fig.add_artist(Line2D([x + 0.008], [y], ls="", marker="o", ms=fs * 0.95, mfc=col, mec="none",
                                  transform=fig.transFigure))
        fig.text(x + 0.03, y, lbl, color=WHITE, fontsize=fs, va="center")
        y -= step
    return y


def note(fig, x, y, text, fs=13, color=WHITE, alpha=0.85, w=None):
    fig.text(x, y, text, color=color, alpha=alpha, fontsize=fs, va="top", linespacing=1.45)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), facecolor=NAVY, dpi=150)
    plt.close(fig)
    print("ok", name)


st = pd.read_csv(f"{D}/alm_mensual.csv")
R = json.load(open(f"{D}/resumen.json"))
meses = [mlabel(m) for m in st.mes]
x = np.arange(len(st))

# =============== 1. La ola BESS: cartera en ejecución por etapa ===============
fig, ax = canvas("Almacenamiento en ejecución: de 8,1 a 11,2 GW en un año",
                 "Capacidad de sistemas de almacenamiento por etapa (MW), oct-25 a oct-26")
capas = [("Operación", st.operacion_mw), ("Pruebas", st.pruebas_mw), ("Construcción", st.construccion_mw),
         ("Declarado CNE (sin obras)", st.declarado_cne_sin_obras_mw)]
bot = np.zeros(len(st))
for lbl, v in capas:
    ax.bar(x, v, bottom=bot, color=ETAPA_COL[lbl], width=0.72, zorder=2)
    bot += v.values
for i, t in enumerate(bot):
    ax.text(i, t + 150, fmt(t), ha="center", va="bottom", color=WHITE, fontsize=12, fontweight="semibold")
ax.axhline(6000, color=ORANGE, lw=2, ls="--", zorder=3)
ax.text(len(st) - 0.4, 6000, " Meta\n 6.000 MW", color=ORANGE, fontsize=12, fontweight="bold", va="center", ha="left")
ax.set_xticks(x, meses); ax.set_ylim(0, 12800); ax.yaxis.set_major_formatter(FuncFormatter(fmt))
style(ax, "Capacidad [MW]")
legend_items(fig, [(l, ETAPA_COL[l]) for l, _ in capas][::-1], 0.76, 0.74, title="Etapa")
note(fig, 0.76, 0.48,
     f"La operación casi se triplicó:\n{fmt(st.operacion_mw.iloc[0])} a {fmt(st.operacion_mw.iloc[-1])} MW.\n\n"
     f"Lo declarado ante la CNE sin obras\nbajó de {fmt(st.declarado_cne_sin_obras_mw.iloc[0])} a {fmt(st.declarado_cne_sin_obras_mw.iloc[-1])} MW:\n"
     "la cartera se está materializando.")
save(fig, "01_cartera_almacenamiento_por_etapa.png")

# =============== 2. Operativo vs metas + proyección ===============
pj = pd.read_csv(f"{D}/proyeccion_alm.csv")
fig, ax = canvas("¿Cuándo llega Chile a 6.000 MW de almacenamiento operativo?",
                 "Capacidad de almacenamiento en operación (MW): histórico y proyección según la cartera actual")
hx = pd.to_datetime(st.mes); px = pd.to_datetime(pj.mes)
ax.fill_between(hx, st.operacion_mw, color=ETAPA_COL["Operación"], alpha=0.85, lw=0, zorder=2, step=None)
ax.plot(hx, st.operacion_mw, color=WHITE, lw=2, zorder=3)
ax.fill_between(px, pj.conservador, pj.base, color=ETAPA_COL["Pruebas"], alpha=0.35, lw=0, zorder=1)
ax.plot(px, pj.base, color=ETAPA_COL["Pruebas"], lw=2.5, ls="--", zorder=3)
ax.plot(px, pj.conservador, color=ETAPA_COL["Construcción"], lw=2.5, ls=":", zorder=3)
for y, lbl in [(2000, "Meta 2.000 MW · cumplida el 31-mar-26"), (6000, "Meta 6.000 MW al 2030")]:
    ax.axhline(y, color=ORANGE, lw=1.6, ls="--", zorder=2)
    ax.text(pd.Timestamp("2027-06-15"), y - 180, lbl, color=ORANGE, fontsize=13, fontweight="bold", va="top")
ax.axvline(pd.Timestamp(st.mes.iloc[-1]), color=WHITE, lw=1, alpha=0.4)
ax.text(pd.Timestamp(st.mes.iloc[-1]) - pd.Timedelta(days=12), 10300, "Histórico", color=WHITE, ha="right", fontsize=14, fontweight="bold")
ax.text(pd.Timestamp(st.mes.iloc[-1]) + pd.Timedelta(days=12), 10300, "Proyección", color=ORANGE, ha="left", fontsize=14, fontweight="bold")
for esc, col in [("base", ETAPA_COL["Pruebas"]), ("conservador", ETAPA_COL["Construcción"])]:
    m = R[f"meta6000_{esc}"]
    if m:
        y = float(pj[pj.mes == m][esc].iloc[0])
        ax.plot([pd.Timestamp(m)], [y], "o", ms=11, color=col, mec=WHITE, mew=1.5, zorder=5)
        ax.annotate(mlabel(m), (pd.Timestamp(m), y), xytext=(-62 if esc == "base" else 12, 10 if esc == "base" else -24), textcoords="offset points",
                    color=WHITE, fontsize=13, fontweight="bold")
ax.set_ylim(0, 11000); ax.set_xlim(pd.Timestamp("2025-10-01"), pd.Timestamp("2028-06-01"))
ax.yaxis.set_major_formatter(FuncFormatter(fmt))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: mlabel(matplotlib.dates.num2date(v))))
style(ax, "Capacidad operativa [MW]")
legend_items(fig, [("Operación (dato del Ministerio)", ETAPA_COL["Operación"])], 0.76, 0.74, title="Serie")
legend_items(fig, [("Escenario base", ETAPA_COL["Pruebas"])], 0.76, 0.65, marker="dash")
legend_items(fig, [("Escenario conservador", ETAPA_COL["Construcción"])], 0.76, 0.605, marker="dash")
note(fig, 0.76, 0.54,
     f"Base: pruebas a operación en {R['pruebas_mediana_meses_no_censurado']:.0f} meses\n(mediana observada) y construcción\nsegún fecha de conexión declarada.\n\n"
     "Conservador: +3 meses en pruebas\ny +4 meses sobre la fecha declarada.\n\n"
     f"Base: 6.000 MW en {mlabel(R['meta6000_base'])}.\nConservador: {mlabel(R['meta6000_conservador'])}.", fs=12.5)
save(fig, "02_operativo_vs_meta_proyeccion.png")

# =============== 3. Entradas mensuales a pruebas y a operación ===============
A = pd.read_csv(f"{DB}/proyectos.csv"); A = A[A.categoria == "almacenamiento"]
ent_pr = A.dropna(subset=["primer_mes_pruebas"]).groupby("primer_mes_pruebas").mw.sum()
ent_pr = ent_pr[ent_pr.index > st.mes.iloc[0]]
fig, ax = canvas("Octubre 2026: récord de almacenamiento que entra en operación",
                 "MW de almacenamiento que entran cada mes a operación comercial y a pruebas")
w = 0.38
ax.bar(x[1:] - w / 2, st.nuevo_op_mw.iloc[1:], width=w, color=ETAPA_COL["Operación"], zorder=2)
ax.bar(x[1:] + w / 2, [ent_pr.get(m, 0) for m in st.mes.iloc[1:]], width=w, color=ETAPA_COL["Pruebas"], zorder=2)
for i in x[1:]:
    v = st.nuevo_op_mw.iloc[i]
    if v > 0:
        ax.text(i - w / 2, v + 15, fmt(v), ha="center", color=WHITE, fontsize=11.5, fontweight="semibold")
ax.set_xticks(x[1:], meses[1:]); ax.yaxis.set_major_formatter(FuncFormatter(fmt)); ax.set_ylim(0, 1050)
style(ax, "Capacidad [MW]")
legend_items(fig, [("Entra a operación", ETAPA_COL["Operación"]), ("Entra a pruebas", ETAPA_COL["Pruebas"])], 0.76, 0.74, title="Flujo mensual")
note(fig, 0.76, 0.6,
     f"En 12 meses entraron a operación\n{fmt(R['nuevo_op_12m_mw'])} MW / {fmt(R['nuevo_op_12m_mwh'])} MWh.\n\n"
     "Oct-26: 757 MW / 4.743 MWh, con\nBESS Elena Fase I (430 MW / 3.010 MWh,\n7 horas), el mayor sistema del país.\n\n"
     "Ene, abr, may y sept-26: sin entradas\na operación. La salida de pruebas\nes el cuello de botella.", fs=12.5)
save(fig, "03_entradas_mensuales_operacion_pruebas.png")

# =============== 4. Inversión en construcción por categoría ===============
inv = pd.read_csv(f"{D}/inversion_mensual.csv")
fig, ax = canvas("El almacenamiento ya compite con la generación por la inversión",
                 "Inversión de proyectos en construcción por categoría (USD millones)")
cats = [("generacion", "Generación", "#ffbd00"), ("almacenamiento", "Almacenamiento", "#ff00ff"), ("transmision", "Transmisión", "#4fb3ff")]
bot = np.zeros(len(inv))
for c, lbl, col in cats:
    ax.bar(x, inv[c], bottom=bot, color=col, width=0.72, zorder=2); bot += inv[c].values
ax.plot(x, inv.total_reporte, "o", color=WHITE, ms=7, zorder=4)
for i in x:
    ax.text(i, max(bot[i], inv.total_reporte[i]) + 220, fmt(inv.total_reporte[i]), ha="center", color=WHITE, fontsize=11.5, fontweight="semibold")
ax.set_xticks(x, meses); ax.yaxis.set_major_formatter(FuncFormatter(fmt)); ax.set_ylim(0, 14200)
style(ax, "USD millones")
i_k = list(inv.mes).index("2026-02-01")
ax.annotate("HVDC Kimal–Lo Aguirre\nentra en construcción\n(USD 2.000 MM, 1.342 km)", (i_k, inv.total_tablas[i_k]), xytext=(i_k - 1.9, 12600),
            color=WHITE, fontsize=11.5, arrowprops=dict(arrowstyle="-", color=WHITE, lw=1))
legend_items(fig, [(l, c) for _, l, c in cats][::-1], 0.76, 0.74, title="Categoría")
legend_items(fig, [("Total informado en el resumen", WHITE)], 0.76, 0.56)
note(fig, 0.76, 0.5,
     "Desde abr-26 el almacenamiento supera\na la generación en inversión en obra.\n\n"
     f"Oct-26: almacenamiento USD {fmt(inv.almacenamiento.iloc[-1])} MM\nvs generación USD {fmt(inv.generacion.iloc[-1])} MM.\n\n"
     f"La inversión total en obra cae {(1 - inv.total_reporte.iloc[-1] / inv.total_reporte.max()) * 100:.0f}%\ndesde su peak ({mlabel(inv.mes[inv.total_reporte.idxmax()])}: USD {fmt(inv.total_reporte.max())} MM).", fs=12.5)
save(fig, "04_inversion_construccion_categoria.png")

# =============== 5. Embudo / foto actual ===============
f = R["foto"]
etapas = [("Operación", f["operacion_mw"], None), ("Pruebas", f["pruebas_mw"], f["pruebas_mwh"]),
          ("Construcción", f["construccion_mw"], f["construccion_mwh"]), ("Declarado CNE (sin obras)", f["declarado_cne_mw"], None),
          ("Aprobado SEIA (sin construir)", f["aprobado_sin_construir_mw"], None), ("En evaluación SEIA", f["seia_eval_mw"], f["seia_eval_mwh"])]
_tot = sum(v for _, v, _ in etapas)
_fis_txt = "Física (operación + pruebas +\nconstrucción): " + f"{(f['operacion_mw']+f['pruebas_mw']+f['construccion_mw'])/1000:.1f}".replace(".", ",") + " GW.\n\n"
fig, ax = canvas(f"La foto de {mlabel(f['mes'])}: {_tot/1000:.1f} GW de almacenamiento en la cartera".replace(".", ","),
                 "Capacidad (MW) por etapa de desarrollo. Operación = acumulado total del país",
                 ax_rect=(0.2, 0.13, 0.55, 0.66))
yy = np.arange(len(etapas))[::-1]
for (lbl, v, e), y in zip(etapas, yy):
    ax.barh(y, v, color=ETAPA_COL[lbl], height=0.66, zorder=2)
    t = fmt(v) + " MW" + (f"  ·  {fmt(e)} MWh" if e else "")
    ax.text(v + 120, y, t, va="center", color=WHITE, fontsize=14, fontweight="semibold")
ax.set_yticks(yy, [l for l, _, _ in etapas]); ax.set_xlim(0, 8800)
ax.xaxis.set_major_formatter(FuncFormatter(fmt)); style(ax, None, grid="x")
ax.tick_params(axis="y", labelsize=14)
ax.axvline(6000, color=ORANGE, lw=1.6, ls="--"); ax.text(6050, yy[0] + 0.45, "Meta 6.000 MW", color=ORANGE, fontsize=12, fontweight="bold")
note(fig, 0.78, 0.74,
     _fis_txt +
     f"Aprobado y sin construir: {fmt(f['aprobado_sin_construir_mw'])} MW\nen {f['aprobado_sin_construir_n']} proyectos stand-alone\naprobados desde oct-25.\n"
     f"Ninguno ha pasado aún a construcción.\n\n"
     "SEIA: solo proyectos stand-alone.\nLos BESS híbridos van dentro de los\nproyectos de generación.", fs=12.5)
save(fig, "05_foto_actual_embudo.png")

# =============== 6. Costos unitarios y duración ===============
fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=NAVY)
plt.close(fig)
fig, ax = canvas("Baterías más largas y más baratas",
                 "Cartera en construcción: costo unitario por energía (USD/kWh) y por potencia (USD/kW)",
                 ax_rect=(0.07, 0.13, 0.32, 0.62))
ax.plot(x, st.usd_kwh_construccion, color=ETAPA_COL["Operación"], lw=3, marker="o", ms=7, zorder=3)
for i in [0, len(x) - 1]:
    ax.text(i, st.usd_kwh_construccion.iloc[i] + 1.5, f"{st.usd_kwh_construccion.iloc[i]:.0f}", ha="center", color=WHITE, fontsize=13, fontweight="bold")
ax.set_xticks(x[::3], meses[::3]); ax.set_ylim(180, 235); style(ax, "USD por kWh")
ax.set_title("Costo por energía almacenada", color=WHITE, fontsize=16, fontweight="bold", loc="left", pad=12)
ax2 = fig.add_axes((0.45, 0.13, 0.30, 0.62), facecolor=NAVY)
ax2.plot(x, st.usd_kw_construccion, color=ORANGE, lw=3, marker="o", ms=7, zorder=3)
for i in [0, len(x) - 1]:
    ax2.text(i, st.usd_kw_construccion.iloc[i] + 8, f"{st.usd_kw_construccion.iloc[i]:.0f}", ha="center", color=WHITE, fontsize=13, fontweight="bold")
ax2.set_xticks(x[::3], meses[::3]); ax2.set_ylim(780, 1040); style(ax2, "USD por kW")
ax2.set_title("Costo por potencia", color=WHITE, fontsize=16, fontweight="bold", loc="left", pad=12)
_A = pd.read_csv(f"{DB}/proyectos.csv"); _A = _A[_A.categoria == "almacenamiento"]
_dur_txt = ""
for _e, _l in [("pruebas", "Pruebas"), ("construccion", "Construcción"), ("seia_aprobado", "Aprobado SEIA"), ("seia_admitido", "Ingresado SEIA")]:
    _y = _A[_A.estado_actual == _e]
    _dur_txt += f"  {_l}: {_y.mwh.sum() / _y.mw.sum():.1f} h\n".replace(".", ",")
_o = st[st.nuevo_op_mw > 0]
_a, _b = _o[_o.mes < "2026-04-01"], _o[_o.mes >= "2026-04-01"]
_h1 = _a.nuevo_op_mwh.sum() / _a.nuevo_op_mw.sum(); _h2 = _b.nuevo_op_mwh.sum() / _b.nuevo_op_mw.sum()
pc = (st.usd_kwh_construccion.iloc[-1] / st.usd_kwh_construccion.iloc[0] - 1) * 100
pk = (st.usd_kw_construccion.iloc[-1] / st.usd_kw_construccion.iloc[0] - 1) * 100
note(fig, 0.78, 0.74,
     f"USD/kWh: {pc:+.0f}% en 12 meses.\nUSD/kW: {pk:+.0f}% en 12 meses.\n\n"
     "Duración (MWh/MW) según etapa:\n" + _dur_txt +
     "Entradas a operación: " + f"{_h1:.1f} h (oct-25 a mar-26)\na {_h2:.1f} h (abr a oct-26)\n".replace(".", ",") +
     "Elena Fase I: 430 MW / 3.010 MWh (7 h).\n\n"
     "Costos = inversión declarada / MW o\nMWh de la cartera en construcción.\nIncluyen obras asociadas.", fs=12.5)
save(fig, "06_costos_unitarios_duracion.png")

# =============== 7. Cumplimiento de fechas (COD) ===============
rv = pd.read_csv(f"{D}/revisiones_cod.csv")
fig, ax = canvas("Las fechas de conexión se siguen corriendo",
                 "Proyectos en construcción que postergan su fecha estimada de interconexión respecto del mes anterior")
w = 0.38
xa = np.arange(len(rv.mes.unique()))
ra = rv[rv.categoria == "almacenamiento"].reset_index(drop=True); rg = rv[rv.categoria == "generacion"].reset_index(drop=True)
ax.bar(xa - w / 2, ra.n_postergados / ra.n_comparables * 100, width=w, color=ETAPA_COL["Operación"], zorder=2)
ax.bar(xa + w / 2, rg.n_postergados / rg.n_comparables * 100, width=w, color="#ffbd00", zorder=2)
ax.set_xticks(xa, [mlabel(m) for m in ra.mes]); ax.set_ylim(0, 65)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%")); style(ax, "% de proyectos que postergan")
legend_items(fig, [("Almacenamiento", ETAPA_COL["Operación"]), ("Generación", "#ffbd00")], 0.76, 0.74, title="Categoría")
ca, cg = R["cod_almacenamiento"], R["cod_generacion"]
note(fig, 0.76, 0.6,
     "Cartera en construcción a oct-26,\nfecha actual vs primera fecha informada:\n\n"
     f"Almacenamiento: {ca['pct_con_atraso']:.0f}% atrasado,\n{ca['atraso_medio_atrasados']:.0f} meses en promedio ({fmt(ca['mw_con_atraso'])} MW).\n\n"
     f"Generación: {cg['pct_con_atraso']:.0f}% atrasado,\n{cg['atraso_medio_atrasados']:.0f} meses en promedio.\n\n"
     "El almacenamiento cumple mejor sus\nplazos que la generación.", fs=12.5)
save(fig, "07_postergaciones_cod.png")

# =============== 8. Regiones ===============
rg_ = pd.read_csv(f"{D}/alm_region_etapa.csv")
order = ["Operación (desde oct-25)", "Pruebas", "Construcción", "Aprobado SEIA", "Ingresado a SEIA"]
cmap = {"Operación (desde oct-25)": ETAPA_COL["Operación"], "Pruebas": ETAPA_COL["Pruebas"], "Construcción": ETAPA_COL["Construcción"],
        "Aprobado SEIA": ETAPA_COL["Aprobado SEIA (sin construir)"], "Ingresado a SEIA": ETAPA_COL["En evaluación SEIA"]}
rg_ = rg_.sort_values("total")
_norte = rg_[rg_.region.isin(["Antofagasta", "Atacama", "Tarapacá"])].total.sum() / rg_.total.sum() * 100
_c = rg_[rg_.region.isin(["Metropolitana", "Valparaíso", "Coquimbo", "O'Higgins"])]
_cen = _c.total.sum(); _cen_seia = (_c["Aprobado SEIA"].sum() + _c["Ingresado a SEIA"].sum()) / _cen * 100
fig, ax = canvas("El norte concentra el almacenamiento; el centro viene en camino",
                 "Capacidad de almacenamiento por región y etapa (MW), proyectos registrados oct-25 a oct-26",
                 ax_rect=(0.17, 0.13, 0.56, 0.68))
left = np.zeros(len(rg_)); yy = np.arange(len(rg_))
for e in order:
    if e in rg_:
        ax.barh(yy, rg_[e], left=left, color=cmap[e], height=0.7, zorder=2); left += rg_[e].values
for y, t in zip(yy, left):
    ax.text(t + 60, y, fmt(t), va="center", color=WHITE, fontsize=12.5, fontweight="semibold")
ax.set_yticks(yy, rg_.region); ax.xaxis.set_major_formatter(FuncFormatter(fmt)); ax.set_xlim(0, 5900)
style(ax, None, grid="x"); ax.tick_params(axis="y", labelsize=13.5)
legend_items(fig, [(e, cmap[e]) for e in order], 0.76, 0.76, title="Etapa")
note(fig, 0.76, 0.5,
     f"Antofagasta + Atacama + Tarapacá:\n{_norte:.0f}% de la cartera registrada.\n\n"
     "Metropolitana, Valparaíso, Coquimbo\ny O'Higgins suman " + f"{_cen/1000:.1f}".replace(".", ",") + f" GW, {_cen_seia:.0f}% aún\nen SEIA: el almacenamiento baja\nhacia el centro de consumo.\n\n"
     "Operación: solo lo que entró desde\noct-25 (el stock previo no se\ndetalla por proyecto).", fs=12.5)
save(fig, "08_regiones_etapa.png")

# =============== 9. Titulares ===============
tt = pd.read_csv(f"{D}/alm_titulares.csv").head(12).iloc[::-1]
fig, ax = canvas("Quiénes están construyendo el almacenamiento",
                 "Top 12 titulares por MW en operación (desde oct-25), pruebas y construcción a oct-26",
                 ax_rect=(0.25, 0.13, 0.5, 0.68))
yy = np.arange(len(tt))
ax.barh(yy, tt.mw, color=ETAPA_COL["Operación"], height=0.68, zorder=2)
for y, (m, e, n) in zip(yy, zip(tt.mw, tt.mwh, tt.n)):
    ax.text(m + 25, y, f"{fmt(m)} MW · {fmt(e)} MWh · {n} proy.", va="center", color=WHITE, fontsize=12)
ax.set_yticks(yy, tt.titular.str.replace(" (CIP)", "", regex=False)); ax.set_xlim(0, 2300)
ax.xaxis.set_major_formatter(FuncFormatter(fmt)); style(ax, None, grid="x"); ax.tick_params(axis="y", labelsize=13)
top2 = tt.mw.iloc[-2:].sum(); tot = pd.read_csv(f"{D}/alm_titulares.csv").mw.sum()
note(fig, 0.78, 0.74, f"AES Andes y Grenergy suman\n{fmt(top2)} MW: {top2 / tot * 100:.0f}% de lo que\nestá en obra, pruebas o entró\nen operación en el período.\n\n"
     "Grenergy lidera en energía\n(MWh) por sus sistemas de\nlarga duración.", fs=12.5)
save(fig, "09_titulares.png")

# =============== 10. SEIA: la cartera futura se adelgaza ===============
se = pd.read_csv(f"{D}/seia_mensual.csv")
fig, ax = canvas("La cartera futura se adelgaza: menos almacenamiento entra al SEIA",
                 "Almacenamiento stand-alone en evaluación ambiental vs aprobado y aún sin construir (MW)")
ax.plot(x, se.seia_eval_alm_mw, color=ETAPA_COL["En evaluación SEIA"], lw=3.5, marker="o", ms=8, zorder=3)
ax.plot(x, st.aprobado_sin_construir_mw, color=ETAPA_COL["Aprobado SEIA (sin construir)"], lw=3.5, marker="o", ms=8, zorder=3)
for s_, c in [(se.seia_eval_alm_mw, ETAPA_COL["En evaluación SEIA"]), (st.aprobado_sin_construir_mw, ETAPA_COL["Aprobado SEIA (sin construir)"])]:
    for i in [0, len(x) - 1]:
        ax.text(i, s_.iloc[i] + 220, fmt(s_.iloc[i]), ha="center", color=WHITE, fontsize=13, fontweight="bold")
ax.set_xticks(x, meses); ax.set_ylim(0, 7200); ax.yaxis.set_major_formatter(FuncFormatter(fmt)); style(ax, "Capacidad [MW]")
legend_items(fig, [("En evaluación SEIA", ETAPA_COL["En evaluación SEIA"]), ("Aprobado, sin construir\n(acumulado desde oct-25)", ETAPA_COL["Aprobado SEIA (sin construir)"])], 0.76, 0.74, marker="line", fs=12.5, step=0.05, title="Serie")
note(fig, 0.76, 0.56,
     f"En evaluación: {fmt(se.seia_eval_alm_mw.iloc[0])} a {fmt(se.seia_eval_alm_mw.iloc[-1])} MW (-55%).\n"
     f"Proyectos: {se.seia_eval_alm_n.iloc[0]:.0f} a {se.seia_eval_alm_n.iloc[-1]:.0f}.\n\n"
     f"Aprobados desde oct-25: {R['seia_alm_aprobados_n']} proyectos.\nPasaron a construcción: {R['seia_alm_aprobados_a_construccion_n']}.\n\n"
     "Se aprueba más de lo que entra y\nnada aprobado llega a obra: el freno\nno es ambiental sino de financiamiento\ny remuneración del stand-alone.", fs=12.5)
save(fig, "10_seia_almacenamiento.png")

# =============== 11. Generación: qué viene por tecnología ===============
ad = pd.read_csv(f"{D}/gen_adiciones_previstas.csv")
ad["q"] = pd.to_datetime(ad.mes).dt.to_period("Q").astype(str)
ad["tec"] = ad.tecnologia.replace({"Minihidro": "Hidro", "Otras ERNC": "Otras ERNC"})
pv = ad.groupby(["q", "tec"]).mw.sum().unstack().fillna(0)
pv = pv.loc[[q for q in pv.index if q >= "2026Q4"]]
fig, ax = canvas("La generación que viene: menos obra y casi toda solar",
                 "MW de centrales en pruebas y construcción según trimestre estimado de interconexión (oct-26)")
xq = np.arange(len(pv)); bot = np.zeros(len(pv))
tecs = [t for t in ["Solar", "Eólica", "Hidro", "Térmica", "Otras ERNC"] if t in pv]
for t in tecs:
    ax.bar(xq, pv[t], bottom=bot, color=TEC_COL.get(t, "#bc762d"), width=0.7, zorder=2); bot += pv[t].values
for i, t in enumerate(bot):
    ax.text(i, t + 25, fmt(t), ha="center", color=WHITE, fontsize=12.5, fontweight="semibold")
ax.set_xticks(xq, [q.replace("Q", " T") for q in pv.index]); ax.yaxis.set_major_formatter(FuncFormatter(fmt))
style(ax, "Capacidad [MW]")
yl = legend_items(fig, [(t, TEC_COL.get(t, "#bc762d")) for t in tecs], 0.76, 0.74, title="Tecnología")
inv = pd.read_csv(f"{D}/inversion_mensual.csv")
note(fig, 0.76, yl - 0.02,
     f"Generación en obra: {fmt(inv.mw_gen_construccion.iloc[0])} a {fmt(inv.mw_gen_construccion.iloc[-1])} MW\n(-{(1 - inv.mw_gen_construccion.iloc[-1] / inv.mw_gen_construccion.iloc[0]) * 100:.0f}% en 12 meses).\n\n"
     "Incluye 4T-2026 la cartera en pruebas\n(1.581 MW, 59% solar, 40% eólica).\n\n"
     "Desde 2027 la nueva capacidad\ndepende de proyectos aún no\niniciados: se requiere reactivar\nel ingreso a construcción.", fs=12.5)
save(fig, "11_generacion_que_viene.png")
