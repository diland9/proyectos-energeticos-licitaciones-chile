"""Gráficos 16:9 y tarjetas 4:5 de licitaciones de suministro. Uso: python licitaciones_graficos.py <carpeta licitaciones>"""
import sys, os, textwrap
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estilo import NAVY, ORANGE, WHITE, MUTED, GRID, canvas, style, leg, note, save, fmt, logo
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

B = sys.argv[1]; D = f"{B}/datos"; G = f"{B}/graficos"; T = f"{B}/tarjetas"
blq = pd.read_csv(f"{D}/bloques_contratos.csv"); pv = pd.read_csv(f"{D}/precios_vigentes_por_suministrador_itd_jul26.csv")
PA = pd.read_csv(f"{D}/precios_adjudicados_por_proceso.csv"); S = pd.read_csv(f"{D}/energia_contratada_por_proceso_anual.csv", index_col=0)
TA = pd.read_csv(f"{D}/terminos_anticipados.csv")
SRC = "Fuente: elaboración propia con datos CNE — Informe Final Licitaciones 2026, ITD Precio de Nudo Promedio jul-2026 (Tabla 3), Resumen de contratos ITF 2026, Informe Mesas de Trabajo (ene-2026)."
RED, AMB, GRN, DIM = "#ff3b3b", "#ffbd00", "#80b918", "#3a4a75"
def pcol(p):  # color por precio vigente
    return RED if p >= 130 else ORANGE if p >= 100 else AMB if p >= 70 else GRN
PCOL_ITEMS = [("≥ 130 US$/MWh", RED, "o"), ("100 – 130", ORANGE, "o"), ("70 – 100", AMB, "o"), ("< 70", GRN, "o")]

# ---------- G1 Gantt: contratos vigentes y hasta cuándo ----------
v = blq[blq.gwh_vigente > 0].copy().sort_values(["fin", "inicio"])
fig, ax = canvas("Contratos regulados vigentes: ¿hasta cuándo?", "Cada barra es un bloque de suministro · grosor = energía anual · color = precio vigente (jul-2026)",
                 ax_rect=(0.25, 0.12, 0.56, 0.68), src=SRC)
ymax = 0; ys = []
for i, (_, r) in enumerate(v.iterrows()):
    h = 0.18 + 0.62 * np.sqrt(r.gwh_vigente / v.gwh_vigente.max())
    ax.add_patch(Rectangle((r.inicio, i - h / 2), r.fin - r.inicio + 1, h, color=pcol(r.precio_ref_usd_mwh), lw=0))
    ax.text(r.fin + 1.4, i, f"{fmt(r.gwh_vigente)} GWh · {fmt(r.precio_ref_usd_mwh)} US$", color=WHITE, fontsize=11.5, va="center")
    ys.append(f"{r.proceso}  {r.bloque.split(' (')[0]}")
ax.set_yticks(range(len(v))); ax.set_yticklabels(ys); ax.set_ylim(len(v) - 0.4, -0.6)
ax.axvline(2026.91, color=WHITE, lw=1.2, ls=":"); ax.text(2027.2, -0.9, "hoy", color=WHITE, fontsize=12)
ax.set_xlim(2011, 2048); style(ax, grid="x"); ax.set_xticks(range(2012, 2049, 4))
leg(fig, PCOL_ITEMS, 0.84, 0.72, fs=12.5, step=0.045)
note(fig, 0.84, 0.56, "Los 4 bloques de la\nlicitación 2013/03-2\n(11.955 GWh/año,\n109–164 US$/MWh)\nterminan entre\n2030 y 2033.", fs=12.5)
note(fig, 0.84, 0.36, "No aparecen 2021/01 ni\n2022/01: el 100% de su\nenergía terminó o está\nen término/arbitraje.", fs=11.5, a=0.6)
save(fig, G, "01_contratos_vigentes_hasta_cuando.png")

# ---------- G2 energía contratada por proceso vs demanda ----------
procs = ["2008/01", "2010/01", "2013/03-2", "2015/02", "2025/02", "2025/01", "2015/01", "2017/01", "2023/01"]
cols = {"2008/01": "#c0392b", "2010/01": "#e74c3c", "2013/03-2": RED, "2015/02": "#ff9a4d", "2025/02": "#bfa2ff", "2025/01": "#8f6bff",
        "2015/01": GRN, "2017/01": "#b9e07a", "2023/01": "#4fc3f7"}
