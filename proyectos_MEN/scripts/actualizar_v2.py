"""Actualización mensual completa (base histórica v2).

1. Deja el PDF nuevo del Ministerio en reportes_pdf/ (con el nombre original de energia.gob.cl).
2. Corre:  python scripts/actualizar_v2.py
Todo se reconstruye desde los PDF (las tablas ya leídas se toman del caché db/cache/).

Pasos: normalizar nombres → extraer tablas y armar base por proyecto → KPIs del resumen → cuadre y control de calidad
→ análisis de demoras + gráficos → historia de almacenamiento (digitalización) → Excel.
"""
import os, subprocess, sys, glob, re, time

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(R, "scripts")
PY = sys.executable


def run(*a):
    t = time.time(); print("→", " ".join(os.path.basename(x) for x in a[:2]))
    subprocess.run([PY, "-I", *a], check=True)
    print(f"   {time.time() - t:.0f} s")


run(f"{S}/normalizar_pdfs.py", f"{R}/reportes_pdf", f"{R}/reportes_pdf_normalizados")
run(f"{S}/build_db_v2.py", f"{R}/reportes_pdf_normalizados", f"{R}/db", f"{R}/geo")
run(f"{S}/kpis_historicos.py", f"{R}/reportes_pdf_normalizados", f"{R}/db/kpis_mensuales.csv")
run(f"{S}/validar_cuadre.py", f"{R}/db")
run(f"{S}/analisis_demoras.py", f"{R}/db", f"{R}/salidas/demoras")
# digitalización del gráfico de almacenamiento (desde dic-2025 el formato es estable)
os.makedirs(f"{R}/db/historia_digitalizada", exist_ok=True)
for p in sorted(glob.glob(f"{R}/reportes_pdf_normalizados/reporte_*.pdf")):
    mes = re.search(r"(\d{4}-\d{2})", p).group(1)
    out = f"{R}/db/historia_digitalizada/h_{mes}.csv"
    if mes >= "2025-10" and not os.path.exists(out):
        try:
            run(f"{S}/digitalizar_historia.py", p, mes, out)
        except subprocess.CalledProcessError:
            print("   (no se pudo digitalizar", mes, ")")
run(f"{S}/historia_almacenamiento.py", f"{R}/db/historia_digitalizada", f"{R}/db/kpis_mensuales.csv",
    f"{R}/assets/paleta_logo_ET.png", f"{R}/salidas/historia")
ultimo = sorted(glob.glob(f"{R}/reportes_pdf_normalizados/reporte_*.pdf"))[-1]
run(f"{S}/digitalizar_capacidad_tecnologia.py", ultimo, "auto", f"{R}/db/historia_digitalizada/capacidad_por_tecnologia.csv")
run(f"{S}/solar_eolica.py", f"{R}/db", f"{R}/db/historia_digitalizada/capacidad_por_tecnologia.csv", f"{R}/salidas/solar_eolica")
pelp = glob.glob(f"{R}/datos_externos/*PELP*.xlsx")
if pelp:
    run(f"{S}/pelp_vs_realidad.py", pelp[0], f"{R}/db/historia_digitalizada/capacidad_por_tecnologia.csv",
        f"{R}/salidas/solar_eolica/datos", f"{R}/salidas/pelp_vs_realidad")
run(f"{S}/exportar_excel_v2.py", f"{R}/db", f"{R}/salidas/demoras/datos", f"{R}/salidas/Base_Proyectos_Energia_Chile_2021-2026.xlsx")
print("listo")
