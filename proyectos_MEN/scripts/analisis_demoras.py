"""Análisis de demoras de proyectos (generación y almacenamiento), ene-2021 → último reporte.

Uso: python analisis_demoras.py <carpeta_db_v2> <carpeta_salida>

Métricas (ver decisiones D07, D09, D10 de la base):
  atraso de interconexión = primer mes en pruebas − fecha estimada de interconexión prometida la 1ª vez que el proyecto
                            figura en construcción (meses). Para los que siguen en construcción con la fecha vencida
                            se usa el atraso mínimo (censurado) y se estima con Kaplan-Meier.
  meses en pruebas        = mes de entrada a operación − mes de entrada a pruebas.
  promesa → operación     = mes de operación comercial − fecha prometida inicial.
"""
import sys, os, re, unicodedata
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estilo import *
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

D, OUT = sys.argv[1:3]
G_OUT = os.path.join(OUT, "graficos"); T_OUT = os.path.join(OUT, "datos")
os.makedirs(T_OUT, exist_ok=True)
P = pd.read_csv(f"{D}/proyectos.csv")
ULT = pd.read_csv(f"{D}/snapshots.csv", usecols=["mes"]).mes.max()


def md(a, b):
    if not isinstance(a, str) or not isinstance(b, str):
        return np.nan
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def grupo(r):
    if r.categoria == "almacenamiento":
        return "BESS"
    t = r.tecnologia
    if t == "Solar":
        return "Solar PMGD (≤9 MW)" if r.pmgd else "Solar >9 MW"
    if t == "Eólica":
        return "Eólica"
    if t in ("Hidro", "Minihidro"):
        return "Hidro / minihidro"
    if t == "Térmica":
        return "Térmica"
    return "Otras"


TIT = [("enel", "Enel"), ("colbun", "Colbún"), ("aes ", "AES Andes"), ("aes andes", "AES Andes"), ("aes gener", "AES Andes"),
       ("engie", "Engie"), ("acciona", "Acciona"), ("atlas", "Atlas Renewable"), ("grenergy", "Grenergy"), ("cgn", "CGN"),
       ("statkraft", "Statkraft"), ("innergex", "Innergex"), ("mainstream", "Mainstream"), ("codelco", "Codelco"),
       ("sonnedix", "Sonnedix"), ("opdenergy", "Opdenergy"), ("verano", "Verano Energy"), ("solek", "Solek"),
       ("cerro dominador", "Cerro Dominador"), ("ibereolica", "Ibereólica"), ("zelestra", "Zelestra"), ("contour", "ContourGlobal"),
       ("pacific hydro", "Pacific Hydro"), ("guacolda", "Guacolda"), ("total", "TotalEnergies"), ("gpg", "GPG"),
       ("naturgy", "GPG"), ("metlen", "Metlen"), ("mytilineos", "Metlen"), ("orazul", "Orazul"), ("arroyo", "Arroyo Energy"),
       ("fotovoltaica", "Varios SpA (PMGD)")]


def titular(t):
    s = "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn").lower() + " "
    for k, v in TIT:
        if k in s:
            return v
    return str(t).strip()[:30]


X = P[P.categoria.isin(["generacion", "almacenamiento"]) & P.cod_prometido_inicial.notna()].copy()
X["grupo"] = X.apply(grupo, axis=1)
X["interconectado"] = X.mes_interconexion_real.notna()
X["atraso_obs"] = np.where(X.interconectado, X.atraso_real_meses, X.atraso_minimo_censurado_meses)
X = X[X.atraso_obs.notna() & ~X.estado_actual.isin(["salio_sin_registro", "dividido_en_etapas"])].copy()
X["promesa_a_operacion_meses"] = [md(a, b) for a, b in zip(X.cod_prometido_inicial, X.mes_entrada_operacion)]
X["anio_cod_prometido"] = X.cod_prometido_inicial.str[:4].astype(int)
X["titular_grupo"] = X.titular.map(titular)
X["bess_hibrido"] = np.where(X.grupo == "BESS", X.nombre.str.contains(r"PFV|\bPE\b|Parque|Solar|E[óo]lic|\bFV\b|Fotov|H[íi]brid|\+", case=False), np.nan)
X["horas"] = X.mwh / X.mw
ORD = ["BESS", "Solar >9 MW", "Solar PMGD (≤9 MW)", "Eólica", "Hidro / minihidro", "Térmica"]