yrs = S.index.values
fig, ax = canvas("Se acaban los contratos y la demanda sigue subiendo", "Energía contratada por licitación vs demanda regulada proyectada (GWh/año)", src=SRC)
bot = np.zeros(len(yrs))
for p in procs:
    val = S[p].values if p in S else np.zeros(len(yrs))
    ax.bar(yrs, val, bottom=bot, color=cols[p], width=0.78, lw=0); bot += val
ax.plot(yrs, S.demanda_regulada_cne_3_17A, color=WHITE, lw=3.2, marker="o", ms=5)
ax.plot(yrs, S.cne_tabla_4_2B_total, color=WHITE, lw=0, marker="_", ms=14, mew=2, alpha=0.6)
ax.fill_between(yrs, S.cne_tabla_4_2B_total, S.demanda_regulada_cne_3_17A, where=S.demanda_regulada_cne_3_17A > S.cne_tabla_4_2B_total,
                color=ORANGE, alpha=0.18, step=None, interpolate=True)
ax.text(2040.5, 36000, "Brecha a\nlicitar", color=ORANGE, fontsize=17, fontweight="bold", ha="center")
style(ax, "GWh/año"); ax.set_xticks(yrs[::2]); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: fmt(x)))
leg(fig, [(f"Lic. {p}", cols[p], "o") for p in procs[::-1]] + [("Demanda regulada (CNE)", WHITE, "-"), ("Total contratado CNE (Tabla 4.2.B)", WHITE, ":")], 0.75, 0.76, fs=12.5, step=0.043)
note(fig, 0.75, 0.27, f"2032: contratos cubren {fmt(S.loc[2032,'cobertura_%'])}% de la demanda\n2034: {fmt(S.loc[2034,'cobertura_%'])}%   ·   2042: {fmt(S.loc[2042,'cobertura_%'])}%", fs=13)
save(fig, G, "02_energia_contratada_vs_demanda.png")

# ---------- G3 los contratos más caros ----------
q = pv.sort_values("pnelp", ascending=False).drop_duplicates(["titular_hoy", "proceso", "bloque"]).head(16).iloc[::-1]
fig, ax = canvas("Los contratos más caros que pagamos hoy", "Precio vigente de la energía por suministrador y bloque (PNELP, US$/MWh, jul-2026) · etiqueta = año en que termina",
                 ax_rect=(0.30, 0.12, 0.52, 0.68), src=SRC)
ax.barh(range(len(q)), q.pnelp, color=[pcol(p) for p in q.pnelp], height=0.68)
for i, (_, r) in enumerate(q.iterrows()):
    ax.text(r.pnelp + 1.5, i, f"{fmt(r.pnelp,1)}  ·  {r.fin_contrato}", color=WHITE, fontsize=12.5, va="center")
ax.set_yticks(range(len(q))); ax.set_yticklabels([f"{r.titular_hoy} — {r.proceso} {r.bloque}" for _, r in q.iterrows()], fontsize=12)
ax.set_xlim(0, 200); style(ax, grid="x")
ax.axvline(62.54, color=WHITE, ls=":", lw=1.3); ax.text(63.5, -0.75, "clientes libres: 62,5 (ene-26)", color=WHITE, fontsize=11, va="top"); ax.set_ylim(-1.3, len(q) - 0.4)
note(fig, 0.84, 0.72, "Todos vienen de\nlicitaciones 2008–2014\n(Ley 20.018), indexados\na combustibles y CPI.", fs=12.5)
note(fig, 0.84, 0.52, "Contrato regulado más\ncaro: ERNC-1, 163,5\nUS$/MWh, termina 2030.", fs=12.5, col=ORANGE, a=1)
note(fig, 0.84, 0.36, "Mayor volumen caro:\nEngie, 5.040 GWh/año\na 135 US$/MWh\nhasta dic-2032.", fs=12.5)
save(fig, G, "03_contratos_mas_caros.png")

