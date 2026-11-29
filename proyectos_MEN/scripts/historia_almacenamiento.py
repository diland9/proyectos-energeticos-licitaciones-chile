"""Historia del almacenamiento (ene-24 en adelante), proyecciones del Ministerio por reporte y
comparación proyectado vs real. Lee los CSV que deja digitalizar_historia.py.

Uso: python historia_almacenamiento.py <carpeta_hist> <kpis_mensuales.csv> <logo_png> <carpeta_salida>
"""
import sys, os, glob, re
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from PIL import Image

H, KP, LOGO, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
for f in fm.findSystemFonts():
    if "Poppins" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Poppins"
NAVY, ORANGE, WHITE, GRID, MUTED = "#10234e", "#ff6700", "#ffffff", "#2a3d6b", "#9aa6c4"
C_OP, C_PR = "#ff00ff", "#ff8af7"
MES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]
logo = Image.open(LOGO).convert("RGBA").crop((105, 55, 380, 195))
SRC = ("Fuente: elaboración propia con datos del Ministerio de Energía (Reportes de proyectos en construcción e inversión, "
       "ene-21 a oct-26; gráficos digitalizados), CEN y CNE.")


def ml(p): p = pd.Period(p, "M"); return f"{MES_ES[p.month - 1]}-{str(p.year)[2:]}"
def fmt(v): return f"{v:,.0f}".replace(",", ".")
def ts(p): return pd.Period(p, "M").to_timestamp()


def canvas(title, subtitle, size=(19.2, 10.8), ax_rect=(0.07, 0.13, 0.66, 0.64), tfs=30):
    fig = plt.figure(figsize=size, dpi=100, facecolor=NAVY)
    fig.text(0.05, 0.93 if size[0] > size[1] else 0.95, title, color=WHITE, fontsize=tfs, fontweight="bold", va="top",
             linespacing=1.15)
    if subtitle:
        fig.text(0.05, 0.855 if size[0] > size[1] else 0.80, subtitle, color=ORANGE, fontsize=16 if size[0] > size[1] else 14,
                 va="top", wrap=True)
    lax = fig.add_axes([0.83, 0.86, 0.14, 0.11] if size[0] > size[1] else [0.74, 0.90, 0.22, 0.08])
    lax.imshow(logo); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.05, 0.03, SRC, color=WHITE, alpha=0.55, fontsize=10 if size[0] > size[1] else 8.5, wrap=True)
    fig.add_artist(Line2D([0, 1], [0.004, 0.004], color=ORANGE, lw=8, transform=fig.transFigure))
    ax = fig.add_axes(ax_rect, facecolor=NAVY)
    return fig, ax


def style(ax, ylabel=None):
    ax.tick_params(colors=WHITE, labelsize=13, length=0, pad=6)
    for s in ax.spines.values(): s.set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    if ylabel: ax.set_ylabel(ylabel, color=WHITE, fontsize=14, labelpad=10)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))


def xmonths(ax, ini, fin, every=3):
    ps = pd.period_range(ini, fin, freq="M")
    sel = [p for p in ps if (p.month - 1) % every == 0]
    ax.set_xticks([ts(p) for p in sel]); ax.set_xticklabels([ml(p) for p in sel])
    ax.set_xlim(ts(ini) - pd.Timedelta(days=10), ts(fin) + pd.Timedelta(days=10))


def leg(fig, items, x, y, fs=13, step=0.045):
    for lbl, col, kind in items:
        if kind == "o":
            fig.add_artist(Line2D([x + 0.008], [y], ls="", marker="o", ms=fs * 0.95, mfc=col, mec="none", transform=fig.transFigure))
        else:
            fig.add_artist(Line2D([x, x + 0.022], [y, y], color=col, lw=3, ls=kind, transform=fig.transFigure))
        fig.text(x + 0.03, y, lbl, color=WHITE, fontsize=fs, va="center")
        y -= step
    return y


def note(fig, x, y, t, fs=13, col=WHITE, a=0.85):
    fig.text(x, y, t, color=col, alpha=a, fontsize=fs, va="top", linespacing=1.45)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), facecolor=NAVY, dpi=150); plt.close(fig); print("ok", name)


# ------------------------------------------------------------------ datos
V = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{H}/h_*.csv"))])
V["reporte"] = V.reporte.astype(str)
# oct/nov-25 usan otro formato de gráfico (proyección en el mismo color): lectura visual de la proyección
MAN = [("2025-10", "2025-11", 1600), ("2025-10", "2025-12", 1870), ("2025-10", "2026-01", 2150),
       ("2025-11", "2025-12", 1900), ("2025-11", "2026-01", 2170),
       ("2025-12", "2026-01", 2060), ("2025-12", "2026-02", 2650)]
