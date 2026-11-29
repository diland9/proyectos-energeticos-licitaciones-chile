"""KPIs de la lámina 'Resumen' de cada reporte (ene-2021 → último), con patrones que sirven para todos los formatos.
Para los reportes desde oct-2025 se agregan los indicadores extra de extract_kpis.kpis (almacenamiento, SEIA, etc.).

Uso: python kpis_historicos.py <carpeta_pdfs> <salida.csv>
"""
import sys, os, re, glob, subprocess
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_kpis import kpis as kpis_nuevo

N = r"([\d.]+(?:,\d+)?)"


def num(s):
    try:
        return float(s.replace(".", "").replace(",", "."))
    except Exception:
        return None


def resumen(pdf):
    t = subprocess.run(["pdftotext", "-f", "1", "-l", "8", pdf, "-"], capture_output=True, text=True).stdout
    t = re.sub(r"\s+", " ", t)
    m = re.search(r"Resumen (?:mes de|a) [a-záéíóú]+ (?:de )?\d{4}\*? ([\d.]+(?:,\d+)? MW.{0,1500})", t)
    return (m.group(1) if m else ""), t


def kp(pdf):
    s, t = resumen(pdf)
    k = {}
    pat = {
        "cap_total_mw": r"^" + N + r" MW",
        "pct_renovable": r"([\d,]+)% Renovables",
        "pct_ernc": r"([\d,]+)% ERNC",
        "nuevas_op_mw": r"ERNC " + N + r" MW \d+ nuevas?",
        "nuevas_op_n": r"(\d+) nuevas? centrales?",
        "pruebas_mw": r"nuevas? centrales? " + N + r" MW \d+ centrales",
        "pruebas_n": r"(\d+) centrales Capacidad [Tt]otal",
        "inv_construccion_usdmm": r"USD " + N + r" millones",
        "construccion_n_centrales": r"millones (\d+) (?:centrales|proyectos)",
        "construccion_mw": r"millones \d+ (?:centrales|proyectos) " + N + r" MW",
        "construccion_km_tx": r"millones \d+ (?:centrales|proyectos) [\d.,]+ MW " + N + r" km",
        "seia_mw": r"en construcción " + N + r" MW [\d.,]+ km",
        "seia_km": r"en construcción [\d.,]+ MW " + N + r" km",
        "coeva_aprobados_n": r"(\d+) proyectos? aprobados? en COEVA",
        "seia_admitidos_n": r"(\d+) proyectos? admitidos? a tramitación",
    }
    for key, p in pat.items():
        m = re.search(p, s)
        k[key] = num(m.group(1)) if m else None
    m = re.search(r"se espera que a ([a-záéíóú]+ (?:de )?\d{4}) la capacidad (?:total )?instalada del país alcance (?:los |un total de )?" + N, t)
    if m:
        k["proyeccion_mes"] = m.group(1); k["proyeccion_cap_mw"] = num(m.group(2))
    # almacenamiento operativo informado en el texto (desde 2024)
    m = (re.search(r"almacenamiento de energ[íi]a en operaci[óo]n del pa[íi]s alcanz[óo] (?:los |un total de )?" + N + r" MW(?:\s*/\s*" + N + r" MWh)?", t, re.I)
         or re.search(r"capacidad (?:neta )?(?:instalada )?de (?:los )?sistemas de almacenamiento[^.]{0,80}?(?:alcanz[óa]|es de|asciende a)(?: los| un total de)? " + N + r" MW(?:\s*/\s*" + N + r" MWh)?", t, re.I)
         or re.search(r"con " + N + r" MW de proyectos operativos", t))
    k["alm_operativo_texto_mw"] = num(m.group(1)) if m else None
    k["alm_operativo_texto_mwh"] = num(m.group(2)) if m and m.lastindex and m.lastindex >= 2 and m.group(2) else None
    return k


if __name__ == "__main__":
    rows = []
    for p in sorted(glob.glob(os.path.join(sys.argv[1], "reporte_*.pdf"))):
        mes = re.search(r"(\d{4}-\d{2})", p).group(1) + "-01"
        k = kp(p); k["mes"] = mes
        if mes >= "2025-10-01":
            for kk, v in kpis_nuevo(p).items():
                if kk not in k or k[kk] is None:
                    k[kk] = v
        rows.append(k)
    K = pd.DataFrame(rows).sort_values("mes")
    K.to_csv(sys.argv[2], index=False)
    print(K[["mes", "cap_total_mw", "inv_construccion_usdmm", "construccion_mw", "pruebas_mw", "nuevas_op_mw", "proyeccion_cap_mw",
             "alm_operativo_texto_mw"]].to_string())