# ---------- G4 evolución precios adjudicados ----------
fig, ax = canvas("De 131 a 24 dólares… y de vuelta a 65", "Precio medio adjudicado por licitación (US$/MWh nominal)", src=SRC)
x = np.arange(len(PA))
ax.bar(x, PA.precio_adj_usd_mwh, color=[RED if a < 2015 else (GRN if a < 2023 else ORANGE) for a in PA.anio_adjudicacion], width=0.7)
for i, r in PA.iterrows():
    ax.text(i, r.precio_adj_usd_mwh + 2.5, fmt(r.precio_adj_usd_mwh, 1), color=WHITE, ha="center", fontsize=12.5, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([f"{p}\n{a}" for p, a in zip(PA.proceso, PA.anio_adjudicacion)], fontsize=9)
style(ax, "US$/MWh"); ax.set_ylim(0, 150)
ax.axvline(6.5, color=WHITE, ls=":", lw=1.2); ax.text(6.6, 143, "Ley 20.805 (2015)", color=WHITE, fontsize=12)
leg(fig, [("Ley 20.018: gas argentino, sequía, poca competencia", RED, "o"), ("Boom solar y eólico, 84 oferentes en 2015/01", GRN, "o"),
          ("Retorno al alza: riesgo, vertimiento, mix existente", ORANGE, "o")], 0.74, 0.74, fs=12, step=0.06)
note(fig, 0.74, 0.5, "2025/02 fue corto plazo\n(1 año): 98,7 US$/MWh.", fs=12, a=0.6)
save(fig, G, "04_precios_adjudicados.png")

# ---------- G5 precio medio de referencia y energía cara ----------
fig, ax = canvas("Cuándo se van los contratos caros", "Energía regulada contratada a ≥100 US$/MWh (barras) y precio medio de referencia del portafolio (línea)", src=SRC)
ax.bar(yrs, S["gwh_contratos_>=100usd"], color=RED, width=0.7, alpha=0.9)
style(ax, "GWh/año a ≥100 US$/MWh"); ax.set_xticks(yrs[::2]); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: fmt(x)))
a2 = ax.twinx(); a2.plot(yrs, S.precio_medio_ref_usd_mwh, color=WHITE, lw=3.2, marker="o", ms=6)
for y0 in [2026, 2030, 2034, 2042]:
    a2.text(y0, S.loc[y0, "precio_medio_ref_usd_mwh"] + 4, fmt(S.loc[y0, "precio_medio_ref_usd_mwh"]), color=WHITE, ha="center", fontsize=13, fontweight="bold")
a2.set_ylim(0, 130); a2.tick_params(colors=WHITE, labelsize=13, length=0)
for s in a2.spines.values(): s.set_visible(False)
a2.set_ylabel("US$/MWh (precio medio ref.)", color=WHITE, fontsize=14)
for y0, t in [(2026.6, "dic-26: Engie\n2008/01"), (2032.6, "2032-33: fin de\n2013/03-2")]:
    ax.annotate(t, (y0, 0), (y0 + 1.2, 23500), color=ORANGE, fontsize=12, ha="center", va="top")
ax.set_ylim(0, 24000)
note(fig, 0.75, 0.74, "Precio medio de referencia:\npromedio ponderado por\nenergía de bloque del PNELP\nvigente (jul-26) de cada\nbloque; contratos que\nempiezan en 2027-28 a su\nprecio adjudicado.", fs=12, a=0.7)
note(fig, 0.75, 0.42, "Ojo: los contratos nuevos\nque se liciten para la\nbrecha definirán el precio\nreal desde 2031.", fs=12.5, col=ORANGE, a=1)
save(fig, G, "05_cuando_se_van_contratos_caros.png")

