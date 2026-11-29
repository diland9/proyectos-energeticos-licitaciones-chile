"""Copia los PDF del Ministerio (cualquier nombre que contenga '<mes>_<año>') a <destino>/reporte_AAAA-MM.pdf.
Si hay dos archivos para el mismo mes, conserva el más reciente por fecha de modificación y lo informa.

Uso: python normalizar_pdfs.py <carpeta_origen> <carpeta_destino>
"""
import sys, os, re, shutil

MESES = {m: i + 1 for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                          "septiembre", "octubre", "noviembre", "diciembre"])}
src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
elegidos = {}
for f in os.listdir(src):
    if not f.lower().endswith(".pdf"):
        continue
    m = re.search(r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)[_\-\s]+(\d{4})", f.lower())
    m2 = re.search(r"(\d{4})-(\d{2})", f)
    if m:
        k = f"{m.group(2)}-{MESES[m.group(1)]:02d}"
    elif m2:
        k = f"{m2.group(1)}-{m2.group(2)}"
    else:
        print("sin mes reconocible:", f); continue
    p = os.path.join(src, f)
    if k in elegidos and os.path.getmtime(elegidos[k]) >= os.path.getmtime(p):
        print(f"duplicado {k}: se mantiene {os.path.basename(elegidos[k])}, se ignora {f}"); continue
    elegidos[k] = p
for k, p in sorted(elegidos.items()):
    d = os.path.join(dst, f"reporte_{k}.pdf")
    if not os.path.exists(d) or os.path.getsize(d) != os.path.getsize(p):
        shutil.copy2(p, d); print("nuevo/actualizado", k)
print(len(elegidos), "meses disponibles")
