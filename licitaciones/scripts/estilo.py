"""Identidad gráfica Energy and Transport (fondo navy, naranjo, Poppins) para todos los gráficos."""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from PIL import Image

for f in fm.findSystemFonts():
    if "Poppins" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Poppins"
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

NAVY, ORANGE, WHITE, GRID, MUTED = "#10234e", "#ff6700", "#ffffff", "#2a3d6b", "#9aa6c4"
GRUPO_COL = {"BESS": "#ff00ff", "Solar >9 MW": "#ffbd00", "Solar PMGD (≤9 MW)": "#ffe08a", "Eólica": "#80b918",
             "Hidro / minihidro": "#0070c0", "Térmica": "#fa8672", "Otras": "#bc762d"}
MES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]
SRC = ("Fuente: elaboración propia con datos del Ministerio de Energía (70 Reportes de proyectos en construcción e inversión, "
       "ene-21 a oct-26), CEN y CNE.")
_LOGO = None


def logo(path=None):
    global _LOGO
    if _LOGO is None:
        p = path or os.environ.get("ET_LOGO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "paleta_logo_ET.png"))
        _LOGO = Image.open(p).convert("RGBA").crop((105, 55, 380, 195))
    return _LOGO


def ml(p):
    p = pd.Period(p, "M"); return f"{MES_ES[p.month - 1]}-{str(p.year)[2:]}"


def fmt(v, d=0):
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def canvas(title, subtitle, size=(19.2, 10.8), ax_rect=(0.07, 0.13, 0.64, 0.64), tfs=30, src=SRC):
    fig = plt.figure(figsize=size, dpi=100, facecolor=NAVY)
    fig.text(0.05, 0.93, title, color=WHITE, fontsize=tfs, fontweight="bold", va="top")
    if subtitle:
        fig.text(0.05, 0.855, subtitle, color=ORANGE, fontsize=16, va="top")
    lax = fig.add_axes([0.83, 0.86, 0.14, 0.11]); lax.imshow(logo()); lax.axis("off"); lax.set_anchor("E")
    fig.text(0.05, 0.03, src, color=WHITE, alpha=0.55, fontsize=10)
    fig.add_artist(Line2D([0, 1], [0.004, 0.004], color=ORANGE, lw=8, transform=fig.transFigure))
    ax = fig.add_axes(ax_rect, facecolor=NAVY) if ax_rect else None
    return fig, ax


def style(ax, ylabel=None, grid="y", fmt_y=True):
    ax.tick_params(colors=WHITE, labelsize=13, length=0, pad=6)
    for s in ax.spines.values():
        s.set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.8); ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, color=WHITE, fontsize=14, labelpad=10)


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


def save(fig, out, name):
    os.makedirs(out, exist_ok=True)
    fig.savefig(os.path.join(out, name), facecolor=NAVY, dpi=150); plt.close(fig); print("ok", name)
