"""Historia de generación + escenarios PELP 2028-2032 (E2 y N2) vs lo que la cartera real de proyectos permite.

Uso: python pelp_vs_realidad.py <pelp.xlsx> <cap_tec.csv> <carpeta_solar_datos> <carpeta_salida>

Método
- Generación histórica (Energía Abierta/CEN) y escenarios simulados PELP: del Excel.
- Capacidad por tecnología: gráfico del reporte del Ministerio (digitalizado, validado con CNE).
- Factor de planta efectivo (incluye vertimientos) = GWh del año / (MW promedio del año × 8,76).
- Generación "realista" 2026-2029 = MW proyectados con la cartera actual (Monte Carlo, ver solar_eolica.py)
  × factor de planta 2025 (banda: P10 de MW × FP mínimo 2023-25, P90 × FP máximo 2023-25).
- MW que implica la PELP = GWh del escenario / (FP 2025 × 8,76).
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estilo import *
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

XL, CAP, SD, OUT = sys.argv[1:5]
G = os.path.join(OUT, "graficos"); T = os.path.join(OUT, "datos"); os.makedirs(T, exist_ok=True)
E = {}
for sc, sh in [("E2", "Histórico+E2"), ("N2", "Histórico+N2")]:
    d = pd.read_excel(XL, sheet_name=sh); d.columns = ["anio", "gwh", "tec", "fuente", "tipo"]
    E[sc] = d.pivot_table(index="anio", columns="tec", values="gwh", aggfunc="sum")
C = pd.read_csv(CAP); C["p"] = pd.PeriodIndex(C.mes, freq="M"); C = C[C.solar_mw > 0]
C["anio"] = C.p.dt.year
capA = C.groupby("anio")[["solar_mw", "eolica_mw"]].mean()
TEC = {"solar": ("Solar Fotovoltaica", "solar_mw", "#ffbd00", "Solar"), "eolica": ("Eólica en tierra", "eolica_mw", "#80b918", "Eólica")}
CE2, CN2 = WHITE, ORANGE
SRC2 = ("Fuente: generación histórica Energía Abierta/CEN y escenarios PELP 2028-2032 (informe preliminar, simulación); capacidad: "
        "Ministerio de Energía (reportes de proyectos, digitalizado); proyección: elaboración propia con la cartera a oct-26.")
res = {}
for k, (tn, col, c_, nom) in TEC.items():
    h = E["E2"][tn].loc[2015:2025]
    fp = (h / (capA[col].reindex(h.index) * 8.76)).dropna()
    fp25, fpmin, fpmax = fp.loc[2025], fp.loc[2023:2025].min(), fp.loc[2023:2025].max()
    F = pd.read_csv(f"{SD}/proyeccion_{k}_montecarlo.csv"); F["anio"] = F.mes.str[:4].astype(int)
    # 2026: meses observados (capacidad digitalizada) + meses proyectados
    obs26 = C[C.anio == 2026][col].mean()
    ann = F.groupby("anio")[["p10", "p50", "p90"]].mean()
    n_obs = 9  # ene-sep 2026 observados
    for qn in ["p10", "p50", "p90"]:
        ann.loc[2026, qn] = (obs26 * n_obs + F[F.anio == 2026][qn].mean() * (12 - n_obs)) / 12
    ann = ann.loc[2026:2029]
    gen = pd.DataFrame({"p10": ann.p10 * fp25 * 8.76, "p50": ann.p50 * fp25 * 8.76, "p90": ann.p90 * fp25 * 8.76})  # banda = incertidumbre de MW; FP 2025 fijo
    pel = pd.DataFrame({sc: E[sc][tn].loc[2026:2032] for sc in E})
    mw_impl = pel / (fp25 * 8.76)
    out = pd.concat([h.rename("historico_gwh"), gen.add_prefix("realista_gwh_"), pel.add_prefix("pelp_gwh_"),
                     capA[col].rename("mw_promedio_anual_hist"), ann.add_prefix("mw_realista_"), mw_impl.add_prefix("mw_implicito_pelp_"),
                     fp.rename("factor_planta_efectivo")], axis=1)
    out.to_csv(f"{T}/pelp_vs_realista_{k}.csv")
    res[k] = dict(h=h, gen=gen, pel=pel, ann=ann, mw_impl=mw_impl, fp=fp, fp25=fp25, out=out)
    print(nom, "FP", fp.round(3).to_dict()); print(out.loc[2024:2030].round(0).to_string())

    # ---------- gráfico por tecnología ----------
    g28 = gen.loc[2028, "p50"]; e28, n28 = pel.loc[2028, "E2"], pel.loc[2028, "N2"]
    cruce = [y for y in gen.index if gen.loc[y, "p50"] >= pel.loc[y, "E2"]]
    titulo = (f"{nom}: la PELP salta en 2026; la cartera real la alcanza recién en {cruce[0]}" if cruce
              else f"{nom}: la cartera real va por debajo de la PELP al menos hasta 2029")
    fig, ax = canvas(titulo,
                     f"Generación [TWh/año]: histórico, escenarios PELP E2 y N2 (simulados) y lo que permite la cartera actual de proyectos",
                     ax_rect=(0.07, 0.11, 0.43, 0.6), src=SRC2)
    ax.plot(h.index, h / 1000, color=c_, lw=3.5)
    for sc, cc in [("E2", CE2), ("N2", CN2)]:
        ax.plot([2025] + list(pel.index), [h.loc[2025] / 1000] + list(pel[sc] / 1000), color=cc, lw=2.2, ls="--")
        ax.text(2032.1, pel.loc[2032, sc] / 1000, f"PELP {sc}", color=cc, fontsize=12, va="center", fontweight="bold")
    xx = [2025] + list(gen.index)
    ax.fill_between(xx, [h.loc[2025] / 1000] + list(gen.p10 / 1000), [h.loc[2025] / 1000] + list(gen.p90 / 1000), color=c_, alpha=0.22, lw=0)
    ax.plot(xx, [h.loc[2025] / 1000] + list(gen.p50 / 1000), color=c_, lw=3, ls=":")
    ax.text(2029.25, gen.loc[2029, "p50"] / 1000 - 2.5, "Cartera\nreal", color=c_, fontsize=12, va="center", fontweight="bold")
    ax.axvline(2025.5, color=MUTED, lw=1, ls=":")
    ax.annotate("", xy=(2028, g28 / 1000), xytext=(2028, e28 / 1000), arrowprops=dict(arrowstyle="<->", color=WHITE, lw=1.4))
    ax.text(2027.75, (g28 + e28) / 2000 - (e28 - g28) / 1000 * 1.2, f"−{fmt((e28 - g28) / 1000, 1)} TWh\nen 2028", color=WHITE, fontsize=12, ha="right", va="top", fontweight="bold")
    style(ax, "TWh/año"); ax.set_xlim(2015, 2033.3); ax.set_xticks(range(2015, 2033, 3))
    ax.set_title("Generación", color=WHITE, fontsize=16, fontweight="bold", loc="left")
    ax2 = fig.add_axes([0.58, 0.11, 0.38, 0.6], facecolor=NAVY)
    hm = capA[col].loc[2015:2025]
    ax2.plot(hm.index, hm, color=c_, lw=3.5)
    for sc, cc in [("E2", CE2), ("N2", CN2)]:
        ax2.plot([2025] + list(mw_impl.index), [hm.loc[2025]] + list(mw_impl[sc]), color=cc, lw=2.2, ls="--")
    ax2.fill_between([2025] + list(ann.index), [hm.loc[2025]] + list(ann.p10), [hm.loc[2025]] + list(ann.p90), color=c_, alpha=0.22, lw=0)
    ax2.plot([2025] + list(ann.index), [hm.loc[2025]] + list(ann.p50), color=c_, lw=3, ls=":")
    m28 = mw_impl.loc[2028, "E2"] - ann.loc[2028, "p50"]
    ax2.text(2028, mw_impl.loc[2028, "E2"] + 600, f"faltan ~{fmt(m28)} MW\nen 2028 (vs E2)", color=WHITE, fontsize=12, ha="center", fontweight="bold")
    style(ax2, "MW promedio del año"); ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))
    ax2.set_xlim(2015, 2032.5); ax2.set_xticks(range(2015, 2033, 3))
    ax2.set_title("Capacidad que hace falta", color=WHITE, fontsize=16, fontweight="bold", loc="left")
    fig.text(0.05, 0.80, f"Factor de planta efectivo {nom.lower()} 2025: {fp25*100:.1f}% (incluye vertimientos). La PELP pide {fmt(e28/1000,1)} TWh en 2028 (E2); "
             f"con la cartera actual se llegaría a ~{fmt(g28/1000,1)} TWh ({fmt(gen.loc[2028,'p10']/1000,1)}–{fmt(gen.loc[2028,'p90']/1000,1)}).",
             color=WHITE, alpha=0.85, fontsize=12.5)
    for i, (lb, cc, ls) in enumerate([("Histórico", c_, "-"), ("PELP E2 (simulado)", CE2, "--"), ("PELP N2 (simulado)", CN2, "--"),
                                       ("Cartera real: mediana y rango 80% de MW, FP 2025", c_, ":")]):
        x0 = [0.07, 0.19, 0.35, 0.51][i]
        fig.add_artist(Line2D([x0, x0 + 0.022], [0.755, 0.755], color=cc, lw=3, ls=ls, transform=fig.transFigure))
        fig.text(x0 + 0.028, 0.755, lb, color=WHITE, fontsize=11.5, va="center")
    save(fig, G, f"F_{k}_pelp_vs_cartera.png")

# ---------- F3 resumen 2026: lo que la PELP asume vs lo que va ocurriendo ----------
tecs = [("Solar Fotovoltaica", "Solar"), ("Eólica en tierra", "Eólica"), ("Hidráulica", "Hidráulica"), ("Carbón", "Carbón"), ("Gas Natural", "Gas natural")]
fig, ax = canvas("2026: lo que la PELP supone vs lo que muestran los datos",
                 "Generación [TWh]: 2025 real, 2026 estimado con la capacidad que de verdad entró (solar y eólica) y 2026 en la PELP",
                 ax_rect=(0.07, 0.13, 0.64, 0.62), src=SRC2)
x = np.arange(len(tecs)); w = 0.2
r25 = [E["E2"][t].loc[2025] / 1000 for t, _ in tecs]
est = [res["solar"]["gen"].loc[2026, "p50"] / 1000, res["eolica"]["gen"].loc[2026, "p50"] / 1000, np.nan, np.nan, np.nan]
e2 = [E["E2"][t].loc[2026] / 1000 for t, _ in tecs]; n2 = [E["N2"][t].loc[2026] / 1000 for t, _ in tecs]
for off, vals, cc, lab in [(-1.5, r25, MUTED, "2025 real"), (-0.5, est, "#ffbd00", "2026 estimado (capacidad real × FP 2025)"),
                           (0.5, e2, CE2, "2026 PELP E2"), (1.5, n2, CN2, "2026 PELP N2")]:
    ax.bar(x + off * w, np.nan_to_num(vals), w, color=cc, alpha=0.95 if cc != CE2 else 0.8)
    for i, v in enumerate(vals):
        if not np.isnan(v):
            ax.text(x[i] + off * w, v + 0.4, fmt(v, 1), ha="center", color=WHITE, fontsize=10.5)
ax.set_xticks(x); ax.set_xticklabels([n for _, n in tecs], fontsize=14); style(ax, "TWh")
y = leg(fig, [("2025 real", MUTED, "o"), ("2026 estimado", "#ffbd00", "o"), ("2026 PELP E2", CE2, "o"), ("2026 PELP N2", CN2, "o")], 0.75, 0.74, fs=12.5)
ds = res["solar"]; dw = res["eolica"]
note(fig, 0.75, y - 0.02,
     f"La PELP arranca 2026 con solar\n+{(E['E2']['Solar Fotovoltaica'].loc[2026]/E['E2']['Solar Fotovoltaica'].loc[2025]-1)*100:.0f}% sobre 2025; con la capacidad\n"
     f"que realmente entró, el alza es\n~{(ds['gen'].loc[2026,'p50']/ds['h'].loc[2025]-1)*100:.0f}% (CNE: ago-26 +13,8% interanual).\n\n"
     f"Eólica: PELP +{(E['E2']['Eólica en tierra'].loc[2026]/E['E2']['Eólica en tierra'].loc[2025]-1)*100:.0f}%; datos ~+{(dw['gen'].loc[2026,'p50']/dw['h'].loc[2025]-1)*100:.0f}%\n(CNE: ago-26 +18,1%).\n\n"
     "Gas natural cae de 13,2 a 3,9 TWh en\nla PELP 2026: supuesto de despacho\nque conviene contrastar con el año\ncerrado.", fs=12.5)
save(fig, G, "F3_pelp_2026_vs_datos.png")