# ---------- G6 promesas que no llegaron ----------
ad = pd.DataFrame({"proceso": ["2015/01", "2017/01", "2021/01", "2022/01"], "adj": [12430, 2200, 2310, 777], "caido": [940, 680, 2310, 777]})
fig, ax = canvas("Licitaciones baratas que no llegaron", "Energía adjudicada vs energía terminada anticipadamente o en término (GWh/año)", src=SRC)
x = np.arange(4)
ax.bar(x, ad.adj, color=DIM, width=0.6); ax.bar(x, ad.caido, color=ORANGE, width=0.6)
for i, r in ad.iterrows():
    ax.text(i, r.adj + 250, (f"{fmt(100*r.caido/r.adj,1)}% caído" if r.caido < r.adj else "100% caído"), color=WHITE, ha="center", fontsize=14, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([f"{p}\n{fmt(pr,1)} US$/MWh" for p, pr in zip(ad.proceso, [47.6, 32.5, 23.8, 37.38])], fontsize=13)
style(ax, "GWh/año"); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: fmt(x)))
leg(fig, [("Adjudicado", DIM, "o"), ("Terminado / en término", ORANGE, "o")], 0.75, 0.74)
note(fig, 0.75, 0.62, "4.581 de 17.717 GWh\n(25,9%) adjudicados desde\n2015 no se entregarán.\n\nPor eso hubo que licitar\n2025/01 y 2025/02:\n64,5 y 98,7 US$/MWh.", fs=13)
save(fig, G, "06_licitaciones_que_no_llegaron.png")

# ---------- G7 escenarios de tarifa (validado con SPEC) ----------
fig, ax = canvas("Hasta 2032 la tarifa la fijan los contratos viejos", "Precio medio de la energía regulada según precio al que se licite la brecha (US$/MWh, base jun-2026)", src=SRC +
                 " Validación: SPEC, seminario 19-nov-2026.")
yy = list(range(2026, 2041))
for pren, c in [(40, GRN), (50, AMB), (60, ORANGE)]:
    ax.plot(yy, S.loc[yy, f"precio_medio_renov_{pren}"], color=c, lw=3.2, marker="o", ms=5)
    ax.text(2040.3, S.loc[2040, f"precio_medio_renov_{pren}"], f"{fmt(S.loc[2040, f'precio_medio_renov_{pren}'],1)}", color=c, fontsize=15, fontweight="bold", va="center")
spec = {2027: 95.4, 2040: [48.5, 54.8, 61.1], 2033: [67.4, 74.4]}
ax.scatter([2027], [95.4], s=160, facecolor="none", edgecolor=WHITE, lw=2, zorder=5)
ax.scatter([2033, 2033, 2040, 2040, 2040], [67.4, 74.4, 48.5, 54.8, 61.1], s=160, facecolor="none", edgecolor=WHITE, lw=2, zorder=5)
ax.text(2027.3, 98, f"{fmt(S.loc[2027,'precio_medio_ref_usd_mwh'],1)} (SPEC 95,4)", color=WHITE, fontsize=13)
style(ax, "US$/MWh"); ax.set_ylim(40, 105); ax.set_xlim(2025.5, 2041.5); ax.set_xticks(yy[::2])
leg(fig, [("Brecha licitada a 40", GRN, "-"), ("Brecha licitada a 50", AMB, "-"), ("Brecha licitada a 60", ORANGE, "-"), ("Valor publicado por SPEC", WHITE, "o")], 0.75, 0.74, fs=13)
note(fig, 0.75, 0.52, "Mi modelo reproduce los\nvalores de SPEC con\n≤1,2 US$/MWh de\ndiferencia.\n\nEl gran escalón es 2033:\n−20 a −25 US$/MWh,\nal salir la 2013/03-2.", fs=13)
save(fig, G, "07_escenarios_tarifa_validado_SPEC.png")

# ================= TARJETAS 4:5 =================
N = 10
def card(i, big, title, src, nota=None, bc=ORANGE, bfs=100):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=NAVY)
    fig.text(0.07, 0.955, f"{i:02d}", color=ORANGE, fontsize=20, fontweight="bold", va="top")
    fig.text(0.13, 0.955, f"/ {N}", color=MUTED, fontsize=20, va="top")
    lax = fig.add_axes([0.70, 0.915, 0.24, 0.06]); lax.imshow(logo()); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.07, 0.86, big, color=bc, fontsize=bfs, fontweight="bold", va="top")
    fig.text(0.07, 0.715, title, color=WHITE, fontsize=34, fontweight="bold", va="top", linespacing=1.18)
    fig.add_artist(Line2D([0.07, 0.93], [0.1, 0.1], color=GRID, lw=1, transform=fig.transFigure))
    w = textwrap.wrap(src, 108)
    fig.text(0.07, 0.08, "\n".join(w), color=WHITE, alpha=0.6, fontsize=12, va="top")
    if nota:
        fig.text(0.07, 0.08 - 0.017 * len(w) - 0.006, "\n".join(textwrap.wrap(nota, 108)), color=WHITE, alpha=0.45, fontsize=11.5, va="top", linespacing=1.3)
    fig.add_artist(Line2D([0, 1], [0.003, 0.003], color=ORANGE, lw=10, transform=fig.transFigure))
    return fig