def km(t, e):
    t = np.asarray(t, float); e = np.asarray(e, bool)
    ts = np.sort(np.unique(t[e])); S = 1.0; out = [(t.min() - 1, 1.0)]
    for u in ts:
        n = (t >= u).sum(); d = ((t == u) & e).sum(); S *= 1 - d / n; out.append((u, S))
    return pd.DataFrame(out, columns=["t", "S"])


def resumen(d):
    k = km(d.atraso_obs.clip(lower=-6), d.interconectado)
    med = k[k.S <= 0.5].t.min()
    p = lambda m: 1 - k[k.t <= m].S.min() if (k.t <= m).any() else 0.0
    done = d[d.interconectado]
    return pd.Series(dict(proyectos=len(d), aun_sin_interconectar=int((~d.interconectado).sum()), mw=d.mw.sum(),
                          atraso_mediano_km=med, pct_a_tiempo=p(0), pct_hasta_3m=p(3), pct_hasta_6m=p(6), pct_hasta_12m=p(12),
                          atraso_promedio_terminados=done.atraso_real_meses.mean(),
                          pruebas_mediana=d.meses_en_pruebas.median(),
                          promesa_a_operacion_mediana=d.promesa_a_operacion_meses.median(),
                          revisiones_cod_mediana=d.n_cambios_cod.median(),
                          postergacion_cod_mediana=d.postergacion_cod_meses.median()))


R = pd.DataFrame({g: resumen(X[X.grupo == g]) for g in ORD}).T
R.loc["Total generación"] = resumen(X[X.grupo != "BESS"])
R.to_csv(f"{T_OUT}/resumen_demoras_por_grupo.csv")
TY = []
X["g2"] = np.where(X.grupo == "BESS", "BESS", "Generación")
for (g2, y), d in X[X.grupo != "Otras"].groupby(["g2", "anio_cod_prometido"]):
    s = resumen(d); s["grupo"] = g2; s["anio_cod_prometido"] = y; TY.append(s)
TY = pd.DataFrame(TY); TY.to_csv(f"{T_OUT}/demoras_por_anio_prometido.csv", index=False)
TT = X.groupby("titular_grupo").apply(resumen); TT = TT[TT.proyectos >= 5].sort_values("atraso_mediano_km")
TT.to_csv(f"{T_OUT}/demoras_por_titular.csv")
RG = X[X.grupo != "BESS"].groupby("region").apply(resumen); RG = RG[RG.proyectos >= 8].sort_values("atraso_mediano_km")
RG.to_csv(f"{T_OUT}/demoras_por_region.csv")
X["tamano"] = pd.cut(X.mw, [0, 3, 9, 50, 200, 5000], labels=["≤3 MW", "3–9 MW", "9–50 MW", "50–200 MW", ">200 MW"])
TM = X[X.grupo != "BESS"].groupby("tamano").apply(resumen); TM.to_csv(f"{T_OUT}/demoras_por_tamano.csv")
PR = P[P.meses_en_pruebas.notna() & P.categoria.isin(["generacion", "almacenamiento"])].copy()
PR["grupo"] = PR.apply(grupo, axis=1); PR["anio_pruebas"] = PR.mes_entrada_pruebas.str[:4].astype(int)
PRt = PR.groupby(["grupo", "anio_pruebas"]).meses_en_pruebas.agg(["median", "mean", "size"]).reset_index()
PRt.to_csv(f"{T_OUT}/meses_en_pruebas_por_grupo_anio.csv", index=False)
cols = ["proyecto_id", "nombre", "grupo", "titular", "titular_grupo", "region", "comuna", "mw", "mwh", "horas", "bess_hibrido",
        "estado_actual", "mes_inicio_construccion_obs", "cohorte_construccion", "cod_prometido_inicial", "cod_heredado_de",
        "cod_vigente", "n_cambios_cod", "postergacion_cod_meses", "mes_entrada_pruebas", "mes_entrada_operacion",
        "operacion_inferida", "interconectado", "atraso_obs", "meses_en_pruebas", "meses_en_pruebas_censurado",
        "promesa_a_operacion_meses", "pmgd", "historial"]
X[[c for c in cols if c in X.columns]].sort_values(["grupo", "atraso_obs"], ascending=[True, False]).to_csv(
    f"{T_OUT}/demoras_por_proyecto.csv", index=False)
print(R.round(2).to_string())

# ============================================================ D1 Kaplan-Meier
fig, ax = canvas("¿Cuánto se demoran en conectarse después de la fecha prometida?",
                 "% de proyectos ya interconectados según meses transcurridos desde la fecha prometida (Kaplan-Meier)")
