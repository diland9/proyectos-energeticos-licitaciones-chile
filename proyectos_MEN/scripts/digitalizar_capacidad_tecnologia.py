"""Digitaliza el gráfico apilado 'Evolución capacidad instalada desde marzo 2015' (MW por tecnología) de un reporte.
Uso: python digitalizar_capacidad_tecnologia.py <pdf> <pagina(1-based)> <salida.csv>
Calibración Y: etiquetas del eje (texto). X: etiquetas de mes (texto rotado), cada 3 meses desde mar-15.
Espesor de cada franja de color en la columna = MW de esa tecnología."""
import sys, re, subprocess, tempfile, os, collections
import numpy as np, pandas as pd, pdfplumber
from PIL import Image
pdf, pno, out = sys.argv[1], sys.argv[2], sys.argv[3]
if pno == "auto":  # página con el gráfico "Evolución capacidad instalada desde marzo 2015"
    with pdfplumber.open(pdf) as _P:
        pno = next(i + 1 for i, _pg in enumerate(_P.pages) if "Evolución capacidad instalada desde" in (_pg.extract_text() or "") and "Carbón" in (_pg.extract_text() or ""))
pno = int(pno)
DPI = 400; K = DPI / 72
pg = pdfplumber.open(pdf).pages[pno - 1]; W, H = pg.width, pg.height
lab = [w for w in pg.extract_words() if re.fullmatch(r"[\d.]+", w["text"]) and w["x0"] < W * 0.1 and w["top"] < H * 0.9]
ys = [((w["top"] + w["bottom"]) / 2, float(w["text"].replace(".", ""))) for w in lab]
A = np.polyfit([y for y, _ in ys], [v for _, v in ys], 1)
mw_per_pt = abs(A[0])
ch = [c for c in pg.chars if H * 0.85 < c["top"] < H * 0.95]
g = collections.defaultdict(list)
for c in ch:
    g[round(c["x0"], 1)].append(c)
cent = sorted((np.mean([(c["x0"] + c["x1"]) / 2 for c in v])) for k, v in g.items() if len(v) >= 4)[:48]
d = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-f", str(pno), "-l", str(pno), "-r", str(DPI), "-png", pdf, f"{d}/p"], check=True)
im = np.array(Image.open(f"{d}/" + os.listdir(d)[0]).convert("RGB")).astype(int)
ytop = int(min(y for y, _ in ys) * K); ybot = int(max(y for y, _ in ys) * K)
COL = {"solar": (255, 192, 0), "eolica": (146, 208, 80)}  # solo franjas validadas contra CNE
rows = []
m0 = pd.Period("2015-03", "M")
x0p, x1p = int(cent[0] * K) - 30, int(cent[-2] * K) + 60
dense = {}
for k, rgb in COL.items():
    def span(cc):
        idx = np.where(np.abs(im[ytop:ybot + 5, cc] - np.array(rgb)).sum(axis=1) < 45)[0]
        return 0 if len(idx) == 0 else idx.max() - idx.min() + 1  # extensión de la franja: la línea de % la cruza
    v = np.array([span(cc) for cc in range(x0p, x1p)], float)
    if k in ("solar", "eolica"):
        v = np.maximum.accumulate(v)  # solar y eólica no decrecen: elimina oclusiones por etiquetas/marcadores
    dense[k] = v
for i, x in enumerate(cent[:-1]):
    c = int(x * K) - x0p
    r = dict(mes=str(m0 + 3 * i))
    for k in COL:
        r[k + "_mw"] = round(dense[k][min(c, len(dense[k]) - 1)] / K * mw_per_pt)
    rows.append(r)
pd.DataFrame(rows).to_csv(out, index=False)
print(pd.DataFrame(rows).to_string())