def area(fig, rect=(0.07, 0.14, 0.86, 0.34)):
    ax = fig.add_axes(rect, facecolor=NAVY)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(colors=WHITE, labelsize=15, length=0); return ax
def csave(fig, name):
    os.makedirs(T, exist_ok=True); fig.savefig(os.path.join(T, name), facecolor=NAVY, dpi=100); plt.close(fig); print("ok", name)
FCNE = "Fuente: CNE, ITD Precio de Nudo Promedio jul-2026 e Informe Final Licitaciones 2026."

# 1 — más de la mitad cara
s26 = S.loc[2026]; pct = 100 * s26["gwh_contratos_>=100usd"] / s26.total_reconstruido
fig = card(1, f"{fmt(pct)}%", "de la energía de los clientes\nregulados en 2026 se paga\na más de 100 US$/MWh", FCNE,
           "Contratos firmados entre 2008 y 2014. Precio vigente indexado (PNELP) en el punto de oferta; un cliente libre pagaba en promedio 62,5 US$/MWh (ene-26).")
ax = area(fig); ax.barh([0], [100], color=DIM, height=0.5); ax.barh([0], [pct], color=RED, height=0.5)
ax.text(pct / 2, 0, f"{fmt(s26['gwh_contratos_>=100usd']/1000,1)} TWh ≥100 US$", color=WHITE, ha="center", va="center", fontsize=19, fontweight="bold")
ax.text(pct + (100 - pct) / 2, 0, "resto", color=WHITE, ha="center", va="center", fontsize=17)
ax.set_xlim(0, 100); ax.set_ylim(-1, 1); ax.axis("off"); csave(fig, "01_mitad_energia_cara.png")

# 2 — el más caro
fig = card(2, "163,5", "US$/MWh: el contrato regulado\nmás caro que sigue vigente\n(ERNC-1, licitación 2013/03-2)", FCNE,
           "PNELP indexado jul-2026. Termina en 2030. Le siguen Cerro El Morado (159,0), Cerro Dominador/Abengoa (156,6) y Norvind (154,4).")
q = pv.sort_values("pnelp", ascending=False).drop_duplicates("titular_hoy").head(6).iloc[::-1]
ax = area(fig, (0.38, 0.14, 0.52, 0.34)); ax.barh(range(6), q.pnelp, color=[pcol(p) for p in q.pnelp], height=0.62)
for i, (_, r) in enumerate(q.iterrows()):
    ax.text(r.pnelp + 2, i, f"{fmt(r.pnelp,1)} · fin {r.fin_contrato}", color=WHITE, va="center", fontsize=15)
ax.set_yticks(range(6)); ax.set_yticklabels(q.titular_hoy, fontsize=15); ax.set_xlim(0, 230); ax.set_xticks([])
csave(fig, "02_contrato_mas_caro.png")

# 3 — Engie en un mes
fig = card(3, "31-dic", "vence el contrato de 2008\nde Engie para el norte:\n2.530 GWh a 120 US$/MWh", FCNE,
           "Licitación EMEL-SING 2008/01 (Emelari, Eliqsa, Elecda), 2012-2026. Junto al 2010/01 de Chilquinta (715 GWh, ~125 US$/MWh) salen 3,2 TWh caros este fin de año.", bfs=96)
ax = area(fig); vals = [2530, 715, 1485]; lab = ["Engie 2008/01\ndic-2026", "Chilquinta 2010/01\ndic-2026", "Enel 2010/01\ndic-2027"]
ax.bar(range(3), vals, color=[RED, ORANGE, ORANGE], width=0.6)
for i, vv in enumerate(vals): ax.text(i, vv + 80, f"{fmt(vv)} GWh", color=WHITE, ha="center", fontsize=17, fontweight="bold")
ax.set_xticks(range(3)); ax.set_xticklabels(lab, fontsize=15); ax.set_yticks([]); ax.set_ylim(0, 3000)
csave(fig, "03_engie_31_dic.png")