for g in ORD:
    d = X[X.grupo == g]; k = km(d.atraso_obs.clip(lower=-6), d.interconectado)
    ax.step(k.t, (1 - k.S) * 100, where="post", color=GRUPO_COL[g], lw=3.2 if g == "BESS" else 2.4)
    y12 = (1 - k[k.t <= 12].S.min()) * 100
ax.axvline(0, color=WHITE, lw=1.2, ls="--", alpha=0.7)
ax.text(0.3, 103, "fecha prometida", color=WHITE, fontsize=12, alpha=0.8)
ax.axhline(50, color=MUTED, lw=1, ls=":"); ax.text(-5.8, 52, "50%", color=MUTED, fontsize=11)
ax.set_xlim(-6, 24); ax.set_ylim(0, 108)
ax.set_xticks(range(-6, 25, 3)); style(ax, "% interconectados")
ax.set_xlabel("Meses respecto de la fecha prometida (negativo = antes)", color=WHITE, fontsize=14, labelpad=10)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
items = [(f"{g}  · med. {fmt(R.loc[g,'atraso_mediano_km'])} m", GRUPO_COL[g], "-") for g in ORD]
y = leg(fig, items, 0.74, 0.76, fs=12.5, step=0.042)
tg = R.loc["Total generación"]
note(fig, 0.74, y - 0.02,
     f"Solo el {tg.pct_a_tiempo*100:.0f}% de las centrales de generación\nse conecta en la fecha prometida; la mediana\n"
     f"llega {fmt(tg.atraso_mediano_km)} meses tarde.\n\nLas baterías cumplen mejor: el "
     f"{R.loc['BESS','pct_hasta_3m']*100:.0f}% ya está\nconectado a los 3 meses. La térmica es la\nque más se arrastra "
     f"(mediana {fmt(R.loc['Térmica','atraso_mediano_km'])} meses).\n\nIncluye proyectos que siguen esperando\n(censurados): no se excluyen los atrasados.", fs=12.5)
save(fig, G_OUT, "D1_curva_conexion_vs_fecha_prometida.png")

# ============================================================ D2 anatomía del atraso
fig, ax = canvas("Anatomía de la demora: de la promesa a la operación comercial",
                 "Meses (mediana) desde la fecha de interconexión prometida: atraso en conectarse + tiempo en pruebas",
                 ax_rect=(0.17, 0.13, 0.54, 0.64))
gg = ORD[::-1]; yv = np.arange(len(gg))
a = [max(0, X[(X.grupo == g) & X.interconectado & X.mes_entrada_operacion.notna()].atraso_real_meses.median()) for g in gg]
b = [X[(X.grupo == g)].meses_en_pruebas.median() for g in gg]
tot = [X[(X.grupo == g)].promesa_a_operacion_meses.median() for g in gg]
ax.barh(yv, a, color=[GRUPO_COL[g] for g in gg], height=0.6)
ax.barh(yv, b, left=a, color=[GRUPO_COL[g] for g in gg], alpha=0.45, height=0.6, hatch="//", edgecolor=NAVY)
for i, g in enumerate(gg):
    ax.text(a[i] / 2, i, fmt(a[i]), ha="center", va="center", color=NAVY, fontsize=13, fontweight="bold")
    ax.text(a[i] + b[i] / 2, i, fmt(b[i]), ha="center", va="center", color=WHITE, fontsize=13, fontweight="bold")
    ax.text(a[i] + b[i] + 0.3, i, f"≈ {fmt(tot[i])} meses", va="center", color=WHITE, fontsize=13)
ax.set_yticks(yv); ax.set_yticklabels(gg, fontsize=14); style(ax, grid="x")
ax.set_xlabel("Meses desde la fecha prometida", color=WHITE, fontsize=14, labelpad=10); ax.set_xlim(0, max(tot) + 4)
y = leg(fig, [("Atraso en conectarse (a pruebas)", WHITE, "o"), ("Tiempo en pruebas hasta operación", MUTED, "o")], 0.74, 0.74, fs=12.5)
note(fig, 0.74, y - 0.02,
     "Para una batería, la fecha prometida\nsuele cumplirse en la conexión, pero\nluego pasa ~5 meses en pruebas: la\n"
     "operación comercial llega ~6 meses\ndespués de lo comprometido.\n\nEn solar y eólica de gran escala\n"
     "ambos tramos pesan: casi un año\nentre la promesa y la operación.\n\nTotal = mediana de cada proyecto\n(no es la suma exacta de tramos).", fs=12.5)