V = V[~((V.reporte.isin(["2025-10", "2025-11"])) | ((V.reporte == "2025-12") & (V.tipo == "proyeccion")))]
V = pd.concat([V, pd.DataFrame([dict(reporte=r, mes=m, tipo="proyeccion", operacion_mw=v) for r, m, v in MAN])])
ULT = V.reporte.max()
real = V[(V.reporte == ULT) & (V.tipo == "historico")][["mes", "operacion_mw", "operacion_mas_pruebas_mw"]].copy()
real["pruebas_mw"] = real.operacion_mas_pruebas_mw - real.operacion_mw
real = real.set_index("mes")
# último mes: valores oficiales del reporte (texto operación; tabla de pruebas, consistente con la base por proyecto)
real.loc[ULT, ["operacion_mw", "pruebas_mw"]] = [3880, 2887]
real.loc[ULT, "operacion_mas_pruebas_mw"] = 3880 + 2887
K = pd.read_csv(KP); K["rep"] = K.mes.str[:7]
txt = K.set_index("rep")[["alm_operativo_mw", "alm_pruebas_mw_texto"]]
# proyecciones por reporte (incluye el último punto histórico como ancla)
proj = {}
for r, g in V.groupby("reporte"):
    p = g[g.tipo == "proyeccion"].set_index("mes").operacion_mw.dropna()
    if len(p) and r in real.index:
        proj[r] = pd.concat([pd.Series({r: real.loc[r, "operacion_mw"]}), p]).sort_index()

# atraso: mes en que lo real alcanza cada valor proyectado
def mes_alcanza(v):
    s = real.operacion_mw
    hit = s[s >= v - 15]
    return pd.Period(hit.index[0], "M") if len(hit) else None

filas = []
for r, s in proj.items():
    for m, v in s.items():
        if m <= r or pd.Period(m, "M") > pd.Period(ULT, "M"):
            continue
        a = mes_alcanza(v)
        filas.append(dict(reporte=r, mes_proyectado=m, mw_proyectado=round(v), mw_real=real.loc[m, "operacion_mw"],
                          mes_real_alcanza=str(a) if a else None,
                          atraso_meses=(a - pd.Period(m, "M")).n if a else np.nan))
ATR = pd.DataFrame(filas)
ATR["brecha_mw"] = ATR.mw_real - ATR.mw_proyectado
ATR["cumplimiento_pct"] = (ATR.mw_real / ATR.mw_proyectado * 100).round(0)

# fecha de 6.000 MW: dicha en el texto vs implícita en la curva proyectada
TXT6000 = {"2025-10": "2027-06", "2025-11": "2026-12", "2025-12": "2026-12", "2026-01": "2027-02", "2026-02": "2027-02",
           "2026-03": "2027-01", "2026-04": "2026-12", "2026-05": "2026-12", "2026-06": "2026-12",
           "2026-07": "2027-02", "2026-08": "2027-02", "2026-09": "2027-02", "2026-10": "2027-02"}
TXT_LBL = {"2025-10": "mediados de 2027", "2025-11": "fines de 2026", "2025-12": "fines de 2026",
           "2026-01": "principios de 2027", "2026-02": "principios de 2027", "2026-03": "fines 2026 / inicios 2027",
           "2026-04": "fines de 2026", "2026-05": "fines de 2026", "2026-06": "fines de 2026",
           "2026-07": "principios de 2027", "2026-08": "principios de 2027", "2026-09": "principios de 2027",
           "2026-10": "principios de 2027"}
imp = {}
for r, s in proj.items():
    hit = s[s >= 6000]
    imp[r] = hit.index[0] if len(hit) else None
M6 = pd.DataFrame([dict(reporte=r, fecha_texto_aprox=TXT6000[r], texto=TXT_LBL[r], fecha_curva=imp.get(r)) for r in TXT6000])

# capacidad total: proyección a 3 meses vs real
K["mes_p"] = pd.PeriodIndex(K.rep, freq="M")
cap = K.set_index("mes_p").cap_total_mw
CP = []
for _, row in K.dropna(subset=["proyeccion_cap_mw"]).iterrows():
    mm = re.match(r"([a-záéíóú]+)\s+(?:de\s+)?(\d{4})", str(row.proyeccion_mes).lower())
    if not mm:
        continue
    MESN = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}
    tgt = pd.Period(year=int(mm.group(2)), month=MESN[mm.group(1)[:3]], freq="M")
    CP.append(dict(reporte=row.rep, mes_objetivo=str(tgt), cap_base=row.cap_total_mw, cap_proyectada=row.proyeccion_cap_mw,
                   cap_real=cap.get(tgt, np.nan)))