# 4 — 2033 el gran recambio
fig = card(4, "2030–33", "se van los 11.955 GWh\nde la licitación 2013/03-2,\nel corazón caro del sistema", FCNE,
           "Bloques BS1-BS4 a 15 años, PNELP vigente 109-164 US$/MWh. Engie (5.040 GWh a 135) termina en dic-2032; Cerro Dominador, El Campesino y Norvind en 2033.", bfs=96)
ax = area(fig); y3 = list(range(2026, 2037)); ax.bar(y3, [S.loc[y, "gwh_contratos_>=100usd"] for y in y3], color=RED, width=0.7)
ax.set_xticks(y3[::2]); ax.set_yticks([]); ax.text(2027.5, 20500, "TWh/año a ≥100 US$/MWh", color=WHITE, fontsize=15, alpha=0.8)
for y in [2026, 2030, 2034]: ax.text(y, S.loc[y, "gwh_contratos_>=100usd"] + 400, fmt(S.loc[y, "gwh_contratos_>=100usd"] / 1000, 1), color=WHITE, ha="center", fontsize=16, fontweight="bold")
ax.set_ylim(0, 22000); csave(fig, "04_recambio_2030_2033.png")

# 5 — 23,8 nunca llegó
fig = card(5, "0%", "de la licitación más barata\nde la historia (23,8 US$/MWh,\n2021/01) está entregando", "Fuente: CNE, Informe Final Licitaciones 2026 (§4) e Informe Mesas de Trabajo (ene-2026).",
           "2.310 GWh/año que debían partir en ene-2026: términos anticipados (OPDE, San Andrés, Canadian Solar, Racó) y Sonnedix (903 GWh) en arbitraje tras rechazo de fuerza mayor.")