save(fig, G_OUT, "D2_anatomia_demora_promesa_a_operacion.png")

# ============================================================ D3 tendencia por año prometido
fig, ax = canvas("¿Mejora el cumplimiento con los años?",
                 "Atraso mediano (Kaplan-Meier) y % a tiempo según el año de la fecha prometida")
for g2, col, mk in [("Generación", "#ffbd00", "o"), ("BESS", "#ff00ff", "D")]:
    d = TY[(TY.grupo == g2) & (TY.anio_cod_prometido <= 2026) & (TY.proyectos >= 5)]
    ax.plot(d.anio_cod_prometido, d.atraso_mediano_km, color=col, lw=3, marker=mk, ms=10)
    for _, r in d.iterrows():
        ax.text(r.anio_cod_prometido, r.atraso_mediano_km + 0.35, f"{fmt(r.atraso_mediano_km)} m\n{r.pct_a_tiempo*100:.0f}% a tiempo",
                ha="center", color=col, fontsize=11.5, fontweight="bold")
        ax.text(r.anio_cod_prometido, -0.9 if g2 == "Generación" else -1.6, f"n={int(r.proyectos)}", ha="center", color=col, fontsize=10, alpha=0.8)
ax.set_ylim(-2, 9); ax.set_xticks(range(2021, 2027)); style(ax, "Atraso mediano [meses]")
y = leg(fig, [("Generación (todas las tecnologías)", "#ffbd00", "-"), ("Almacenamiento (BESS)", "#ff00ff", "-")], 0.74, 0.74, fs=12.5)
g = TY[(TY.grupo == "Generación")].set_index("anio_cod_prometido")
note(fig, 0.74, y - 0.02,
     f"Los proyectos que prometían conectarse\nen 2023 fueron los peores (mediana\n{fmt(g.loc[2023,'atraso_mediano_km'])} meses, "
     f"{g.loc[2023,'pct_a_tiempo']*100:.0f}% a tiempo). Desde 2024\nhay una leve mejora, pero el 'a tiempo'\nsigue bajo 25%.\n\n"
     "2026 aún es parcial: 19 proyectos de\ngeneración y 14 BESS con fecha 2026\nsiguen sin conectarse.", fs=12.5)
save(fig, G_OUT, "D3_tendencia_cumplimiento_por_anio.png")

# ============================================================ D4 meses en pruebas
fig, ax = canvas("El cuello de botella silencioso: meses en pruebas",
                 "Mediana de meses entre la entrada a pruebas y la operación comercial, por año de entrada a pruebas")
for g in ORD:
    d = PRt[(PRt.grupo == g) & (PRt["size"] >= 3)]
    if len(d) < 2:
        continue
    ax.plot(d.anio_pruebas, d["median"], color=GRUPO_COL[g], lw=3.2 if g == "BESS" else 2.4, marker="o", ms=9)
    r = d.iloc[-1]; ax.text(r.anio_pruebas + 0.08, r["median"], g, color=GRUPO_COL[g], fontsize=12, va="center", fontweight="bold")
ax.set_xticks(range(2021, 2027)); ax.set_xlim(2020.7, 2026.9); style(ax, "Meses en pruebas (mediana)")
y = leg(fig, [(g, GRUPO_COL[g], "-") for g in ORD if g != "Térmica"], 0.76, 0.74, fs=12.5, step=0.04)
bp = PR[PR.grupo == "BESS"].meses_en_pruebas
note(fig, 0.76, y - 0.02,
     f"Las baterías pasan {fmt(bp.median())} meses en pruebas\n(rango {fmt(bp.min())}–{fmt(bp.max())}), muy estable desde 2024.\n\n"
     "La eólica empeoró: de ~4–6 meses\n(2021-23) a 8–10 meses (2024-25).\n\nPMGD solares: 2–4 meses.\n\n"
     "Solo años con 3+ proyectos que\nterminaron sus pruebas. 2026 incluye\nsolo los que ya salieron de pruebas\n(sesgo a la baja).", fs=12.5)
save(fig, G_OUT, "D4_meses_en_pruebas_por_tecnologia.png")

