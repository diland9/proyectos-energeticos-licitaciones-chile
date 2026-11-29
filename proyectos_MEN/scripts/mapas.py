"""Mapas de almacenamiento y generación (Chile) con identidad Energy and Transport.

Uso: python mapas.py <carpeta_datos_analisis> <carpeta_geo> <logo_png> <carpeta_salida>
Ubicación: punto representativo de la comuna (cartografía BCN). Si existe db/coordenadas_manual.csv
con coordenadas exactas, la base las usa en lugar del centroide.
"""
import sys, os, math
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from PIL import Image

D, GEO, LOGO, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
for f in fm.findSystemFonts():
    if "Poppins" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Poppins"
NAVY, ORANGE, WHITE, LAND, EDGE = "#10234e", "#ff6700", "#ffffff", "#1d3466", "#3a5390"
logo = Image.open(LOGO).convert("RGBA").crop((105, 55, 380, 195))
reg = gpd.read_file(f"{GEO}/regiones.geojson")
com = gpd.read_file(f"{GEO}/comunas.geojson")
reg = reg[reg.geometry.bounds.minx > -80]
com = com[com.geometry.bounds.minx > -80]
SRC = ("Fuente: elaboración propia con datos del Ministerio de Energía (Reportes de proyectos, oct-25 a oct-26). "
       "Cartografía: Biblioteca del Congreso Nacional. Ubicación al centroide de la comuna.")

ETAPA_COL = {"Operación (desde oct-25)": "#ff00ff", "Pruebas": "#ff8af7", "Construcción": "#a05ce0",
             "Aprobado SEIA": "#3f7fd9", "Ingresado a SEIA": "#9aa6c4"}
TEC_COL = {"Solar": "#ffbd00", "Eólica": "#80b918", "Hidro": "#0070c0", "Minihidro": "#00b0f0",
           "Térmica": "#fa8672", "Geotérmica": "#c6280c", "Otras ERNC": "#bc762d", "Solar CSP": "#ff6700"}


def jitter(df, step=0.06):
    df = df.copy()
    df["x"], df["y"] = df.lon, df.lat
    for _, g in df.groupby(["lat", "lon"]):
        if len(g) < 2:
            continue
        for k, idx in enumerate(g.sort_values("mw", ascending=False).index):
            if k == 0:
                continue
            ang = k * 2.4; r = step * math.sqrt(k)
            df.loc[idx, "x"] += r * math.cos(ang); df.loc[idx, "y"] += r * math.sin(ang)
    return df


def base_panel(ax, bounds, title, choro=None):
    ax.set_facecolor(NAVY)
    if choro is not None:
        choro.plot(ax=ax, column="val", cmap=choro.attrs["cmap"], lw=0, vmin=0, vmax=choro.val.max(), zorder=1)
    else:
        reg.plot(ax=ax, color=LAND, lw=0, zorder=1)
    com.boundary.plot(ax=ax, color=EDGE, lw=0.25, alpha=0.6, zorder=2)
    reg.boundary.plot(ax=ax, color="#6f86c0", lw=0.9, zorder=3)
    x0, x1, y0, y1 = bounds
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_aspect(1 / math.cos(math.radians((y0 + y1) / 2)))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_color("#3a5390"); s.set_linewidth(1)
    if title:
        ax.set_title(title, color=WHITE, fontsize=15, fontweight="bold", loc="left", pad=8)


def bubbles(ax, df, colcol, size_k=1.6, hollow=None):
    df = df.sort_values("mw", ascending=False)
    for _, r in df.iterrows():
        s = max(18, r.mw * size_k)
        if hollow is not None and r[hollow]:
            ax.scatter(r.x, r.y, s=s, facecolors="none", edgecolors=r[colcol], linewidths=1.6, zorder=5, alpha=0.95)
        else:
            ax.scatter(r.x, r.y, s=s, color=r[colcol], edgecolors=NAVY, linewidths=0.6, zorder=6, alpha=0.88)


def reg_labels(ax, bounds, fs=9.5):
    x0, x1, y0, y1 = bounds
    for _, r in reg.iterrows():
        p = r.geometry.representative_point()
        if x0 < p.x < x1 and y0 < p.y < y1:
            n = r["name"].replace("Región de ", "").replace("Región del ", "").replace("Región ", "")
            n = {"Libertador General Bernardo O'Higgins": "O'Higgins", "Libertador Bernardo O'Higgins": "O'Higgins", "Bío-Bío": "Biobío", "Metropolitana de Santiago": "Metropolitana",
                 "Aysén del General Carlos Ibáñez del Campo": "Aysén", "Magallanes y de la Antártica Chilena": "Magallanes",
                 "La Araucanía": "Araucanía"}.get(n, n)
            ax.text(min(p.x + 0.6, x1 - 0.1), p.y, n, color=WHITE, alpha=0.45, fontsize=fs, ha="right" if p.x + 0.6 > x1 - 1.5 else "left", va="center", zorder=4,
                    style="italic", clip_on=True)


