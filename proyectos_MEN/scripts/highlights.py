"""Tarjetas 4:5 (1080x1350) para redes: cifra, frase, gráfico mínimo y fuente.
Uso: python highlights.py <carpeta_salida>   (lee las salidas de los demás scripts en ../salidas)"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estilo import NAVY, ORANGE, WHITE, MUTED, GRID, logo, fmt, ml
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle
from matplotlib.lines import Line2D

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
O = os.path.join(ROOT, "salidas")
SOL, EOL, BESS, DIM = "#ffbd00", "#80b918", "#ff00ff", "#3a4a75"
N_TOT = 18
SRC_MIN = "Fuente: Ministerio de Energía, Reportes de proyectos en construcción e inversión (ene-21 a oct-26)"


def card(i, big, title, src, note=None, big_col=ORANGE):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=NAVY)
    fig.text(0.07, 0.955, f"{i:02d}", color=ORANGE, fontsize=20, fontweight="bold", va="top")
    fig.text(0.13, 0.955, f"/ {N_TOT}", color=MUTED, fontsize=20, va="top")
    lax = fig.add_axes([0.70, 0.915, 0.24, 0.06]); lax.imshow(logo()); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.07, 0.86, big, color=big_col, fontsize=100, fontweight="bold", va="top")
    fig.text(0.07, 0.715, title, color=WHITE, fontsize=34, fontweight="bold", va="top", linespacing=1.18)
    fig.add_artist(Line2D([0.07, 0.93], [0.1, 0.1], color=GRID, lw=1, transform=fig.transFigure))
    import textwrap
    fig.text(0.07, 0.08, "\n".join(textwrap.wrap(src, 118)), color=WHITE, alpha=0.6, fontsize=12, va="top")
    if note:
        fig.text(0.07, 0.08 - 0.017 * (len(textwrap.wrap(src, 118))) - 0.006, "\n".join(textwrap.wrap(note, 125)),
                 color=WHITE, alpha=0.45, fontsize=11.5, va="top", linespacing=1.3)
    fig.add_artist(Line2D([0, 1], [0.003, 0.003], color=ORANGE, lw=10, transform=fig.transFigure))
    return fig


def area(fig, rect=(0.07, 0.13, 0.86, 0.36)):
    ax = fig.add_axes(rect, facecolor=NAVY)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors=WHITE, labelsize=15, length=0)
    return ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), facecolor=NAVY, dpi=100); plt.close(fig); print("ok", name)


R = pd.read_csv(f"{O}/demoras/datos/resumen_demoras_por_grupo.csv", index_col=0)
TY = pd.read_csv(f"{O}/demoras/datos/demoras_por_anio_prometido.csv")
PRt = pd.read_csv(f"{O}/demoras/datos/meses_en_pruebas_por_grupo_anio.csv")
TM = pd.read_csv(f"{O}/demoras/datos/demoras_por_tamano.csv")
TI = pd.read_csv(f"{O}/demoras/datos/demoras_por_titular.csv")
HR = pd.read_csv(f"{O}/historia/datos/historia_real_almacenamiento.csv")
M6 = pd.read_csv(f"{O}/historia/datos/meta_6000_fecha_movil.csv")
CP = pd.read_csv(f"{O}/historia/datos/capacidad_total_proyeccion_vs_real.csv")
CAP = pd.read_csv(f"{O}/solar_eolica/datos/capacidad_solar_eolica_trimestral.csv")
EMB = pd.read_csv(f"{O}/solar_eolica/datos/embudo_solar_certeza.csv")
FS = pd.read_csv(f"{O}/solar_eolica/datos/proyeccion_solar_montecarlo.csv")
PS = pd.read_csv(f"{O}/pelp_vs_realidad/datos/pelp_vs_realista_solar.csv", index_col=0)
TT = pd.read_csv(os.path.join(ROOT, "db", "totales_tabla.csv"))
tg = R.loc["Total generación"]

# 1 ---------------------------------------------------------------- 1 de cada 6
fig = card(1, "1 de 6", "centrales de generación se conecta\nen la fecha que prometió", SRC_MIN,
           f"Nota: {int(tg.proyectos)} centrales con fecha prometida, 2021-2026. A tiempo: {tg.pct_a_tiempo*100:.0f}%. Mediana de atraso: {tg.atraso_mediano_km:.0f} meses.")
ax = area(fig, (0.07, 0.17, 0.86, 0.3)); ax.set_xlim(0, 6); ax.set_ylim(0, 2); ax.axis("off"); ax.set_aspect("equal")
for k in range(6):
    ax.add_patch(Circle((k + 0.5, 1), 0.36, color=ORANGE if k == 0 else DIM))
ax.text(0.5, 0.3, "a tiempo", color=ORANGE, ha="center", fontsize=17, fontweight="bold")
ax.text(3.5, 0.3, "tarde", color=MUTED, ha="center", fontsize=17)
save(fig, "01_1de6_a_tiempo.png")

# 2 ---------------------------------------------------------------- 4 de cada 10 MW
cp = CP[~CP.afectada_por_retiros]; real = cp.incremento_real.sum() / cp.incremento_proyectado.sum()
fig = card(2, "4 de 10", "MW que el Ministerio anuncia\npara los próximos 3 meses\nllegan de verdad", SRC_MIN,
           f"Nota: {len(cp)} anuncios trimestrales, dic-22 a jul-26. Se concretó en promedio el {real*100:.0f}% de la capacidad anunciada.")
ax = area(fig, (0.07, 0.15, 0.86, 0.26)); ax.set_xlim(0, 10); ax.set_ylim(0, 1.6); ax.axis("off")
for k in range(10):
    ax.add_patch(FancyBboxPatch((k + 0.1, 0.4), 0.8, 0.8, boxstyle="round,pad=0,rounding_size=0.12",
                                color=ORANGE if k < 4 else "none", ec=ORANGE if k < 4 else MUTED, lw=2))
ax.text(2, 0.05, "llegan", color=ORANGE, ha="center", fontsize=17, fontweight="bold")
ax.text(7, 0.05, "anunciados que no llegan", color=MUTED, ha="center", fontsize=17)
save(fig, "02_4de10_MW_anunciados.png")

# 3 ---------------------------------------------------------------- baterías x15
h = HR.copy(); h["t"] = pd.PeriodIndex(h.mes, freq="M").to_timestamp()
fig = card(3, "×15", "Baterías en Chile: de 261 a 3.880 MW\nen menos de tres años", SRC_MIN,
           "Nota: capacidad de almacenamiento en operación, ene-24 a oct-26 (gráfico del reporte, digitalizado).", big_col=BESS)
ax = area(fig)
ax.fill_between(h.t, 0, h.operacion_mw, color=BESS, alpha=0.25, lw=0); ax.plot(h.t, h.operacion_mw, color=BESS, lw=4)
for m, ha in [(0, "left"), (len(h) - 1, "right")]:
    ax.plot(h.t.iloc[m], h.operacion_mw.iloc[m], "o", color=BESS, ms=11)
    ax.text(h.t.iloc[m], h.operacion_mw.iloc[m] + 300, f"{fmt(h.operacion_mw.iloc[m])} MW\n{ml(h.mes.iloc[m])}", color=WHITE, fontsize=17,
            fontweight="bold", ha=ha)
ax.set_yticks([]); ax.set_xticks([h.t.iloc[0], h.t.iloc[12], h.t.iloc[24]]); ax.set_xticklabels(["2024", "2025", "2026"])
ax.set_ylim(0, 5200)
save(fig, "03_baterias_x15.png")

# 4 ---------------------------------------------------------------- 2.887 MW esperando
fig = card(4, "2.887 MW", "de baterías ya conectadas\nesperan permiso para operar", SRC_MIN,
           "Nota: BESS 'en pruebas' a oct-26, frente a 3.880 MW en operación comercial.", big_col=BESS)
ax = area(fig, (0.07, 0.17, 0.86, 0.26)); ax.axis("off"); ax.set_xlim(0, 4200); ax.set_ylim(-0.6, 1.8)
ax.barh(1.1, 3880, color=BESS, height=0.55); ax.barh(0, 2887, color=BESS, alpha=0.35, height=0.55)
ax.text(3880, 1.1, "  3.880", va="center", color=WHITE, fontsize=20, fontweight="bold")
ax.text(2887, 0, "  2.887", va="center", color=WHITE, fontsize=20, fontweight="bold")
ax.text(0, 1.55, "En operación", color=WHITE, fontsize=17); ax.text(0, 0.45, "En pruebas", color=WHITE, fontsize=17)
save(fig, "04_baterias_en_pruebas.png")

# 5 ---------------------------------------------------------------- 5 meses en pruebas
fig = card(5, "5 meses", "Las baterías se conectan casi a tiempo…\ny después esperan cinco meses\nen pruebas", SRC_MIN,
           "Nota: medianas de 82 proyectos BESS con fecha prometida (mar-24 a oct-26).", big_col=BESS)
ax = area(fig, (0.07, 0.17, 0.86, 0.26)); ax.axis("off"); ax.set_xlim(-0.5, 7.5); ax.set_ylim(-1.2, 1.4)
ax.plot([0, 7], [0, 0], color=MUTED, lw=2)
ax.add_patch(Rectangle((2, -0.18), 5, 0.36, color=BESS, alpha=0.45))
for x, lab, sub in [(0, "Fecha\nprometida", "mes 0"), (2, "Se conecta", "+2 meses"), (7, "Opera", "+6–7 meses")]:
    ax.plot(x, 0, "o", color=WHITE if x == 0 else BESS, ms=18)
    ax.text(x, 0.45, lab, ha="center", va="bottom", color=WHITE, fontsize=17, fontweight="bold")
    ax.text(x, -0.5, sub, ha="center", va="top", color=MUTED, fontsize=15)
ax.text(4.5, 0.0, "pruebas", ha="center", va="center", color=WHITE, fontsize=15, fontweight="bold")
save(fig, "05_baterias_5_meses_pruebas.png")

# 6 ---------------------------------------------------------------- meta móvil
cambios = int((M6.fecha_texto_aprox != M6.fecha_texto_aprox.shift()).sum() - 1)
fig = card(6, f"{cambios} veces", "cambió la fecha prometida\npara la meta de 6.000 MW\nde baterías en un año", SRC_MIN,
           "Nota: fecha indicada en el texto de cada reporte mensual, oct-25 a oct-26 ('mediados de 2027', 'fines de 2026', 'principios de 2027').")
ax = area(fig, (0.24, 0.15, 0.69, 0.33))
yt = pd.PeriodIndex(M6.fecha_texto_aprox, freq="M").to_timestamp(); xr = pd.PeriodIndex(M6.reporte, freq="M").to_timestamp()
ax.plot(xr, yt, color=ORANGE, lw=3, marker="o", ms=10, drawstyle="steps-post")
ax.set_xticks([xr[0], xr[6], xr[-1]]); ax.set_xticklabels([ml(M6.reporte.iloc[0]), ml(M6.reporte.iloc[6]), ml(M6.reporte.iloc[-1])])
yl = [pd.Period(p, "M").to_timestamp() for p in ["2026-12", "2027-02", "2027-06"]]
ax.set_yticks(yl); ax.set_yticklabels(["fines 2026", "inicios 2027", "mediados 2027"]); ax.grid(axis="y", color=GRID)
ax.set_xlabel("reporte del Ministerio", color=MUTED, fontsize=14)
save(fig, "06_meta_6000_movil.png")

# 7 ---------------------------------------------------------------- inversión baterías vs generación
iv = TT[TT.etapa == "construccion"].pivot_table(index="mes", columns="categoria", values="inversion_usdmm", aggfunc="sum")
iv = iv.loc["2024-03-01":, ["almacenamiento", "generacion"]] / 1000; iv["t"] = pd.to_datetime(iv.index)
fig = card(7, "Abr-2026", "Desde ese mes se invierte más\nen baterías que en centrales\nde generación", SRC_MIN,
           f"Nota: inversión de proyectos en construcción, mar-24 a oct-26. A oct-26: baterías USD {fmt(iv.almacenamiento.iloc[-1], 2)} mil millones; generación USD {fmt(iv.generacion.iloc[-1], 2)} mil millones.", big_col=BESS)
ax = area(fig)
ax.plot(iv.t, iv.generacion, color=SOL, lw=4); ax.plot(iv.t, iv.almacenamiento, color=BESS, lw=4)
ax.text(iv.t.iloc[2], iv.generacion.iloc[2] + 0.35, "Generación", color=SOL, fontsize=17, fontweight="bold")
ax.text(iv.t.iloc[4], iv.almacenamiento.iloc[4] + 0.35, "Baterías", color=BESS, fontsize=17, fontweight="bold")
ax.axvline(pd.Timestamp("2026-04-01"), color=MUTED, lw=1.2, ls=":")
ax.set_yticks([]); ax.grid(False)
ax.set_xticks([pd.Timestamp("2024-07-01"), pd.Timestamp("2025-07-01"), pd.Timestamp("2026-07-01")]); ax.set_xticklabels(["2024", "2025", "2026"])

save(fig, "07_inversion_baterias_supera_generacion.png")

# 8 ---------------------------------------------------------------- 1 de cada 4 aprobados
ap = EMB[EMB.etapa.str.startswith("Aprobado")].iloc[0]
fig = card(8, "1 de 4", f"Hay {fmt(ap.mw)} MW solares\naprobados ambientalmente; solo\nuno de cada cuatro se construye", SRC_MIN + "; CNE",
           f"Nota: conversión medida en aprobaciones 2021-2022 ({ap.prob*100:.0f}% de los MW llegó a construcción). CNE: 52.094 MW solares con RCA vs 12.680 MW operando.", big_col=SOL)
ax = area(fig, (0.07, 0.15, 0.86, 0.25)); ax.axis("off"); ax.set_xlim(0, 4); ax.set_ylim(0, 1.3)
for k in range(4):
    ax.add_patch(FancyBboxPatch((k + 0.12, 0.25), 0.76, 0.76, boxstyle="round,pad=0,rounding_size=0.1",
                                color=SOL if k == 0 else "none", ec=SOL if k == 0 else MUTED, lw=2.5))
ax.text(0.5, 0.05, "se construye", color=SOL, ha="center", fontsize=16, fontweight="bold", va="top")
save(fig, "08_solar_aprobados_1de4.png")

# 9 ---------------------------------------------------------------- solar x5
c = CAP.copy(); c["t"] = pd.PeriodIndex(c.mes, freq="M").to_timestamp()
fig = card(9, "×5", "Desde 2019 la capacidad solar\ncasi se quintuplicó; la eólica\nse cuadruplicó", "Fuente: Ministerio de Energía (gráfico de capacidad instalada, digitalizado); validado con CNE",
           f"Nota: solar de {fmt(c.solar_mw.iloc[0])} a {fmt(c.solar_mw.iloc[-1])} MW; eólica de {fmt(c.eolica_mw.iloc[0])} a {fmt(c.eolica_mw.iloc[-1])} MW (dic-19 a sep-26).", big_col=SOL)
ax = area(fig)
ax.plot(c.t, c.solar_mw, color=SOL, lw=4.5); ax.plot(c.t, c.eolica_mw, color=EOL, lw=4.5)
ax.text(c.t.iloc[-1], c.solar_mw.iloc[-1] + 600, f"Solar {fmt(c.solar_mw.iloc[-1])} MW", color=SOL, fontsize=17, ha="right", fontweight="bold")
ax.text(c.t.iloc[-1], c.eolica_mw.iloc[-1] - 2300, f"Eólica {fmt(c.eolica_mw.iloc[-1])} MW", color=EOL, fontsize=17, ha="right", fontweight="bold")
ax.set_yticks([]); ax.set_ylim(0, 14500)
ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in (2020, 2022, 2024, 2026)]); ax.set_xticklabels(["2020", "2022", "2024", "2026"])
save(fig, "09_solar_x5_eolica_x4.png")

# 10 --------------------------------------------------------------- factor de planta
fp = PS.factor_planta_efectivo.dropna().loc[2015:2025]
fig = card(10, "21%", "Cada vez aprovechamos menos el sol:\nel rendimiento efectivo de las plantas\nsolares cayó de 35% a 21% en diez años", "Fuente: generación Energía Abierta/CEN; capacidad Ministerio de Energía",
           "Nota: factor de planta efectivo = generación anual / (MW promedio × 8.760 h). La caída refleja vertimientos y congestión de la red.", big_col=SOL)
ax = area(fig)
ax.plot(fp.index, fp * 100, color=SOL, lw=4.5, marker="o", ms=8)
for y in (2015, 2025):
    ax.text(y, fp.loc[y] * 100 + 1.4, f"{fp.loc[y]*100:.0f}%", color=WHITE, ha="center", fontsize=18, fontweight="bold")
ax.set_yticks([]); ax.set_ylim(15, 40); ax.set_xticks([2015, 2018, 2021, 2024]); ax.grid(False)
save(fig, "10_sol_desperdiciado_factor_planta.png")

# 11 --------------------------------------------------------------- PELP +41% vs +11%
h25 = PS.historico_gwh.loc[2025]; p26 = PS.pelp_gwh_E2.loc[2026]; r26 = PS.realista_gwh_p50.loc[2026]
fig = card(11, f"+{(p26/h25-1)*100:.0f}% vs +{(r26/h25-1)*100:.0f}%", "Lo que la planificación supone\nque crece la generación solar en 2026\nvs lo que permite la capacidad real",
           "Fuente: PELP 2028-2032 (escenario E2, simulación); CEN; Ministerio de Energía; CNE",
           "Nota: estimación 2026 = capacidad que efectivamente entró × factor de planta 2025. CNE informó solar +13,8% interanual en ago-26.", big_col=SOL)
ax = area(fig, (0.07, 0.15, 0.86, 0.3)); ax.axis("off"); ax.set_xlim(-0.6, 2.6); ax.set_ylim(0, p26 / 1000 * 1.25)
for x, v, col, lab in [(0, h25 / 1000, MUTED, "2025 real"), (1, r26 / 1000, SOL, "2026 con capacidad real"), (2, p26 / 1000, WHITE, "2026 en la PELP")]:
    ax.bar(x, v, 0.62, color=col, alpha=0.9)
    ax.text(x, v + 0.6, f"{fmt(v, 1)} TWh", ha="center", color=WHITE, fontsize=18, fontweight="bold")
    ax.text(x, -1.2, lab, ha="center", va="top", color=WHITE, fontsize=14)
save(fig, "11_pelp_41_vs_real_11.png")

# 12 --------------------------------------------------------------- 2029
fig = card(12, "2029", "Recién ese año la cartera solar real\nalcanza lo que la planificación\nespera para 2026-2028",
           "Fuente: PELP 2028-2032 (E2, simulación); proyección propia con la cartera a oct-26", "Nota: generación solar [TWh]. Cartera real = proyectos en pruebas, construcción y SEIA con demoras históricas (mediana).", big_col=SOL)
ax = area(fig)
hh = PS.historico_gwh.loc[2018:2025] / 1000
ax.plot(hh.index, hh, color=SOL, lw=4.5)
ax.plot([2025] + list(range(2026, 2030)), [hh.loc[2025]] + list(PS.realista_gwh_p50.loc[2026:2029] / 1000), color=SOL, lw=4, ls=":")
ax.plot([2025] + list(range(2026, 2031)), [hh.loc[2025]] + list(PS.pelp_gwh_E2.loc[2026:2030] / 1000), color=WHITE, lw=3, ls="--")
ax.text(2026.1, PS.pelp_gwh_E2.loc[2026] / 1000 + 1.5, "PELP", color=WHITE, fontsize=17, fontweight="bold")
ax.text(2027.2, PS.realista_gwh_p50.loc[2027] / 1000 - 3.5, "Cartera real", color=SOL, fontsize=17, fontweight="bold")
ax.plot(2029, PS.realista_gwh_p50.loc[2029] / 1000, "o", color=ORANGE, ms=16)
ax.set_yticks([]); ax.set_xticks([2018, 2022, 2026, 2030]); ax.set_ylim(0, 38)
save(fig, "12_solar_alcanza_pelp_2029.png")

# 13 --------------------------------------------------------------- +2.300 MW asegurados
seg = EMB.mw_esperados.iloc[:2].sum(); prob = EMB.mw_esperados.iloc[2]
fig = card(13, f"+{fmt(round(seg, -2))} MW", "solares están prácticamente\nasegurados para fines de 2027", SRC_MIN,
           f"Nota: proyectos en pruebas (98% llega) y en construcción (90%). Proyección: {fmt(round(FS[FS.mes=='2027-12'].p50.iloc[0],-2))} MW solares a dic-27; "
           f"{fmt(round(FS[FS.mes=='2028-12'].p50.iloc[0],-2))} MW a dic-28.", big_col=SOL)
ax = area(fig, (0.07, 0.17, 0.86, 0.24)); ax.axis("off"); ax.set_xlim(0, seg + prob + 900); ax.set_ylim(-1.2, 1.0)
ax.barh(0.3, seg, color=SOL, height=0.6); ax.barh(0.3, prob, left=seg, color=SOL, alpha=0.3, height=0.6)
ax.text(seg / 2, -0.15, "asegurado", ha="center", va="top", color=SOL, fontsize=17, fontweight="bold")
ax.text(seg + prob / 2, -0.15, f"probable (aprobados SEIA)\n+{fmt(round(prob, -2))} MW hacia 2030", ha="center", va="top", color=MUTED, fontsize=15)
save(fig, "13_solar_asegurado_2027.png")

# 14 --------------------------------------------------------------- 2023 peor año
g = TY[(TY.grupo == "Generación") & (TY.anio_cod_prometido.between(2021, 2025))]
fig = card(14, "8%", "En 2023 solo el 8% de las centrales\nllegó en la fecha prometida:\nel peor año del período", SRC_MIN,
           "Nota: % de centrales de generación interconectadas en o antes de la fecha prometida, según el año de esa fecha.")
ax = area(fig)
cols = [ORANGE if y == 2023 else DIM for y in g.anio_cod_prometido]
ax.bar(g.anio_cod_prometido, g.pct_a_tiempo * 100, color=cols, width=0.62)
for y, v in zip(g.anio_cod_prometido, g.pct_a_tiempo * 100):
    ax.text(y, v + 0.8, f"{v:.0f}%", ha="center", color=WHITE, fontsize=19, fontweight="bold")
ax.set_yticks([]); ax.set_xticks(g.anio_cod_prometido); ax.set_ylim(0, 32)
save(fig, "14_2023_peor_anio.png")

# 15 --------------------------------------------------------------- eólica pruebas x2
e = PRt[(PRt.grupo == "Eólica") & (PRt["size"] >= 3)]
fig = card(15, "×2", "Los parques eólicos pasan el doble\nde tiempo en pruebas que antes\nde poder operar", SRC_MIN,
           "Nota: meses (mediana) entre la entrada a pruebas y la operación comercial, por año de entrada a pruebas.", big_col=EOL)
ax = area(fig)
ax.bar(e.anio_pruebas, e["median"], color=[EOL if v >= 8 else DIM for v in e["median"]], width=0.62)
for y, v in zip(e.anio_pruebas, e["median"]):
    ax.text(y, v + 0.25, f"{fmt(v, 1 if v % 1 else 0)} m", ha="center", color=WHITE, fontsize=19, fontweight="bold")
ax.set_yticks([]); ax.set_xticks(e.anio_pruebas); ax.set_ylim(0, 12)
save(fig, "15_eolica_doble_pruebas.png")

# 16 --------------------------------------------------------------- térmica 13 meses
orden = ["Térmica", "Hidro / minihidro", "Solar >9 MW", "Solar PMGD (≤9 MW)", "Eólica", "BESS"]
cl = {"Térmica": "#fa8672", "Hidro / minihidro": "#0070c0", "Solar >9 MW": SOL, "Solar PMGD (≤9 MW)": "#ffe08a", "Eólica": EOL, "BESS": BESS}
fig = card(16, "13 meses", "Las centrales térmicas son las más\natrasadas; las baterías, las que mejor\ncumplen", SRC_MIN,
           "Nota: atraso mediano de conexión respecto de la fecha prometida (Kaplan-Meier, incluye proyectos que siguen esperando).", big_col="#fa8672")
ax = area(fig, (0.33, 0.13, 0.6, 0.36))
v = [R.loc[o, "atraso_mediano_km"] for o in orden]
ax.barh(range(len(orden)), v, color=[cl[o] for o in orden], height=0.62)
for k, x in enumerate(v):
    ax.text(x + 0.25, k, f"{x:.0f} m", va="center", color=WHITE, fontsize=18, fontweight="bold")
ax.set_yticks(range(len(orden))); ax.set_yticklabels(["Térmica", "Hidro", "Solar grande", "Solar PMGD", "Eólica", "Baterías"], fontsize=17)
ax.invert_yaxis(); ax.set_xticks([]); ax.set_xlim(0, 16)
save(fig, "16_termica_mas_atrasada.png")

# 17 --------------------------------------------------------------- tamaño
fig = card(17, "1 vs 9", "meses de atraso: los megaproyectos\ncumplen; los medianos (9–50 MW)\nson los más lentos", SRC_MIN,
           "Nota: atraso mediano de conexión, centrales de generación. Tramo 9–50 MW: 21 proyectos.")
ax = area(fig)
t = TM.dropna(subset=["atraso_mediano_km"])
ax.bar(range(len(t)), t.atraso_mediano_km, color=[ORANGE if s == "9–50 MW" else "#80b918" if s == ">200 MW" else DIM for s in t.tamano], width=0.62)
for k, (s, v) in enumerate(zip(t.tamano, t.atraso_mediano_km)):
    ax.text(k, v + 0.25, f"{v:.0f} m", ha="center", color=WHITE, fontsize=19, fontweight="bold")
ax.set_xticks(range(len(t))); ax.set_xticklabels(t.tamano, fontsize=15); ax.set_yticks([]); ax.set_ylim(0, 11)
save(fig, "17_tamano_megaproyectos.png")

# 18 --------------------------------------------------------------- titulares
sel = TI.set_index("titular_grupo").loc[["Engie", "ContourGlobal", "AES Andes", "Colbún", "Grenergy", "Enel", "Statkraft"]]
fig = card(18, "0 vs 6", "meses de atraso mediano:\nEngie cumple sus fechas,\nEnel llega medio año tarde", SRC_MIN,
           "Nota: titulares con 5 o más proyectos de generación o BESS con fecha prometida, 2021-2026 (Kaplan-Meier).")
ax = area(fig, (0.3, 0.13, 0.63, 0.36))
vv = sel.atraso_mediano_km.values
ax.barh(range(len(sel)), np.maximum(vv, 0.15), color=["#80b918" if x <= 1 else ORANGE if x >= 5 else DIM for x in vv], height=0.62)
for k, x in enumerate(vv):
    ax.text(max(x, 0.15) + 0.25, k, f"{x:.0f} m", va="center", color=WHITE, fontsize=18, fontweight="bold")
ax.set_yticks(range(len(sel))); ax.set_yticklabels(sel.index, fontsize=17); ax.invert_yaxis(); ax.set_xticks([]); ax.set_xlim(0, 16)
save(fig, "18_titulares_engie_enel.png")