CP = pd.DataFrame(CP)
CP["incremento_proyectado"] = CP.cap_proyectada - CP.cap_base
CP["incremento_real"] = CP.cap_real - CP.cap_base
CP["realizado_pct"] = (CP.incremento_real / CP.incremento_proyectado * 100).round(0)

os.makedirs(f"{OUT}/datos", exist_ok=True)
real.reset_index().to_csv(f"{OUT}/datos/historia_real_almacenamiento.csv", index=False)
V.sort_values(["reporte", "mes"]).to_csv(f"{OUT}/datos/proyecciones_por_reporte.csv", index=False)
ATR.to_csv(f"{OUT}/datos/proyectado_vs_real_atraso.csv", index=False)
M6.to_csv(f"{OUT}/datos/meta_6000_fecha_movil.csv", index=False)
CP.to_csv(f"{OUT}/datos/capacidad_total_proyeccion_vs_real.csv", index=False)
print(ATR.groupby("reporte")[["atraso_meses", "cumplimiento_pct"]].agg(["mean", "max"]).round(1))
print(M6); print(CP)

# ------------------------------------------------------------------ H1 historia real
def h1(size, name, rect, tfs=30):
    fig, ax = canvas("Almacenamiento en Chile:\nde 261 a 3.880 MW en 33 meses" if size[0] <= size[1] else
                     "Almacenamiento en Chile: de 261 a 3.880 MW en 33 meses",
                     "Capacidad operativa y en pruebas, ene-24 a oct-26", size, rect, tfs)
    x = [ts(m) for m in real.index]
    ax.stackplot(x, real.operacion_mw, real.pruebas_mw, colors=[C_OP, C_PR], alpha=0.95, lw=0)
    ax.axhline(2000, color=ORANGE, lw=1.4, ls="--"); ax.axhline(6000, color=ORANGE, lw=1.4, ls="--")
    ax.text(x[0], 2060, "Meta 2.000 MW", color=ORANGE, fontsize=12, fontweight="bold", va="bottom")
    ax.text(x[0], 6060, "Meta 6.000 MW", color=ORANGE, fontsize=12, fontweight="bold", va="bottom")
    ax.annotate("31-mar-26\nmeta 2.000 MW\ncumplida", xy=(ts("2026-03"), 2087), xytext=(ts("2025-04"), 3300),
                color=WHITE, fontsize=12, fontweight="semibold", ha="center",
                arrowprops=dict(arrowstyle="-", color=WHITE, lw=1))
    for m in ["2024-01", "2025-01", "2026-01", "2026-10"]:
        v = real.loc[m, "operacion_mw"]
        ax.plot(ts(m), v, "o", color=WHITE, ms=7, zorder=5)
        ax.text(ts(m), v + 140, fmt(v), color=WHITE, fontsize=13, fontweight="bold", ha="center" if m != "2026-10" else "right")
    t = real.loc["2026-10"]
    ax.text(ts("2026-10"), t.operacion_mas_pruebas_mw + 140, f"{fmt(t.operacion_mas_pruebas_mw)}\nop. + pruebas",
            color=C_PR, fontsize=12, fontweight="bold", ha="right")
    style(ax, "Potencia [MW]"); ax.set_ylim(0, 7200); xmonths(ax, "2024-01", "2026-10", 3 if size[0] > size[1] else 6)
    return fig, ax


fig, ax = h1((19.2, 10.8), "H1", (0.07, 0.13, 0.66, 0.64))
y = leg(fig, [("Operación", C_OP, "o"), ("En pruebas", C_PR, "o")], 0.76, 0.74)
note(fig, 0.76, y - 0.02,
     "Operación creció ~15 veces desde\nene-24 (261 MW). El salto fuerte\nes 2026: +2.285 MW en 10 meses,\n"
     "casi el doble de lo que sumaron\n2024 y 2025 (+1.334 MW).\n\nEn pruebas pasó de ~340 MW\n(ene-24) a 2.887 MW: mucho proyecto\n"
     "conectado esperando operación\ncomercial.", fs=13)
