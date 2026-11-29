"""Actualiza toda la base y sus salidas. Ejecutar desde la carpeta raíz del paquete:

    python scripts/actualizar.py

1. Lee todos los PDF de reportes_pdf/ (los ya procesados se toman de db/cache).
2. Reconstruye db/ (SQLite + CSV), el análisis, los gráficos, los mapas y el Excel en salidas/.
"""
import os, sys, subprocess, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scripts")
PY = sys.executable


def run(*args):
    print("→", " ".join(os.path.basename(a) for a in args[:2]))
    subprocess.run([PY, *args], check=True, cwd=ROOT)


pdfs = sorted(glob.glob(os.path.join(ROOT, "reportes_pdf", "*.pdf")))
if not pdfs:
    sys.exit("No hay PDFs en reportes_pdf/")
os.makedirs(os.path.join(ROOT, "db", "cache"), exist_ok=True)
for p in pdfs:
    cache = os.path.join(ROOT, "db", "cache", os.path.basename(p) + ".json")
    if not os.path.exists(cache):
        run(os.path.join(SC, "extract_tables.py"), p, cache)
run(os.path.join(SC, "build_db.py"), os.path.join(ROOT, "reportes_pdf"), os.path.join(ROOT, "db"))
run(os.path.join(SC, "analisis.py"), os.path.join(ROOT, "db"), os.path.join(ROOT, "salidas", "datos_analisis"))
logo = os.path.join(ROOT, "assets", "paleta_logo_ET.png")
run(os.path.join(SC, "graficos.py"), os.path.join(ROOT, "salidas", "datos_analisis"), os.path.join(ROOT, "db"), logo,
    os.path.join(ROOT, "salidas", "graficos"))
run(os.path.join(SC, "mapas.py"), os.path.join(ROOT, "salidas", "datos_analisis"), os.path.join(ROOT, "geo"), logo,
    os.path.join(ROOT, "salidas", "mapas"))
run(os.path.join(SC, "exportar_excel.py"), os.path.join(ROOT, "db"), os.path.join(ROOT, "salidas", "datos_analisis"),
    os.path.join(ROOT, "salidas", "Base_Energia_Chile_ET.xlsx"))
print("Listo. Revisa salidas/ y la hoja Control_calidad del Excel.")