ax = area(fig); ad2 = ad.copy(); x = np.arange(4)
ax.bar(x, ad2.adj, color=DIM, width=0.6); ax.bar(x, ad2.caido, color=ORANGE, width=0.6)
for i, r in ad2.iterrows(): ax.text(i, r.adj + 300, f"{fmt(100*r.caido/r.adj)}%", color=WHITE, ha="center", fontsize=17, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([f"{p}\n{fmt(pr,1)} US$" for p, pr in zip(ad2.proceso, [47.6, 32.5, 23.8, 37.38])], fontsize=14); ax.set_yticks([]); ax.set_ylim(0, 14500)
csave(fig, "05_la_mas_barata_no_llego.png")

# 6 — 1 de 4
fig = card(6, "1 de 4", "MWh adjudicados desde 2015\nse cayó antes de llegar\na las casas", "Fuente: CNE, Informe Mesas de Trabajo Licitaciones de Suministro (ene-2026).",
           "4.581 de 17.717 GWh/año de los procesos 2015/01, 2017/01, 2021/01 y 2022/01: términos anticipados o en proceso. Obligó a licitar 2025/01 y 2025/02.")
ax = area(fig, (0.07, 0.15, 0.86, 0.3));
for k in range(4):
    ax.add_patch(Rectangle((k * 1.1, 0), 1, 1, color=ORANGE if k == 0 else DIM))
ax.set_xlim(-0.1, 4.4); ax.set_ylim(-0.2, 1.2); ax.axis("off"); csave(fig, "06_uno_de_cuatro.png")

# 7 — brecha 2034
fig = card(7, f"{fmt(S.loc[2034,'cobertura_%'])}%", "de la demanda regulada de 2034\ntiene contrato hoy. El resto\nhay que licitarlo ya", FCNE,
           "Demanda regulada proyectada CNE (Tabla 3.17A) vs contratos vigentes y adjudicados (Tabla 4.2.B). CNE propone licitar ~19.300 GWh/año de componente base entre 2027 y 2030.")
ax = area(fig); ax.plot(yrs, S.demanda_regulada_cne_3_17A / 1000, color=WHITE, lw=4); ax.fill_between(yrs, 0, S.cne_tabla_4_2B_total / 1000, color=GRN, alpha=0.85, lw=0)
ax.fill_between(yrs, S.cne_tabla_4_2B_total / 1000, S.demanda_regulada_cne_3_17A / 1000, color=ORANGE, alpha=0.35, lw=0)
ax.text(2027, 12, "contratado", color=NAVY, fontsize=17, fontweight="bold"); ax.text(2038, 32, "sin contrato", color=ORANGE, fontsize=17, fontweight="bold")
ax.set_xticks([2026, 2030, 2034, 2038, 2042, 2045]); ax.set_yticks([0, 20, 40, 60]); ax.set_ylabel("TWh/año", color=WHITE, fontsize=14)
csave(fig, "07_brecha_2034.png")

# 8 — 131 a 24 a 65
fig = card(8, "131 · 24 · 65", "La montaña rusa del precio\nde la luz regulada en Chile\n(US$/MWh adjudicado)", "Fuente: CNE, Informe Mesas de Trabajo (ene-2026), Gráfico I.",
           "Máximo en 2012 (131,4), mínimo en 2021/01 (23,8), última licitación de largo plazo 2025/01: 64,5 US$/MWh (70% Henry Hub, 30% CPI).", bfs=82)
ax = area(fig); ax.plot(PA.anio_adjudicacion[:-1], PA.precio_adj_usd_mwh[:-1], color=ORANGE, lw=4, marker="o", ms=9)
for i in [4, 10, 13]: ax.text(PA.anio_adjudicacion[i], PA.precio_adj_usd_mwh[i] + 8, fmt(PA.precio_adj_usd_mwh[i], 1), color=WHITE, ha="center", fontsize=17, fontweight="bold")
ax.set_ylim(0, 150); ax.set_yticks([]); ax.set_xticks([2006, 2012, 2017, 2021, 2025]); csave(fig, "08_montana_rusa_precios.png")

# 9 — sobreprecio
SB = pd.read_csv(f"{D}/sobreprecio_2013_03_2_vs_60.csv", index_col=0)
tot = SB.loc[2027:2033, "MUSD_sobre_60"].sum()
fig = card(9, "US$ 900 M", "al año paga el cliente regulado\nsobre el precio de energía\nnueva por la licitación 2013/03-2", "Fuente: elaboración propia con CNE (contratos vigentes) y precios ponderados SPEC (19-nov-2026).",
           f"11.955 GWh/año a 135,6 US$/MWh vs energía nueva a 60 US$/MWh. Entre 2027 y 2033 suma ~US$ {fmt(tot/1000,1)} mil millones. La Ley 21.833 (art. 13° transitorio) habilita renegociarlos una vez, hasta dic-2027.", bfs=92)
ax = area(fig); yy2 = list(range(2027, 2034)); ax.bar(yy2, SB.loc[yy2, "MUSD_sobre_60"], color=RED, width=0.65)
for y in yy2: ax.text(y, SB.loc[y, "MUSD_sobre_60"] + 20, fmt(SB.loc[y, "MUSD_sobre_60"]), color=WHITE, ha="center", fontsize=15, fontweight="bold")
ax.set_xticks(yy2); ax.set_yticks([]); ax.set_ylim(0, 1050); csave(fig, "09_sobreprecio_900M.png")

# 10 — escalón 2033
fig = card(10, "−33%", "baja el precio medio de la\nenergía regulada entre 2032\ny 2034, al salir los contratos caros", "Fuente: elaboración propia con CNE; validado con SPEC (19-nov-2026).",
           "Escenario con la brecha licitada a 50 US$/MWh: de 85,6 (2032) a 57,6 (2034). A 40 US$/MWh baja a 52; a 60, a 63. Precios reales jun-2026, solo componente energía.")
ax = area(fig); yy = list(range(2026, 2041))
ax.plot(yy, S.loc[yy, "precio_medio_renov_50"], color=ORANGE, lw=5, marker="o", ms=8)
for y in [2026, 2032, 2034, 2040]: ax.text(y, S.loc[y, "precio_medio_renov_50"] + 5, fmt(S.loc[y, "precio_medio_renov_50"]), color=WHITE, ha="center", fontsize=17, fontweight="bold")
ax.set_ylim(40, 115); ax.set_yticks([]); ax.set_xticks([2026, 2030, 2034, 2038]); csave(fig, "10_escalon_2033.png")