save(fig, "H1_historia_real_almacenamiento_16x9.png")
fig, ax = h1((10.8, 10.8), "H1", (0.11, 0.2, 0.84, 0.56), 26)
leg(fig, [("Operación", C_OP, "o")], 0.11, 0.12); leg(fig, [("En pruebas", C_PR, "o")], 0.32, 0.12)
save(fig, "H1_historia_real_almacenamiento_1x1.png")

# ------------------------------------------------------------------ H2 proyectado vs real
SEL = ["2025-10", "2025-12", "2026-04", "2026-06", "2026-08", "2026-10"]
PAL = ["#7f8fb0", "#9aa6c4", "#3f7fd9", "#6c5fc7", "#a05ce0", ORANGE]


def h2(size, rect, tfs=30, legx=0.76, legy=0.74, sq=False):
    fig, ax = canvas("Lo que se prometió vs lo que llegó" if not sq else "Lo que se prometió\nvs lo que llegó",
                     "Almacenamiento en operación: proyección de cada reporte del Ministerio vs real", size, rect, tfs)
    x = [ts(m) for m in real.index if m >= "2025-06"]
    ax.plot(x, real.loc[real.index >= "2025-06", "operacion_mw"], color=C_OP, lw=4.5, zorder=6)
    ax.fill_between(x, 0, real.loc[real.index >= "2025-06", "operacion_mw"], color=C_OP, alpha=0.10, lw=0)
    for r, c in zip(SEL, PAL):
        s = proj[r]
        ax.plot([ts(m) for m in s.index], s.values, color=c, lw=2.4, ls="--", zorder=4)
        ax.plot(ts(r), s.iloc[0], "o", color=c, ms=8, zorder=7)
        e = s.index[-1]
        ax.text(ts(e) + pd.Timedelta(days=8), s.iloc[-1], ml(r), color=c, fontsize=12, fontweight="bold", va="center")
    ax.axhline(6000, color=ORANGE, lw=1.3, ls=":"); ax.text(ts("2025-06"), 6080, "Meta 6.000 MW", color=ORANGE, fontsize=12, fontweight="bold")
    ax.axhline(2000, color=ORANGE, lw=1.3, ls=":"); ax.text(ts("2025-06"), 2080, "Meta 2.000 MW", color=ORANGE, fontsize=12, fontweight="bold")
    # brecha abril-26 → oct-26
    pa, re_ = proj["2026-04"].loc["2026-10"], real.loc["2026-10", "operacion_mw"]
    ax.annotate("", xy=(ts("2026-10"), re_ + 40), xytext=(ts("2026-10"), pa - 40),
                arrowprops=dict(arrowstyle="<->", color=WHITE, lw=1.6))
    ax.text(ts("2025-09"), 4900, f"Oct-26: −{fmt(pa - re_)} MW\nvs lo proyectado\nen abr-26",
            color=WHITE, fontsize=12.5, fontweight="bold", ha="left", va="center",
            bbox=dict(boxstyle="round,pad=0.4", fc=NAVY, ec=WHITE, lw=0.8), zorder=8)
    style(ax, "Potencia en operación [MW]"); ax.set_ylim(0, 7400); xmonths(ax, "2025-06", "2027-03", 3)
    return fig


fig = h2((19.2, 10.8), (0.07, 0.13, 0.64, 0.64))
y = leg(fig, [("Operación real", C_OP, "-")] + [(f"Proyección {ml(r)}", c, "--") for r, c in zip(SEL, PAL)], 0.76, 0.76, step=0.04)
a4 = ATR[ATR.reporte == "2026-04"]
note(fig, 0.76, y - 0.02,
     "Cada reporte dibuja una curva que\ncrece más rápido que la realidad.\nLa de abr-26 ponía 5.814 MW\nen oct-26: "
     "llegaron 3.880 (67%).\n\nLas proyecciones a 3-6 meses\nvan llegando con 2 a 4 meses\nde atraso.", fs=12.5)