def label_top(ax, df, n, bounds, fs=10):
    x0, x1, y0, y1 = bounds
    d = df[(df.x > x0) & (df.x < x1) & (df.y > y0) & (df.y < y1)].sort_values("mw", ascending=False).head(n)
    used = []
    for _, r in d.iterrows():
        ty = r.y
        while any(abs(ty - u) < 0.42 for u in used):
            ty -= 0.42
        used.append(ty)
        nm = str(r.nombre).replace("Sistema de Almacenamiento de Energía", "SAE").replace("BESS - ", "BESS ")
        nm = nm if len(nm) < 34 else nm[:32] + "…"
        ax.annotate(f"{nm} · {r.mw:,.0f} MW".replace(",", "."), (r.x, r.y), xytext=(x0 + 0.15, ty),
                    textcoords="data", color=WHITE, fontsize=fs, va="center", ha="left", zorder=8,
                    arrowprops=dict(arrowstyle="-", color=WHITE, lw=0.6, alpha=0.6))


def frame(title, subtitle):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=NAVY)
    fig.text(0.02, 0.955, title, color=WHITE, fontsize=28, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, color=ORANGE, fontsize=15, fontweight="medium", va="top")
    lax = fig.add_axes([0.84, 0.87, 0.13, 0.1]); lax.imshow(logo); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.02, 0.022, SRC, color=WHITE, alpha=0.55, fontsize=9.5)
    fig.add_artist(Line2D([0, 1], [0.004, 0.004], color=ORANGE, lw=8, transform=fig.transFigure))
    return fig


