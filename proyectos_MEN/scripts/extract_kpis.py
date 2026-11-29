"""Extrae los indicadores de resumen (KPIs) de un reporte mensual.

Uso: python extract_kpis.py <pdf>  -> imprime JSON
"""
import sys, re, json, subprocess


def num(s):
    if s is None:
        return None
    s = s.strip().replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def text_of(pdf):
    t = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    return re.sub(r"\s+", " ", t)


N = r"([\d.]+(?:,\d+)?)"


def kpis(pdf):
    t = text_of(pdf)
    k = {}
    m = re.search(r"Resumen mes de [a-záéíóú]+ (?:de )?\d{4}\* (.{0,1400})", t)
    s = m.group(1) if m else ""
    pats = {
        "cap_total_mw": N + r" MW \d+% Renovables",
        "pct_renovable": r"(\d+)% Renovables",
        "pct_ernc": r"(\d+)% ERNC",
        "nuevas_op_mw": r"ERNC " + N + r" MW",
        "nuevas_op_n": r"(\d+) nuevas? centrales?",
        "pruebas_mw": r"nuevas? centrales? " + N + r" MW",
        "pruebas_n": r"MW (\d+) centrales Capacidad total",
        "inv_construccion_usdmm": r"USD " + N + r" millones",
        "construccion_n_proyectos": r"millones (\d+) proyectos",
        "construccion_mw_gen": r"millones \d+ proyectos " + N + r" MW",
        "construccion_km_tx": r"millones \d+ proyectos [\d.,]+ MW " + N + r" km",
        "seia_mw_gen": r"Zonal en construcción " + N + r" MW",
        "seia_km_tx": r"Zonal en construcción [\d.,]+ MW " + N + r" km",
        "coeva_aprobados_n": r"(\d+) proyectos? aprobados? en COEVA",
        "seia_admitidos_n": r"(\d+) proyectos? admitidos? a tramitación",
    }
    for key, p in pats.items():
        mm = re.search(p, s)
        k[key] = num(mm.group(1)) if mm else None
    # proyección a 3 meses
    mm = re.search(r"se espera que a ([a-z]+ de \d{4}) la capacidad total instalada del país alcance los " + N, t)
    if mm:
        k["proyeccion_mes"] = mm.group(1)
        k["proyeccion_cap_mw"] = num(mm.group(2))
    # almacenamiento: meta
    mm = re.search(r"La meta de ([\d.]+) MW[^.]*?(?:cumplimiento de|avance del) (\d+)%,? con " + N + r" MW", t)
    if mm:
        k["meta_alm_mw_referencia"] = num(mm.group(1))
        k["meta_alm_avance_pct"] = num(mm.group(2))
        k["alm_operativo_mw"] = num(mm.group(3))
    mm = re.search(r"(?:existen|hay) " + N + r" MW en proceso de pruebas", t)
    k["alm_pruebas_mw_texto"] = num(mm.group(1)) if mm else None
    mm = re.search(r"pruebas y " + N + r" MW en construcción", t)
    k["alm_construccion_mw_texto"] = num(mm.group(1)) if mm else None
    mm = re.search(r"Sistemas de Almacenamiento en ejecución[^F]{0,300}?" + N + r" MW (?:totales|Capacidad|$| ?Fuente)", t)
    mm2 = re.findall(N + r" MW", (re.search(r"Sistemas de Almacenamiento en ejecución(.{0,260})", t) or [None, ""])[1] if re.search(r"Sistemas de Almacenamiento en ejecución(.{0,260})", t) else "")
    vals = [num(v) for v in mm2]
    k["alm_ejecucion_total_mw"] = max(vals) if vals else None
    if "se dio por cumplida" in t:
        mm = re.search(r"se dio por cumplida el día ([^,]+), con la entrada de los proyectos ([^.]+)\.", t)
        if mm:
            k["hito_meta_2000"] = f"Cumplida {mm.group(1)}: {mm.group(2)}"
    # en construcción: frases de detalle
    mm = re.search(r"construcción (\d+) centrales, que suman " + N + r" MW, junto con (\d+) sistemas de almacenamiento que totalizan " + N + r" MW y " + N + r" MWh\. Estas iniciativas representan inversiones de USD " + N + r" millones y USD " + N + r" millones", t)
    if mm:
        k.update(dict(constr_gen_n=num(mm.group(1)), constr_gen_mw=num(mm.group(2)),
                      constr_alm_n=num(mm.group(3)), constr_alm_mw=num(mm.group(4)),
                      constr_alm_mwh=num(mm.group(5)), constr_gen_inv_usdmm=num(mm.group(6)),
                      constr_alm_inv_usdmm=num(mm.group(7))))
    mm = re.search(r"(\d+) centrales \(" + N + r" MW\) y (\d+) sistemas de almacenamiento \(" + N + r" MW/ ?" + N + r" MWh\) se encuentran en fase de pruebas", t)
    if mm:
        k.update(dict(pruebas_alm_n=num(mm.group(3)), pruebas_alm_mw=num(mm.group(4)),
                      pruebas_alm_mwh=num(mm.group(5))))
    # SEIA: stock en evaluación y aprobados del mes
    mm = re.search(r"existen (\d+) proyectos de generación de energía a nivel nacional en evaluación ambiental en el SEIA, equivalentes a " + N + r" MW y una inversión de USD " + N, t)
    if mm:
        k.update(seia_eval_gen_n=num(mm.group(1)), seia_eval_gen_mw=num(mm.group(2)), seia_eval_gen_usdmm=num(mm.group(3)))
    mm = re.search(r"registra (\d+) proyectos stand alone de almacenamiento de energía en evaluación ambiental, que suman " + N + r" MW de capacidad, " + N + r" MWh de almacenamiento y una inversión estimada de USD " + N, t)
    if not mm:
        mm = re.search(r"existen (\d+) proyectos de sistemas de almacenamiento de energía stand alone a nivel nacional, en evaluación ambiental en el SEIA, equivalentes a " + N + r" MW de capacidad instalada de almacenamiento, " + N + r" MWh en energía almacenada y una inversión de USD " + N, t)
    if mm:
        k.update(seia_eval_alm_n=num(mm.group(1)), seia_eval_alm_mw=num(mm.group(2)),
                 seia_eval_alm_mwh=num(mm.group(3)), seia_eval_alm_usdmm=num(mm.group(4)))
    mm = re.search(r"existen (\d+) proyectos de transmisión de energía a nivel nacional en evaluación ambiental en el SEIA, equivalentes a " + N + r" km de líneas y una inversión de USD " + N, t)
    if mm:
        k.update(seia_eval_tx_n=num(mm.group(1)), seia_eval_tx_km=num(mm.group(2)), seia_eval_tx_usdmm=num(mm.group(3)))
    mm = re.search(r"(\d+) proyectos de generación de energía fueron calificados favorablemente[^.]*\. Todos ellos equivalen a " + N + r" MW y una inversión de USD " + N, t)
    if mm:
        k.update(aprob_gen_n=num(mm.group(1)), aprob_gen_mw=num(mm.group(2)), aprob_gen_usdmm=num(mm.group(3)))
    mm = re.search(r"El (\d+)% de los proyectos aprobados incluyen? una componente de almacenamiento", t)
    k["aprob_gen_pct_con_almacenamiento"] = num(mm.group(1)) if mm else None
    mm = re.search(r"USD " + N + r" millones (\d+)? ?proyectos? .{0,40}?Totales", t)
    mm = re.search(r"Totales USD " + N + r" millones USD " + N + r" millones", t)
    if mm:
        k.update(seia_energia_admitidos_usdmm=num(mm.group(1)), seia_energia_eval_usdmm=num(mm.group(2)))
    return k


if __name__ == "__main__":
    print(json.dumps(kpis(sys.argv[1]), ensure_ascii=False))