save(fig, "H2_proyectado_vs_real_16x9.png")
fig = h2((10.8, 10.8), (0.11, 0.2, 0.80, 0.56), 26, sq=True)
xx = 0.08
for i, (r, c) in enumerate(zip(["real"] + SEL, [C_OP] + PAL)):
    lx = 0.08 + (i % 4) * 0.23; ly = 0.115 - (i // 4) * 0.04
    fig.add_artist(Line2D([lx, lx + 0.03], [ly, ly], color=c, lw=3, ls="-" if r == "real" else "--", transform=fig.transFigure))
    fig.text(lx + 0.04, ly, "Real" if r == "real" else f"Proy. {ml(r)}", color=WHITE, fontsize=12, va="center")
save(fig, "H2_proyectado_vs_real_1x1.png")

# ------------------------------------------------------------------ H3 almacenamiento: incremento prometido vs real
B = []
for r, sp in proj.items():
    fut = [m for m in sp.index if m > r and m <= ULT]
    if not fut: continue
    tgt = [m for m in fut if (pd.Period(m, "M") - pd.Period(r, "M")).n <= 3][-1]
    base = real.loc[r, "operacion_mw"]
    B.append(dict(reporte=r, mes_objetivo=tgt, h=(pd.Period(tgt, "M") - pd.Period(r, "M")).n, base=base,
                  inc_proy=sp.loc[tgt] - base, inc_real=real.loc[tgt, "operacion_mw"] - base))
B = pd.DataFrame(B); B["pct"] = (B.inc_real / B.inc_proy * 100).round(0)
B.to_csv(f"{OUT}/datos/almacenamiento_incremento_proyectado_vs_real.csv", index=False)
print(B)
tot3 = B.inc_real.sum() / B.inc_proy.sum() * 100
fig, ax = canvas("Baterías: de lo prometido a 3 meses, solo llega un tercio",
                 "MW que el reporte proyectaba sumar a operación vs MW que realmente se sumaron", ax_rect=(0.07, 0.13, 0.64, 0.64))
i_ = np.arange(len(B)); w = 0.38
ax.bar(i_ - w / 2, B.inc_proy, w, color=MUTED); ax.bar(i_ + w / 2, B.inc_real, w, color=C_OP)
for k, r in enumerate(B.itertuples()):
    ax.text(k - w / 2, r.inc_proy + 25, fmt(r.inc_proy), ha="center", color=WHITE, fontsize=11.5)
    ax.text(k + w / 2, r.inc_real + 25, fmt(r.inc_real), ha="center", color=C_OP, fontsize=11.5, fontweight="bold")
    ax.text(k, -170, f"{r.pct:.0f}%", ha="center", color=WHITE, fontsize=13, fontweight="bold")
ax.set_xticks(i_); ax.set_xticklabels([f"{ml(a)}\na {ml(b)}" for a, b in zip(B.reporte, B.mes_objetivo)], fontsize=12)
style(ax, "MW sumados a operación"); ax.set_ylim(-280, B.inc_proy.max() * 1.15); ax.axhline(0, color=WHITE, lw=0.8, alpha=0.4)
y = leg(fig, [("Proyectado por el reporte", MUTED, "o"), ("Real", C_OP, "o")], 0.75, 0.74, fs=12.5)
med = ATR.atraso_meses.median()
note(fig, 0.75, y - 0.02,
     f"Se materializó el {tot3:.0f}% de lo\nproyectado (suma de ventanas).\n\nLos valores que sí se alcanzaron\n"
     f"llegaron con {med:.0f} meses de atraso\n(mediana; rango 1 a 5).\n\nEl sesgo optimista se repite en\ntodos los "
     "reportes: no se corrige\ncon la experiencia.\n\n% bajo cada par = realizado.\nVentana de hasta 3 meses.", fs=12.5)
save(fig, "H3_almacenamiento_prometido_vs_real.png")

# ------------------------------------------------------------------ H4 meta móvil 6.000 MW
fig, ax = canvas("La meta de 6.000 MW es un blanco móvil",
                 "Fecha en que cada reporte dice que se alcanzarán 6.000 MW (texto) y lo que implica su propia curva",
                 ax_rect=(0.09, 0.13, 0.62, 0.64))
xr = [ts(r) for r in M6.reporte]
yt = [ts(f) for f in M6.fecha_texto_aprox]
ax.plot(xr, yt, color=ORANGE, lw=3, marker="o", ms=9, zorder=5)
for xi, yi, lb in zip(xr, yt, M6.texto):
    pass
ci = [(ts(r), ts(f)) for r, f in zip(M6.reporte, M6.fecha_curva) if pd.notna(f)]
ax.plot([a for a, _ in ci], [b for _, b in ci], color=C_PR, lw=0, marker="D", ms=9, zorder=6)
ax.axhspan(ts("2026-11"), ts("2027-03"), color=WHITE, alpha=0.04)
ax.set_xticks([ts(r) for r in M6.reporte]); ax.set_xticklabels([ml(r) for r in M6.reporte], rotation=0)
yl = pd.period_range("2026-10", "2027-07", freq="M")
ax.set_yticks([ts(p) for p in yl if p.month in (1, 3, 5, 7, 9, 11)]); ax.set_yticklabels([ml(p) for p in yl if p.month in (1, 3, 5, 7, 9, 11)])
style(ax); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: ml(pd.Timestamp(matplotlib.dates.num2date(v)).strftime("%Y-%m"))))
ax.set_ylim(ts("2026-09"), ts("2027-08"))
ax.set_ylabel("Fecha prometida para 6.000 MW", color=WHITE, fontsize=14, labelpad=10)
ax.set_xlabel("Reporte", color=WHITE, fontsize=14, labelpad=10)
y = leg(fig, [("Texto del reporte (aprox.)", ORANGE, "o"), ("Cruce en la curva proyectada", C_PR, "o")], 0.75, 0.74, fs=12.5)
note(fig, 0.75, y - 0.02,
     "En 12 meses la fecha se movió\nde \"mediados de 2027\" a \"fines\nde 2026\" y de vuelta a \"principios\nde 2027\".\n\n"
     "La propia curva del Ministerio\ncruzaba 6.000 MW en nov-26\n(reporte abr-26); en el de oct-26\nya cruza en feb-27.\n\n"
     "A oct-26 hay 3.880 MW operando:\nfaltan 2.120 MW en ~4 meses.", fs=12.5)