def size_legend(fig, x, y, vals, k, fs=11):
    fig.text(x, y, "TAMAÑO = MW", color=WHITE, alpha=0.55, fontsize=fs * 0.85, fontweight="bold", va="center")
    ax = fig.add_axes([x, y - 0.16, 0.13, 0.14]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    for i, v in enumerate(vals):
        ax.scatter(0.12, 0.85 - i * 0.33, s=v * k, facecolors="none", edgecolors=WHITE, lw=1)
        ax.text(0.35, 0.85 - i * 0.33, f"{v:,} MW".replace(",", "."), color=WHITE, fontsize=fs, va="center")


def legend(fig, items, x, y, title, fs=12, step=0.036, hollow=()):
    fig.text(x, y, title.upper(), color=WHITE, alpha=0.55, fontsize=fs * 0.85, fontweight="bold", va="center")
    y -= step
    for lbl, col in items:
        if lbl in hollow:
            fig.add_artist(Line2D([x + 0.008], [y], ls="", marker="o", ms=fs * 0.95, mfc="none", mec=col, mew=1.8, transform=fig.transFigure))
        else:
            fig.add_artist(Line2D([x + 0.008], [y], ls="", marker="o", ms=fs * 0.95, mfc=col, mec="none", transform=fig.transFigure))
        fig.text(x + 0.024, y, lbl, color=WHITE, fontsize=fs, va="center")
        y -= step
    return y


def n_(v): return f"{v:,.0f}".replace(",", ".")


NORTE = (-71.2, -67.0, -25.9, -17.4)
NCHICO = (-72.0, -67.8, -33.4, -25.0)
CENTRO = (-74.2, -70.0, -41.9, -32.6)
PANELES = [(NORTE, "Norte Grande"), (NCHICO, "Atacama y Coquimbo"), (CENTRO, "Centro y Sur")]


def panels(fig, df, hollow=None, choro=None):
    axp = fig.add_axes([0.015, 0.06, 0.1, 0.76]); base_panel(axp, PAIS, "Chile", choro=choro)
    for b, _ in PANELES:
        axp.add_patch(matplotlib.patches.Rectangle((b[0], b[2]), b[1] - b[0], b[3] - b[2], fill=False, ec=ORANGE, lw=1.2, zorder=9))
    bubbles(axp, df, "col", size_k=0.1, hollow=hollow)
    for i, (b, t) in enumerate(PANELES):
        ax = fig.add_axes([0.125 + i * 0.215, 0.06, 0.205, 0.76]); base_panel(ax, b, t)
        reg_labels(ax, b); bubbles(ax, df, "col", size_k=1.3, hollow=hollow)
PAIS = (-76.0, -66.0, -56.2, -17.3)

# ======================= MAPA 1: almacenamiento =======================
A = pd.read_csv(f"{D}/alm_foto_actual.csv").dropna(subset=["lat"])
A = jitter(A)
A["col"] = A.etapa.map(ETAPA_COL)
rt = A.groupby("region").mw.sum()
key = {"Arica y Parinacota": "15", "Tarapacá": "01", "Antofagasta": "02", "Atacama": "03", "Coquimbo": "04", "Valparaíso": "05",
       "Metropolitana": "13", "O'Higgins": "06", "Maule": "07", "Ñuble": "16", "Biobío": "08", "Araucanía": "09",
       "Los Ríos": "14", "Los Lagos": "10", "Aysén": "11", "Magallanes": "12"}
ch = reg.copy(); ch["val"] = ch.code.map({key[k]: v for k, v in rt.items() if k in key}).fillna(0)
from matplotlib.colors import LinearSegmentedColormap
ch.attrs["cmap"] = LinearSegmentedColormap.from_list("e", [LAND, "#5b2a86", "#b02fb5"])

fig = frame("Mapa del almacenamiento en Chile · octubre 2026",
            "Sistemas de almacenamiento por etapa. Burbuja = proyecto (MW). Color de región = MW totales en cartera")
panels(fig, A, choro=ch)
yl = legend(fig, [(k, v) for k, v in ETAPA_COL.items()], 0.785, 0.8, "Etapa")
size_legend(fig, 0.785, yl - 0.02, [50, 200, 450], 1.3)
fis = A[A.etapa.isin(["Operación (desde oct-25)", "Pruebas", "Construcción"])]
tot = A.groupby("etapa").mw.sum()
txt = (f"Operación (nuevos desde oct-25): {n_(tot.get('Operación (desde oct-25)', 0))} MW\n"
       f"Pruebas: {n_(tot.get('Pruebas', 0))} MW\nConstrucción: {n_(tot.get('Construcción', 0))} MW\n"
       f"Aprobado SEIA: {n_(tot.get('Aprobado SEIA', 0))} MW\nIngresado SEIA: {n_(tot.get('Ingresado a SEIA', 0))} MW\n\n"
       "Mejillones, María Elena, Taltal\ny Pozo Almonte son los polos BESS.\n"
       "Atacama concentra lo que viene\n(incluye bombeo de 450 MW / 3.600 MWh).")
fig.text(0.785, yl - 0.21, txt, color=WHITE, fontsize=11.5, va="top", linespacing=1.5, alpha=0.9)
fig.savefig(f"{OUT}/M1_mapa_almacenamiento.png", facecolor=NAVY, dpi=150); plt.close(fig); print("ok M1")

# ======================= MAPA 2: generación en desarrollo =======================
G = pd.read_csv(f"{D}/gen_foto_actual.csv").dropna(subset=["lat"])
G = G[G.etapa.isin(["Pruebas", "Construcción", "Aprobado SEIA", "Operación (desde oct-25)"])]
G["tec"] = G.tecnologia.replace({"Minihidro": "Hidro"})
G = jitter(G); G["col"] = G.tec.map(TEC_COL).fillna("#bc762d"); G["hueco"] = G.etapa == "Aprobado SEIA"
fig = frame("Mapa de la generación en desarrollo · octubre 2026",
            "Centrales nuevas por tecnología. Relleno = en operación desde oct-25, pruebas o construcción. Anillo = aprobada en SEIA")
panels(fig, G, hollow="hueco")
tecs = [t for t in TEC_COL if t in set(G.tec)]
yl = legend(fig, [(t, TEC_COL[t]) for t in tecs], 0.785, 0.8, "Tecnología")
yl = legend(fig, [("En obra / pruebas / nueva", WHITE), ("Aprobada SEIA", WHITE)], 0.785, yl - 0.01, "Etapa", hollow=("Aprobada SEIA",))
size_legend(fig, 0.785, yl - 0.02, [10, 100, 300], 1.3)
g2 = G.groupby(["etapa"]).mw.sum()
txt = (f"Pruebas: {n_(g2.get('Pruebas', 0))} MW\nConstrucción: {n_(g2.get('Construcción', 0))} MW\n"
       f"Aprobado SEIA (desde oct-25): {n_(g2.get('Aprobado SEIA', 0))} MW\n\n"
       "El centro-sur concentra PMGD solares\n(≤ 9 MW) y la eólica de Biobío-Ñuble;\n"
       "el norte, los grandes solares híbridos.")
fig.text(0.785, yl - 0.21, txt, color=WHITE, fontsize=11.5, va="top", linespacing=1.5, alpha=0.9)
fig.savefig(f"{OUT}/M2_mapa_generacion.png", facecolor=NAVY, dpi=150); plt.close(fig); print("ok M2")