# ============================================================ D5 BESS: promesa, conexión y operación
B = X[(X.grupo == "BESS")].copy().sort_values(["cod_prometido_inicial", "mes_entrada_pruebas"])
B = B[B.mes_entrada_pruebas.notna()]
fig, ax = canvas("Baterías: promesa, conexión y operación, proyecto a proyecto",
                 "Cada fila es un BESS: fecha de interconexión prometida, entrada a pruebas y operación comercial",
                 size=(19.2, 17), ax_rect=(0.25, 0.07, 0.47, 0.79))
fig.texts[0].set_y(0.955); fig.texts[1].set_y(0.91)
fig.axes[0].set_position([0.83, 0.91, 0.14, 0.07])
tsf = lambda m: pd.Period(m, "M").to_timestamp() if isinstance(m, str) else None
for i, r in enumerate(B.itertuples()):
    p0, p1, p2 = tsf(r.cod_prometido_inicial), tsf(r.mes_entrada_pruebas), tsf(r.mes_entrada_operacion)
    fin = p2 or pd.Period(ULT, "M").to_timestamp()
    ax.plot([min(p0, p1), fin], [i, i], color=MUTED, lw=1, alpha=0.5)
    ax.plot([p1, fin], [i, i], color="#ff8af7", lw=4, alpha=0.9 if p2 else 0.5, solid_capstyle="butt")
    ax.plot(p0, i, "o", mfc="none", mec=WHITE, ms=8, mew=1.6)
    ax.plot(p1, i, "D", color="#ff8af7", ms=7)
    if p2:
        ax.plot(p2, i, "s", color="#ff00ff", ms=8)
    else:
        ax.text(fin, i, "  en pruebas", color="#ff8af7", fontsize=9.5, va="center")
ax.set_yticks(range(len(B))); ax.set_yticklabels([f"{n[:34]}  ({fmt(m)} MW)" for n, m in zip(B.nombre, B.mw)], fontsize=9.5)
ax.invert_yaxis(); style(ax, grid="x")
import matplotlib.dates as mdates
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: ml(mdates.num2date(v).strftime("%Y-%m"))))
ax.tick_params(axis="x", labelsize=11)
y = leg(fig, [("Fecha de interconexión prometida", WHITE, "o"), ("Entrada a pruebas (conexión real)", "#ff8af7", "o"),
              ("Operación comercial", "#ff00ff", "o")], 0.75, 0.76, fs=12)
bb = B[B.mes_entrada_operacion.notna()]
note(fig, 0.75, y - 0.02,
     f"{len(B)} BESS ya conectados (desde mar-24).\n{len(bb)} ya en operación comercial.\n\n"
     f"Conexión: mediana {fmt(B.atraso_real_meses.median())} mes(es) tras lo\nprometido. Pruebas: mediana "
     f"{fmt(bb.meses_en_pruebas.median())} meses.\n\nLa barra rosada es el tiempo en pruebas:\nahí está la mayor parte de la espera.", fs=12)
save(fig, G_OUT, "D5_bess_promesa_conexion_operacion.png")

# ============================================================ D6 titulares
tt = TT.copy()
fig, ax = canvas("¿Quién cumple sus fechas?", "Atraso mediano de interconexión por titular (Kaplan-Meier); titulares con 5+ proyectos",
                 ax_rect=(0.2, 0.12, 0.5, 0.66))
yv = np.arange(len(tt))
ax.barh(yv, tt.atraso_mediano_km.clip(lower=0.15), color=[ORANGE if v >= 5 else "#ffbd00" if v >= 2 else "#80b918" for v in tt.atraso_mediano_km], height=0.62)
for i, (n, r) in enumerate(tt.iterrows()):
    ax.text(max(r.atraso_mediano_km, 0.15) + 0.2, i, f"{fmt(r.atraso_mediano_km)} m · {r.pct_a_tiempo*100:.0f}% a tiempo · {int(r.proyectos)} proy.",
            va="center", color=WHITE, fontsize=11.5)
ax.set_yticks(yv); ax.set_yticklabels(tt.index, fontsize=13); ax.invert_yaxis(); style(ax, grid="x")
ax.set_xlim(0, tt.atraso_mediano_km.max() + 7); ax.set_xlabel("Atraso mediano [meses]", color=WHITE, fontsize=14)
note(fig, 0.74, 0.74,
     "Los grandes con portafolio propio de\nconstrucción (Engie, ContourGlobal,\nAtlas) cumplen casi a tiempo.\n\n"
     "Enel y Grenergy, con muchos proyectos\ngrandes, se ubican en 5–6 meses.\n\nLos portafolios de PMGD (varias SpA)\n"
     "promedian 3–4 meses.\n\nIncluye generación y BESS.", fs=12.5)