save(fig, "H4_meta_6000_blanco_movil.png")

# ------------------------------------------------------------------ H5 capacidad total: prometido vs real (todas las ventanas)
cp = CP.dropna(subset=["cap_real"]).copy()
cp["afectada_por_retiros"] = cp.incremento_real < 0
ok_ = cp[~cp.afectada_por_retiros]
tot = ok_.incremento_real.sum() / ok_.incremento_proyectado.sum() * 100
fig, ax = canvas(f"Capacidad del sistema: llega {tot:.0f}% de lo anunciado a 3 meses",
                 "% del aumento de capacidad instalada proyectado por cada reporte que efectivamente se concretó 3 meses después",
                 ax_rect=(0.07, 0.13, 0.66, 0.64))
x = np.arange(len(cp))
cols = [MUTED if a else (ORANGE if v < 50 else "#80b918") for a, v in zip(cp.afectada_por_retiros, cp.realizado_pct)]
ax.bar(x, cp.realizado_pct.clip(lower=0), color=cols, width=0.72)
for k, r in enumerate(cp.itertuples()):
    if r.afectada_por_retiros:
        ax.text(k, 3, "cap. bajó", rotation=90, color=WHITE, fontsize=9, ha="center", va="bottom", alpha=0.8)
ax.axhline(tot, color=WHITE, lw=1.5, ls="--"); ax.text(len(cp) - 0.5, tot + 2, f"promedio {tot:.0f}%", color=WHITE, ha="right", fontsize=12, fontweight="bold")
ax.axhline(100, color=MUTED, lw=1, ls=":"); ax.text(-0.4, 102, "100% = se cumplió lo anunciado", color=MUTED, fontsize=11)
ax.set_xticks(x[::3]); ax.set_xticklabels([ml(r) for r in cp.reporte.iloc[::3]], fontsize=11.5)
style(ax, "% realizado"); ax.set_ylim(0, 112); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.set_xlabel("Mes del reporte que hizo la proyección", color=WHITE, fontsize=14, labelpad=8)
y = leg(fig, [("≥50% realizado", "#80b918", "o"), ("<50% realizado", ORANGE, "o"), ("Capacidad informada bajó", MUTED, "o")], 0.76, 0.74, fs=12.5)
mejor = ok_.realizado_pct.max(); peor = ok_.realizado_pct.min()
note(fig, 0.76, y - 0.02,
     f"{len(cp)} ventanas de 3 meses (dic-22 a\njul-26). En solo {int((ok_.realizado_pct>=60).sum())} se concretó 60% o más;\n"
     f"rango {peor:.0f}%–{mejor:.0f}%.\n\nEl sesgo es sistemático: el reporte\nsuma todo lo que está en pruebas y lo\n"
     "que dice entrar en 3 meses, y los\nCOD se postergan.\n\nGris: ventanas de 2024 en que la\ncapacidad total informada bajó\n"
     "(retiros o ajustes); fuera del promedio.", fs=12.5)
save(fig, "H5_capacidad_total_prometido_vs_real.png")
cp.to_csv(f"{OUT}/datos/capacidad_total_proyeccion_vs_real.csv", index=False)
