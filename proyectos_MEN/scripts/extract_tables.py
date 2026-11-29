"""Extrae todas las tablas de proyectos de un reporte mensual del Ministerio de Energía.

Las tablas del reporte tienen líneas horizontales pero no verticales, por lo que se usan:
  - las filas detectadas por pdfplumber (líneas horizontales), y
  - los límites de columna definidos por las celdas del encabezado,
para asignar cada palabra a su columna según su posición x.

Uso: python extract_tables.py <pdf> <salida.json>
"""
import sys, re, json
import pdfplumber

TIT = re.compile(r"Tabla\s+(\d+)\.\s*(.+)")


def clean(c):
    return re.sub(r"\s+", " ", str(c or "")).strip()


def words_to_text(ws):
    ws = sorted(ws, key=lambda w: (round(w["top"] / 3), w["x0"]))
    return clean(" ".join(w["text"] for w in ws))


def table_rows(pg, tb):
    rows = tb.rows
    if not rows:
        return []
    # encabezado: primera fila con >=4 celdas no nulas
    hdr = next((r for r in rows if sum(c is not None for c in r.cells) >= 4), None)
    if hdr is None:
        return []
    cells = [c for c in hdr.cells if c is not None]
    bounds = [(c[0], c[2]) for c in cells]
    # cortes entre columnas = punto medio entre fin de una y comienzo de la siguiente
    cuts = [bounds[i][1] for i in range(len(bounds) - 1)]
    words = pg.extract_words(keep_blank_chars=False, use_text_flow=False, x_tolerance=1.5)
    out = []
    for r in rows:
        x0, top, x1, bot = r.bbox
        ws = [w for w in words if w["top"] >= top - 1 and w["bottom"] <= bot + 1
              and w["x0"] >= x0 - 2 and w["x1"] <= x1 + 2]
        cols = [[] for _ in bounds]
        for w in ws:
            xc = w["x0"] + 1  # se asigna por el borde izquierdo de la palabra
            j = 0
            while j < len(cuts) and xc > cuts[j]:
                j += 1
            cols[j].append(w)
        out.append([words_to_text(c) for c in cols])
    return out


def extract(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pi, pg in enumerate(pdf.pages):
            titles = []
            for m in pg.search(r"Tabla\s+\d+\.[^\n]*"):
                mm = TIT.match(m["text"])
                if mm:
                    titles.append((m["top"], int(mm.group(1)), clean(mm.group(2))))
            if not titles:
                continue
            titles.sort()
            for tb in pg.find_tables():
                top = tb.bbox[1]
                above = [t for t in titles if t[0] <= top + 2]
                if not above:
                    continue
                _, num, tit = above[-1]
                rows = [r for r in table_rows(pg, tb) if any(r)]
                out.append(dict(tabla=num, titulo=tit, pagina=pi + 1, rows=rows))
    return out


if __name__ == "__main__":
    res = extract(sys.argv[1])
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    print(sys.argv[1], len(res), "tablas")