save(fig, G_OUT, "D6_cumplimiento_por_titular.png")

# ============================================================ D7 tamaño y región
fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=NAVY)
plt.close(fig)
fig, ax = canvas("Tamaño y territorio", "Atraso mediano de interconexión (Kaplan-Meier), centrales de generación",
                 ax_rect=(0.07, 0.13, 0.36, 0.62))
tm = TM.dropna(subset=["atraso_mediano_km"])
ax.bar(range(len(tm)), tm.atraso_mediano_km, color="#ffbd00", width=0.6)
for i, (n, r) in enumerate(tm.iterrows()):
    ax.text(i, r.atraso_mediano_km + 0.2, f"{fmt(r.atraso_mediano_km)} m", ha="center", color=WHITE, fontsize=13, fontweight="bold")
    ax.text(i, -0.8, f"n={int(r.proyectos)}", ha="center", color=MUTED, fontsize=11)
ax.set_xticks(range(len(tm))); ax.set_xticklabels(tm.index, fontsize=12.5); style(ax, "Atraso mediano [meses]")
ax.set_ylim(-1.2, tm.atraso_mediano_km.max() + 2); ax.set_title("Por tamaño", color=WHITE, fontsize=16, loc="left", fontweight="bold")
ax2 = fig.add_axes([0.55, 0.13, 0.4, 0.62], facecolor=NAVY)
rg = RG.sort_values("atraso_mediano_km")
ax2.barh(range(len(rg)), rg.atraso_mediano_km, color=ORANGE, height=0.6)
for i, (n, r) in enumerate(rg.iterrows()):
    ax2.text(r.atraso_mediano_km + 0.15, i, f"{fmt(r.atraso_mediano_km)} m · {int(r.proyectos)}", va="center", color=WHITE, fontsize=11.5)
ax2.set_yticks(range(len(rg))); ax2.set_yticklabels(rg.index, fontsize=12.5); style(ax2, grid="x")
ax2.set_xlim(0, rg.atraso_mediano_km.max() + 3); ax2.set_title("Por región (8+ proyectos)", color=WHITE, fontsize=16, loc="left", fontweight="bold")
fig.text(0.05, 0.815, "Los megaproyectos (>200 MW) cumplen mejor (1 mes); el tramo 9–50 MW es el más castigado (9 meses, pocos casos). "
         "Los Lagos encabeza el atraso; Valparaíso y Biobío son las regiones más rápidas.", color=WHITE, alpha=0.85, fontsize=13)
save(fig, G_OUT, "D7_demora_por_tamano_y_region.png")

# ============================================================ D8 promesas que se mueven
fig, ax = canvas("Promesas que se mueven", "Revisiones de la fecha de interconexión mientras el proyecto está en construcción",
                 ax_rect=(0.17, 0.13, 0.54, 0.64))
gg = ORD[::-1]
rev = [X[X.grupo == g].n_cambios_cod.median() for g in gg]
pos = [X[X.grupo == g].postergacion_cod_meses.median() for g in gg]
p0 = [(X[X.grupo == g].n_cambios_cod == 0).mean() * 100 for g in gg]
yv = np.arange(len(gg))
ax.barh(yv, pos, color=[GRUPO_COL[g] for g in gg], height=0.6)
for i in range(len(gg)):
    ax.text(pos[i] + 0.2, i, f"{fmt(pos[i], 1 if pos[i] < 1 else 0)} meses corridos · {fmt(rev[i])} revisión(es) · {p0[i]:.0f}% nunca cambió",
            va="center", color=WHITE, fontsize=12.5)
ax.set_yticks(yv); ax.set_yticklabels(gg, fontsize=14); style(ax, grid="x"); ax.set_xlim(0, max(pos) + 14)
ax.set_xlabel("Postergación mediana de la fecha prometida [meses]", color=WHITE, fontsize=14, labelpad=10)
note(fig, 0.74, 0.74,
     "La térmica corre su fecha 12 meses\n(mediana), con 8 revisiones.\n\nLos PMGD solares revisan 3 veces:\n"
     "promesas cortas que se renuevan\nmes a mes.\n\nLas baterías casi no corren su\nfecha mientras construyen: el atraso\n"
     "aparece después, en pruebas.", fs=12.5)
save(fig, G_OUT, "D8_promesas_que_se_mueven.png")
