"""Digitaliza el gráfico "Capacidad instalada de almacenamiento desde enero 2024" de un reporte mensual
del Ministerio de Energía (operación + pruebas), incluida la proyección dibujada a la derecha de la
línea vertical (mes del reporte).

Uso: python digitalizar_historia.py <pdf> <mes_reporte YYYY-MM> <salida.csv>

Calibración
- Eje Y: regresión lineal sobre las etiquetas numéricas del propio gráfico (texto del PDF).
- Eje X: primer pixel coloreado = ene-24; meses equiespaciados. El paso se obtiene de las etiquetas
  de mes cuando son texto (formato oct/nov-25) o de la línea vertical del mes del reporte (formato
  dic-25 en adelante, línea punteada negra).
Precisión típica ±1-2 px (≈ ±10-25 MW según la escala). Validar contra los valores del texto.
"""
import sys, re, subprocess, os, tempfile
import numpy as np, pandas as pd, pdfplumber
from PIL import Image

pdf, mes_rep, out = sys.argv[1:4]
DPI = 400; K = DPI / 72
m0 = pd.Period("2024-01", freq="M"); mr = pd.Period(mes_rep, freq="M")

with pdfplumber.open(pdf) as P:
    pno = next(i for i, pg in enumerate(P.pages)
               if "almacenamiento" in (pg.extract_text() or "").lower() and "2024" in (pg.extract_text() or "")
               and "Estado de avance" in (pg.extract_text() or ""))
    pg = P.pages[pno]; W = pg.width
    words = pg.extract_words(); chars = pg.chars

lab = [w for w in words if w["x0"] < W * 0.2 and re.fullmatch(r"[\d.]+|-", w["text"]) and 150 < w["top"] < 380]
zero = [w for w in lab if w["text"] == "-"]
if zero:
    lab = [w for w in lab if w["top"] <= zero[0]["top"] + 1 and w["x1"] <= zero[0]["x1"] + 2]
else:
    lab = [w for w in lab if w["text"] != "-" and len(w["text"]) >= 3]
xmin_lab = min(w["x0"] for w in lab)
lab = [w for w in lab if w["x0"] < xmin_lab + 20]
ys = [((w["top"] + w["bottom"]) / 2, 0 if w["text"] == "-" else float(w["text"].replace(".", ""))) for w in lab]
ys = [(y, v) for y, v in ys if v <= 20000]
A = np.polyfit([y for y, _ in ys], [v for _, v in ys], 1)
y_top_pt = min(y for y, _ in ys); y_zero_pt = max(y for y, _ in ys)
xl = max(w["x1"] for w in lab)

d = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-f", str(pno + 1), "-l", str(pno + 1), "-r", str(DPI), "-png", pdf, f"{d}/p"], check=True)
im = np.array(Image.open(f"{d}/" + os.listdir(d)[0]).convert("RGB")).astype(int)
X0, X1 = int(xl * K), int(W * 0.5 * K)
Y0, Y1 = int((y_top_pt - 8) * K), int((y_zero_pt + 3) * K)
reg = im[Y0:Y1, X0:X1]
def mk(c, t): return np.abs(reg - np.array(c)).sum(axis=2) < t
blue, red = mk((79, 129, 189), 45), mk((192, 80, 77), 45)
lblue, lred = mk((167, 192, 222), 40), mk((223, 167, 166), 40)
linea = mk((192, 0, 0), 70)
for r_ in np.where((red | linea).sum(axis=1) > 0.6 * reg.shape[1])[0]:
    red[max(0, r_ - 2):r_ + 3, :] = False

colored = blue | red | lblue | lred
xa = np.where(blue.any(axis=0))[0].min()

lbl = [c for c in chars if y_zero_pt + 2 < c["top"] < y_zero_pt + 40 and xl - 10 < c["x0"] < W * 0.5
       and c["text"].strip()]
from collections import Counter
cnt = Counter(round(c["x0"], 1) for c in lbl)
x0s = sorted(x for x, n in cnt.items() if n >= 2)   # texto rotado: varios caracteres comparten x0
if len(x0s) >= 10 and np.std(np.diff(x0s)) < 0.5:                       # etiquetas de mes como texto (oct/nov-25)
    sp = np.median(np.diff(x0s))
    step = sp * K
    n_meses = int(round((np.where(colored.any(axis=0))[0].max() - xa) / step)) + 1
else:                                    # línea punteada negra en el mes del reporte
    dark = ((reg.sum(axis=2) < 200)).sum(axis=0)
    cand = np.where(dark > 0.15 * reg.shape[0])[0]
    xd = cand.max()
    step = (xd - xa) / (mr - m0).n
    n_meses = int(round((np.where(colored.any(axis=0))[0].max() - xa) / step)) + 1
meses = pd.period_range(m0, periods=n_meses, freq="M")


def val(mask, c):
    c = int(round(c))
    if c < 1 or c >= reg.shape[1] - 1:
        return np.nan
    ys_ = np.where(mask[:, c - 1:c + 2].any(axis=1))[0]
    if not len(ys_):
        return np.nan
    return float(np.polyval(A, (ys_.min() + Y0) / K))


rows = []
for i, m in enumerate(meses):
    x = min(xa + i * step, reg.shape[1] - 3)
    if i == n_meses - 1:
        x -= 3
    if m <= mr:
        x = x - 4 if m == mr else x
        op = val(blue, x); tot = np.nanmax([op, val(red, x)])
        tipo = "historico"
    else:
        op, rr = val(lblue, x), val(lred, x)
        if np.isnan(op) and np.isnan(rr):
            op, rr = val(blue, x), val(red, x)
        tot = np.nanmax([op, rr]) if not (np.isnan(op) and np.isnan(rr)) else np.nan
        tipo = "proyeccion"
    rows.append(dict(mes=str(m), tipo=tipo, operacion_mw=op, operacion_mas_pruebas_mw=tot))
df = pd.DataFrame(rows)
df["reporte"] = mes_rep
num = ["operacion_mw", "operacion_mas_pruebas_mw"]
df[num] = df[num].clip(lower=0).round(0)
df.to_csv(out, index=False)
print(mes_rep, "pág", pno + 1, "meses", n_meses, "fin", meses[-1], "paso_px", round(step, 1))
