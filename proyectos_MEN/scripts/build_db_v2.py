"""Base histórica de proyectos del sector energía (ene-2021 → último reporte).

Fuente: "Reporte de proyectos en Construcción e Inversión en el Sector Energía", Ministerio de Energía.
Un PDF por mes en <carpeta_pdfs> con nombre reporte_AAAA-MM.pdf.

Uso:  python build_db_v2.py <carpeta_pdfs> <carpeta_salida> [<carpeta_geo>]

Salida (CSV + SQLite, se reconstruye completa y de forma determinística en cada corrida):
  snapshots          una fila por proyecto, mes y tabla del reporte (dato crudo normalizado + trazabilidad)
  proyectos          maestro: una fila por proyecto con hitos, fechas prometidas y demoras
  cod_historial      cada cambio de fecha estimada de interconexión (COD) observado
  control_calidad    hallazgos automáticos (inconsistencias, correcciones aplicadas, alertas)
  decisiones         reglas de tratamiento de datos, con justificación (para revisión)
  totales_tabla      suma de MW / USD por mes, categoría y etapa (para cuadrar contra el texto del reporte)
"""
import sys, os, re, json, glob, sqlite3, datetime as dt
from collections import defaultdict
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_tables import extract
from build_db import strip_acc, to_num, parse_fecha, norm_nombre, nombres_de, UF, geocode, mejor_nombre, ALIAS_RE

HEADER_MAP = {
    "n": "n", "n°": "n", "n*": "n", "n0": "n", "no": "n", "nº": "n",
    "nombre": "nombre", "titular": "titular", "region": "region", "comuna": "comuna",
    "sistema": "sistema", "tipo": "tipo_evaluacion", "tecnologia": "tecnologia",
    "capacidad mw neto": "mw", "capacidad sistema de almacenamiento (mw)": "mw",
    "potencia de generacion de energia (mw)": "mw",
    "energia almacenada mwh": "mwh", "energia almacenada (mwh)": "mwh",
    "inversion usd mm": "inversion_usdmm", "inversion usd mm total": "inversion_usdmm",
    "fecha estimada de interconexion": "fecha_interconexion", "0echa estimada de interconexion": "fecha_interconexion",
    "voltaje kv": "kv", "v kv": "kv", "longitud km": "km", "potencia mva": "mva",
    "dias habiles de tramitacion": "dias_tramitacion", "rca": "rca", "conexion a la red": "conexion_red",
    "potencia de generacion de h2v (mw)": "mw_h2v", "produccion anual h2 maxima (ton/ano)": "ton_h2_ano",
    "fuente de agua": "fuente_agua",
}
NUMERIC = ["mw", "mwh", "inversion_usdmm", "kv", "km", "mva", "dias_tramitacion", "mw_h2v", "ton_h2_ano"]
ORDEN = {"seia_admitido": 0, "seia_aprobado": 1, "construccion": 2, "pruebas": 3, "nuevo_en_operacion": 4}
QA, DEC = [], []


def qa(mes, tipo, severidad, detalle, proyecto=None, accion=""):
    QA.append(dict(mes=mes, tipo=tipo, severidad=severidad, proyecto=proyecto, detalle=detalle, accion=accion))


def dec(codigo, regla, justificacion, impacto=""):
    DEC.append(dict(codigo=codigo, regla=regla, justificacion=justificacion, impacto=impacto))


def nh(h):
    return re.sub(r"\s+", " ", strip_acc(h or "").lower()).strip()


def mes_de(path):
    m = re.search(r"(\d{4})-(\d{2})", os.path.basename(path))
    return f"{m.group(1)}-{m.group(2)}-01"


def clasificar(titulo, header):
    t = strip_acc(titulo).lower()
    h = " ".join(nh(x) for x in header)
    if "hidrogeno" in t:
        cat = "hidrogeno"
    elif "transmision" in t:
        cat = "transmision"
    elif "almacenamiento" in t or "energia almacenada" in h or "sistema de almacenamiento" in h:
        cat = "almacenamiento"
    else:
        cat = "generacion"
    if re.match(r"proyectos en (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b", t):
        return cat, "pruebas"  # D18: errata de título en mar-2022 ('Proyectos en marzo' = Proyectos en pruebas)
    etapa = ("nuevo_en_operacion" if "operacion" in t else "pruebas" if "pruebas" in t else
             "construccion" if "construccion" in t else "seia_admitido" if "admitid" in t else
             "seia_aprobado" if "aprobad" in t else "otro")
    return cat, etapa


def parse_rows(tb, mes):
    rows = tb["rows"]
    hi = next((i for i, r in enumerate(rows) if r and (nh(r[0]) in HEADER_MAP and HEADER_MAP[nh(r[0])] == "n"
                                                         or nh(r[0]).startswith("n nombre"))), None)
    if hi is None:
        return [], []
    header = list(rows[hi])
    merged = nh(header[0]).startswith("n nombre")
    if merged:  # encabezado fusionado "N Nombre" + columna vacía
        header = ["N", "Nombre"] + header[2:]
    cols = [HEADER_MAP.get(nh(x), nh(x) or f"c{j}") for j, x in enumerate(header)]
    out = []
    for r in rows[hi + 1:]:
        r = list(r)
        if merged:
            m = re.match(r"^\s*(\d+)\s+(.*)$", r[0] or "")
            r = ([m.group(1), (m.group(2) + " " + (r[1] or "")).strip()] if m else [r[0], r[1]]) + r[2:]
        if not (r[0] or "").strip()[:1].isdigit() and any((c or "").strip().lower().startswith("total") for c in r):
            continue  # fila de totales (no confundir con titulares como 'Total Eren')
        rec = dict(zip(cols, r))
        nval = (rec.get("n") or "").strip()
        m = re.match(r"^(\d+)\s*([^\d].*)$", nval)
        if m and "nombre" in rec:  # D19: primera palabra del nombre absorbida por la columna N (corte de columna)
            nval = m.group(1); rec["n"] = nval
            rec["nombre"] = (m.group(2) + " " + (rec.get("nombre") or "")).strip()
        if not nval.isdigit():
            # fila de continuación (texto que se desborda a una segunda línea)
            if out and not any(to_num(rec.get(k)) for k in ("mw", "km", "inversion_usdmm")):
                for k in ("nombre", "titular", "region", "comuna"):
                    if rec.get(k):
                        out[-1][k] = (out[-1].get(k, "") + " " + rec[k]).strip()
            continue
        out.append(rec)
    return header, out


def mdiff(a, b):
    """meses entre dos fechas iso (b - a)"""
    if not a or not b or pd.isna(a) or pd.isna(b):
        return np.nan
    a, b = str(a), str(b)
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def build(pdf_dir, out_dir, geo_dir):
    os.makedirs(os.path.join(out_dir, "cache"), exist_ok=True)
    pdfs = sorted(glob.glob(os.path.join(pdf_dir, "reporte_*.pdf")))
    snaps = []
    for p in pdfs:
        mes = mes_de(p)
        cache = os.path.join(out_dir, "cache", os.path.basename(p) + ".json")
        tabs = json.load(open(cache)) if os.path.exists(cache) else extract(p)
        if not os.path.exists(cache):
            json.dump(tabs, open(cache, "w"), ensure_ascii=False)
        clas = []
        for tb in tabs:
            header, recs = parse_rows(tb, mes)
            if not header:
                if tb["rows"]:
                    qa(mes[:7], "tabla_sin_encabezado", "media", f"Tabla {tb['tabla']} pág {tb['pagina']} ({tb['titulo'][:50]})",
                       accion="no se cargó; revisar si es continuación sin encabezado")
                continue
            cat, etapa = clasificar(tb["titulo"], header)
            clas.append([tb, cat, etapa, recs])
        # D03: tabla de BESS rotulada "pruebas" y numerada antes que la de generación en pruebas (jun-ago 2026)
        gen_pr = [tb["tabla"] for tb, c, e, _ in clas if c == "generacion" and e == "pruebas"]
        for x in clas:
            tb, c, e, recs = x
            if c == "almacenamiento" and e == "pruebas" and gen_pr and tb["tabla"] < min(gen_pr) and mes >= "2025-10-01":
                x[2] = "nuevo_en_operacion"
                qa(mes[:7], "rotulo_tabla_corregido", "alta",
                   f"Tabla {tb['tabla']} '{tb['titulo'][:45]}' numerada antes de generación en pruebas: se trata como nuevos BESS en operación",
                   accion="etapa → nuevo_en_operacion (D03)")
        for tb, c, e, recs in clas:
            for r in recs:
                d = dict(mes=mes, categoria=c, etapa=e, tabla=tb["tabla"], pagina=tb["pagina"], titulo_tabla=tb["titulo"][:120],
                         fila_n=r.get("n"))
                for kk, v in r.items():
                    if kk != "n":
                        d[kk] = re.sub(r"\s+", " ", str(v or "")).strip()
                for kk in NUMERIC:
                    if kk in d:
                        d[kk] = to_num(d[kk])
                tec = strip_acc(d.get("tecnologia", "") or "").lower()
                # D04: BESS listados en tablas de generación (dic-23 a 2025) → categoría almacenamiento
                if c == "generacion" and re.search(r"\bbess\b|almacenamiento|bater", tec):
                    d["categoria"] = "almacenamiento"; d["reclasificado"] = "D04"
                d["fecha_interconexion_iso"] = parse_fecha(d.get("fecha_interconexion")) if d.get("fecha_interconexion") else None
                if d.get("fecha_interconexion") and not d["fecha_interconexion_iso"] and d["fecha_interconexion"].strip("-–* ()"):
                    qa(mes[:7], "fecha_no_interpretable", "baja", f"'{d['fecha_interconexion']}' en {d.get('nombre','')[:50]}")
                snaps.append(d)
    S = pd.DataFrame(snaps)
    S["nombre"] = S["nombre"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip()
    S = S[S.nombre != ""].copy()
    # D16: texto del titular pegado al final del nombre por desborde de columna (ej. 'Malgarida IIAcciona')
    def despegar(r):
        n, t = r.nombre, str(r.get("titular") or "")
        w = re.split(r"[\s,.]+", t.strip())[0] if t.strip() else ""
        if len(w) >= 4 and re.search(r"[a-z0-9IVX\)]" + re.escape(w) + r"$", n):
            qa(r.mes[:7], "nombre_con_titular_pegado", "baja", f"'{n[:60]}' → se quita '{w}'", accion="D16")
            return n[: -len(w)].strip()
        m = re.search(r"\b([IVX]+)([A-Z][a-záéíóú]{3,})$", n)
        if m:
            qa(r.mes[:7], "nombre_con_titular_pegado", "baja", f"'{n[:60]}' → se quita '{m.group(2)}'", accion="D16")
            return n[: -len(m.group(2))].strip()
        return n
    S["nombre"] = S.apply(despegar, axis=1)

    # ---------------- normalización de valores ----------------
    S["tecnologia_norm"] = S.tecnologia.fillna("").map(norm_tec)
    S.loc[S.categoria == "almacenamiento", "tecnologia_norm"] = "BESS"
    S["region_norm"] = S.region.fillna("").map(norm_region)

    # ---------------- duplicados exactos dentro de un mismo mes/tabla ----------------
    key = ["mes", "categoria", "etapa", "nombre", "mw"]
    dup = S.duplicated(key, keep="first")
    for _, r in S[dup].iterrows():
        qa(r.mes[:7], "duplicado_en_tabla", "media", f"{r.nombre[:60]} ({r.mw} MW) repetido en {r.categoria}/{r.etapa}",
           accion="se conserva una sola fila (D05)")
    S = S[~dup].copy()

    # ---------------- identidad de proyectos ----------------
    uf = UF(); keys = []
    for _, r in S.iterrows():
        ks = [f"{r.categoria}|{norm_nombre(n)}" for n in nombres_de(r.nombre)]
        ks = [k for k in ks if k.split("|")[1]]
        for k in ks[1:]:
            uf.u(k, ks[0])
        keys.append(ks[0] if ks else f"{r.categoria}|{norm_nombre(r.nombre)}")
    S["_k"] = keys
    from rapidfuzz import fuzz
    reps = S.assign(_r=[uf.f(k) for k in keys]).groupby("_r").agg(
        cat=("categoria", "first"), reg=("region_norm", "first"), mw=("mw", "median"),
        tit=("titular", lambda x: norm_nombre(x.dropna().iloc[-1]) if x.notna().any() else ""),
        nom=("nombre", lambda x: norm_nombre(ALIAS_RE.sub("", x.iloc[-1])))).reset_index()
    fusiones = []
    for (cat_, _), g in reps.groupby(["cat", "reg"]):
        if cat_ == "transmision":
            continue  # D17: obras de transmisión solo por nombre exacto/alias
        rr = g.to_dict("records")
        for i in range(len(rr)):
            for j in range(i + 1, len(rr)):
                a, b = rr[i], rr[j]
                if not a["nom"] or not b["nom"]:
                    continue
                mw_ok = (pd.notna(a["mw"]) and pd.notna(b["mw"]) and abs(a["mw"] - b["mw"]) <= max(2, 0.03 * max(a["mw"], b["mw"]))) \
                    or (pd.isna(a["mw"]) and pd.isna(b["mw"]))
                if not mw_ok:
                    continue
                if marcas(a["nom"]) != marcas(b["nom"]):
                    continue  # D06b: distinto número/etapa/fase/sector → proyectos distintos
                s1 = fuzz.token_set_ratio(a["nom"], b["nom"])
                sub = len(a["nom"]) > 6 and len(b["nom"]) > 6 and (a["nom"] in b["nom"] or b["nom"] in a["nom"])
                tit_ok = fuzz.token_set_ratio(a["tit"], b["tit"]) >= 80 if a["tit"] and b["tit"] else True
                if s1 >= 92 or (sub and tit_ok) or (s1 >= 85 and tit_ok and a["tit"]):
                    uf.u(a["_r"], b["_r"]); fusiones.append((a["nom"], b["nom"], a["mw"], b["mw"], s1))
    S["_id"] = [uf.f(k) for k in keys]
    ids = {k: f"P{i:05d}" for i, k in enumerate(sorted(S["_id"].unique()), 1)}
    S["proyecto_id"] = S["_id"].map(ids)
    S = S.drop(columns=["_k", "_id"])
    S = separar_por_mw(S)
    S, VINC = vincular_continuidad(S)
    S = segmentar_ciclos(S)
    F = pd.DataFrame(fusiones, columns=["nombre_a", "nombre_b", "mw_a", "mw_b", "similitud"])

    # posibles fusiones erróneas: mismo id dos veces en el mismo mes y etapa
    g = S.groupby(["proyecto_id", "mes", "etapa"]).size()
    for (pid, mes, et), n in g[g > 1].items():
        noms = S[(S.proyecto_id == pid) & (S.mes == mes) & (S.etapa == et)].nombre.unique()
        if len(noms) > 1:
            qa(mes[:7], "posible_fusion_erronea", "media", f"{pid} agrupa en un mismo mes: {' / '.join(n[:40] for n in noms)}",
               proyecto=pid, accion="revisar; las MW se suman en totales de tabla igualmente")

    # ---------------- correlativos faltantes dentro de una tabla ----------------
    for (m, tbn, et, ct), g in S[S.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])].groupby(["mes", "tabla", "etapa", "categoria"]):
        n = sorted(set(pd.to_numeric(g.fila_n, errors="coerce").dropna().astype(int)))
        if not n:
            continue
        miss = sorted(set(range(1, max(n) + 1)) - set(n))
        if miss:
            qa(m[:7], "correlativo_faltante", "media", f"Tabla {tbn} ({ct}/{et}): faltan filas N° {miss[:8]}",
               accion="verificar en el PDF si es salto de numeración del reporte o fila no extraída")

    # ---------------- totales por tabla (para cuadre) ----------------
    T = S.groupby(["mes", "categoria", "etapa"]).agg(n=("nombre", "size"), mw=("mw", "sum"), mwh=("mwh", "sum"),
                                                      inversion_usdmm=("inversion_usdmm", "sum")).reset_index()

    # ---------------- maestro + historial COD ----------------
    ult = S.mes.max(); pri = S.mes.min()
    P, CH = [], []
    for pid, g in S.sort_values("mes").groupby("proyecto_id"):
        etap = g.groupby("mes").etapa.agg(lambda x: max(x, key=lambda e: ORDEN.get(e, -1)))
        con = g[g.etapa == "construccion"]; pr = g[g.etapa == "pruebas"]; op = g[g.etapa == "nuevo_en_operacion"]
        fis = g[g.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])]
        ref = fis.iloc[-1] if len(fis) else g.iloc[-1]
        cods = con.dropna(subset=["fecha_interconexion_iso"])
        prev = None
        for _, r in cods.iterrows():
            if r.fecha_interconexion_iso != prev:
                CH.append(dict(proyecto_id=pid, mes_reporte=r.mes, cod=r.fecha_interconexion_iso, cod_anterior=prev,
                               cambio_meses=mdiff(prev, r.fecha_interconexion_iso) if prev else np.nan))
                prev = r.fecha_interconexion_iso
        m_con = con.mes.min() if len(con) else None
        m_pr = pr.mes.min() if len(pr) else None
        m_op = op.mes.min() if len(op) else None
        # hito de interconexión real: primer mes en pruebas; si nunca figuró en pruebas, mes de operación (D07)
        m_int = m_pr or m_op
        last_m = g.mes.max(); last_e = etap.iloc[-1]
        m_op_inf = None
        if not m_op and last_m < ult and last_e == "pruebas":
            # D14: sale de la tabla de pruebas sin figurar como nuevo en operación → operación inferida al mes siguiente
            nxt = sorted(S.mes.unique()); m_op_inf = nxt[nxt.index(last_m) + 1]
        if m_op:
            estado = "operacion"
        elif m_op_inf:
            estado = "operacion_inferida"
        elif last_m == ult:
            estado = last_e
        elif last_e == "construccion" and ref.categoria == "transmision":
            estado = "finalizada_presunta"  # D17: transmisión no tiene tablas de pruebas/operación
        elif last_e in ("construccion", "pruebas"):
            estado = "salio_sin_registro"
        else:
            estado = f"{last_e}_no_vigente"
        rec = dict(
            proyecto_id=pid, nombre=mejor_nombre(g.nombre), nombres_alternativos=" | ".join(sorted(set(g.nombre))[:6]),
            categoria=ref.categoria, tecnologia=ref.tecnologia_norm, titular=ref.get("titular"),
            region=ref.region_norm, comuna=ref.get("comuna"), sistema=ref.get("sistema"),
            mw=ref.mw, mwh=ref.get("mwh"), inversion_usdmm=g.inversion_usdmm.dropna().iloc[-1] if g.inversion_usdmm.notna().any() else np.nan,
            km=ref.get("km"), kv=ref.get("kv"),
            estado_actual=estado, primer_mes=g.mes.min(), ultimo_mes=last_m, meses_reportado=g.mes.nunique(),
            mes_seia_admitido=g[g.etapa == "seia_admitido"].mes.min() if (g.etapa == "seia_admitido").any() else None,
            mes_seia_aprobado=g[g.etapa == "seia_aprobado"].mes.min() if (g.etapa == "seia_aprobado").any() else None,
            mes_inicio_construccion_obs=m_con, mes_ultimo_construccion=con.mes.max() if len(con) else None,
            mes_entrada_pruebas=m_pr, mes_entrada_operacion=m_op or m_op_inf, operacion_inferida=bool(m_op_inf),
            mes_interconexion_real=m_int,
            cod_prometido_inicial=cods.fecha_interconexion_iso.iloc[0] if len(cods) else None,
            mes_cod_inicial_reportado=cods.mes.iloc[0] if len(cods) else None,
            cod_vigente=cods.fecha_interconexion_iso.iloc[-1] if len(cods) else None,
            n_cambios_cod=max(0, cods.fecha_interconexion_iso.ne(cods.fecha_interconexion_iso.shift()).sum() - 1) if len(cods) else 0,
            historial=" → ".join(f"{m[:7]}:{e}" for m, e in compress(etap)),
        )
        rec["cohorte_construccion"] = ("nueva" if m_con and m_con > pri else "en_curso_al_inicio" if m_con else None)
        rec["postergacion_cod_meses"] = mdiff(rec["cod_prometido_inicial"], rec["cod_vigente"])
        rec["atraso_real_meses"] = mdiff(rec["cod_prometido_inicial"], m_int)
        # atraso mínimo para los que aún no se interconectan y ya pasaron su fecha prometida (censurado)
        if not m_int and rec["cod_prometido_inicial"] and estado == "construccion":
            rec["atraso_minimo_censurado_meses"] = max(0, mdiff(rec["cod_prometido_inicial"], ult))
        rec["meses_construccion_obs"] = mdiff(m_con, m_int) if m_con and m_int else np.nan
        rec["meses_en_pruebas"] = mdiff(m_pr, m_op or m_op_inf) if m_pr and (m_op or m_op_inf) else np.nan
        if m_pr and not m_op and estado == "pruebas":
            rec["meses_en_pruebas_censurado"] = mdiff(m_pr, ult)
        rec["pmgd"] = bool(re.search(r"\bpmgd\b", strip_acc(" ".join(g.nombre)).lower())) or \
            (ref.categoria == "generacion" and pd.notna(ref.mw) and ref.mw <= 9)
        rec["nombre_menciona_bess"] = bool(re.search(r"\bbess\b|almacenamiento", strip_acc(" ".join(g.nombre)).lower())) \
            and ref.categoria == "generacion"
        P.append(rec)
    P = pd.DataFrame(P); CH = pd.DataFrame(CH)

    # ---------------- D15: proyectos divididos en etapas ----------------
    P["dividido_en"] = None; P["cod_heredado_de"] = None
    hijos_usados = set()
    for i, r in P[P.estado_actual == "salio_sin_registro"].iterrows():
        base = norm_nombre(ALIAS_RE.sub("", r.nombre))
        if len(base) < 5 or pd.isna(r.mw):
            continue
        cand = P[(P.categoria == r.categoria) & (P.primer_mes > r.mes_inicio_construccion_obs if isinstance(r.mes_inicio_construccion_obs, str) else False)
                 & (P.proyecto_id != r.proyecto_id) & (~P.proyecto_id.isin(hijos_usados))]
        cand = cand[cand.nombre.map(lambda n: norm_nombre(ALIAS_RE.sub("", n)).startswith(base) and
                                    bool(re.search(r"etapa|fase|parte|\b(i|ii|iii|1|2|3)\b", strip_acc(n).lower())))]
        cand = cand[cand.primer_mes.map(lambda m: mdiff(r.ultimo_mes, m) <= 6)]
        if len(cand) == 0:
            continue
        suma = cand.mw.sum()
        if not (0.6 * r.mw <= suma <= 1.3 * r.mw) and len(cand) > 1:
            continue
        P.loc[i, "estado_actual"] = "dividido_en_etapas"
        P.loc[i, "dividido_en"] = ", ".join(cand.proyecto_id)
        for j, h in cand.iterrows():
            hijos_usados.add(h.proyecto_id)
            rc = r.cod_prometido_inicial if isinstance(r.cod_prometido_inicial, str) else None
            hc = h.cod_prometido_inicial if isinstance(h.cod_prometido_inicial, str) else None
            if rc and (not hc or rc < hc):
                P.loc[j, "cod_heredado_de"] = r.proyecto_id
                P.loc[j, "cod_prometido_propio"] = h.cod_prometido_inicial
                P.loc[j, "cod_prometido_inicial"] = r.cod_prometido_inicial
                P.loc[j, "postergacion_cod_meses"] = mdiff(r.cod_prometido_inicial, h.cod_vigente)
                P.loc[j, "atraso_real_meses"] = mdiff(r.cod_prometido_inicial, h.mes_interconexion_real)
                if pd.notna(h.get("atraso_minimo_censurado_meses")):
                    P.loc[j, "atraso_minimo_censurado_meses"] = max(0, mdiff(r.cod_prometido_inicial, ult))
                if isinstance(r.mes_inicio_construccion_obs, str):
                    P.loc[j, "mes_inicio_construccion_obs"] = min(r.mes_inicio_construccion_obs, h.mes_inicio_construccion_obs if isinstance(h.mes_inicio_construccion_obs, str) else "9999")
                    P.loc[j, "cohorte_construccion"] = r.cohorte_construccion
        qa(r.ultimo_mes[:7], "proyecto_dividido", "media",
           f"{r.nombre[:50]} ({r.mw} MW) continúa como {len(cand)} etapa(s): " + " / ".join(f"{n[:35]} {m} MW" for n, m in zip(cand.nombre, cand.mw)),
           proyecto=r.proyecto_id, accion="las etapas heredan el COD prometido original (D15)")

    # ---------------- alertas de consistencia por proyecto ----------------
    for _, r in P.iterrows():
        if r.estado_actual == "salio_sin_registro":
            qa(r.ultimo_mes[:7], "salida_sin_registro", "media",
               f"{r.nombre[:55]} ({r.categoria}, {r.mw} MW) dejó de figurar en {r.historial.split(' → ')[-1]} sin aparecer en pruebas/operación",
               proyecto=r.proyecto_id, accion="posible cambio de nombre no resuelto, cancelación o entrada no informada (D08)")
        if pd.notna(r.atraso_real_meses) and r.atraso_real_meses < -24 and isinstance(r.mes_interconexion_real, str):
            qa(r.mes_interconexion_real[:7], "adelanto_atipico", "baja",
               f"{r.nombre[:55]}: se interconectó {abs(r.atraso_real_meses):.0f} meses antes de lo prometido",
               proyecto=r.proyecto_id, accion="revisar identidad")
        if isinstance(r.mes_entrada_pruebas, str) and isinstance(r.mes_entrada_operacion, str) and r.mes_entrada_operacion < r.mes_entrada_pruebas:
            qa(r.mes_entrada_operacion[:7], "orden_etapas", "baja", f"{r.nombre[:55]}: operación antes que pruebas",
               proyecto=r.proyecto_id, accion="se mantiene; posible reingreso a pruebas tras COD")
    # regresiones: un proyecto vuelve de pruebas a construcción
    for pid, g in S.groupby("proyecto_id"):
        e = g.groupby("mes").etapa.agg(lambda x: max(x, key=lambda e: ORDEN.get(e, -1)))
        vals = [ORDEN.get(v, -1) for v in e.values]
        for i in range(1, len(vals)):
            if vals[i - 1] == 3 and vals[i] == 2:
                qa(e.index[i][:7], "regresion_etapa", "baja", f"{g.nombre.iloc[-1][:55]} vuelve de pruebas a construcción",
                   proyecto=pid, accion="se usa el primer mes en pruebas como interconexión")
                break

    # ---------------- geocodificación ----------------
    P = geocode(P, geo_dir, out_dir)

    # ---------------- decisiones ----------------
    dec("D01", "Cada reporte mensual es una foto; la base se reconstruye completa desde los PDF en cada corrida.",
        "Reproducibilidad: cualquier corrección se aplica por regla, no a mano sobre la tabla final.")
    dec("D02", "Columnas: se normalizan 30 variantes de encabezado a un esquema único (ej. 'N°', 'N*', 'N0' → n; "
        "'Capacidad sistema de almacenamiento (MW)' → mw). Encabezado fusionado 'N Nombre' se separa.",
        "El formato del reporte cambió en 2023-12, 2024-03, 2024-05 y 2025-10; los nombres de columna variaron levemente.")
    dec("D03", "Desde 2025-10, una tabla de almacenamiento rotulada 'en pruebas' y numerada antes que la de generación en "
        "pruebas se trata como 'nuevos BESS en operación'.",
        "En jun, jul y ago-2026 el reporte repite el rótulo; los proyectos listados coinciden con los que salen de pruebas y "
        "con el aumento del stock operativo informado en el texto.")
    dec("D04", "Filas con tecnología BESS dentro de tablas de 'centrales de generación' (dic-2023 a 2025) se reclasifican a almacenamiento.",
        "Antes de mar-2024 no existían tablas separadas de almacenamiento; sin esto el BESS inflaría los MW de generación.")
    dec("D05", "Duplicados exactos (mismo mes, categoría, etapa, nombre y MW) se eliminan dejando una fila.",
        "Ocurren cuando una tabla se parte en dos páginas y la última fila se repite.")
    dec("D06", "Identidad de proyecto: (1) nombre normalizado y alias '(Ex-...)'; (2) fusión difusa solo dentro de la misma "
        "categoría y región, con MW a ±max(2 MW, 3%) y similitud de nombre ≥92, o ≥85 con titular compatible.",
        "Equilibrio entre no duplicar proyectos que cambian de nombre y no fusionar proyectos distintos de un mismo titular. "
        "Las fusiones quedan listadas en la tabla fusiones para revisión.")
    dec("D07", "Interconexión real = primer mes en que el proyecto figura 'en pruebas'; si nunca figuró en pruebas, el mes en que "
        "aparece como nuevo en operación.",
        "La columna del reporte es 'Fecha estimada de interconexión'; la entrada a pruebas es el hito observable equivalente "
        "(sincronización con el sistema). La operación comercial llega después.", "Atraso = interconexión real − COD prometido inicial.")
    dec("D08", "Proyectos que dejan de figurar en construcción/pruebas sin aparecer en operación se marcan 'salio_sin_registro' "
        "y no se cuentan como atrasados ni como cumplidos.",
        "Puede ser cancelación, cambio de nombre no resuelto o una entrada no informada; contarlos sesgaría el análisis.")
    dec("D09", "COD prometido inicial = primera fecha estimada de interconexión observada en construcción. Para proyectos que ya "
        "estaban en construcción en el primer reporte (ene-2021) se marca cohorte 'en_curso_al_inicio'.",
        "Para esos proyectos la primera fecha observada puede ya incluir postergaciones previas: su atraso está subestimado.")
    dec("D10", "Proyectos aún en construcción con COD prometido vencido: atraso mínimo censurado = último reporte − COD prometido; "
        "se analizan con curva de supervivencia (Kaplan-Meier).",
        "Excluirlos sesgaría el atraso a la baja (solo se verían los que sí terminaron).")
    dec("D11", "PMGD = nombre contiene 'PMGD' o central de generación ≤ 9 MW.",
        "El reporte no trae una columna de régimen; 9 MW es el límite regulatorio de PMGD.")
    dec("D06b", "No se fusionan nombres que difieren en número, etapa, fase, 'bis', 'ampliación' o punto cardinal "
        "(ej. 'Diego de Almagro Sur 1' vs 'Sur 2').", "Son proyectos hermanos del mismo titular, con capacidades parecidas.")
    dec("D13", "Vínculo por continuidad: un proyecto que deja de figurar en construcción/pruebas se une con otro que aparece "
        "≤4 meses después, mismo tipo y región, MW ±5% y etapa igual o más avanzada (si hay varios candidatos se exige titular parecido).",
        "Resuelve cambios de nombre que el reporte no anota como '(Ex-...)'. Cada vínculo queda en vinculos_continuidad para revisión.")
    dec("D14", "Proyecto que sale de la tabla 'en pruebas' sin aparecer como nuevo en operación: se infiere operación el mes siguiente "
        "(operacion_inferida = verdadero).",
        "La salida de pruebas ocurre al obtener la operación comercial; las tablas de nuevos en operación omiten casos. "
        "Se distingue de la operación informada para poder excluirla.")
    dec("D15", "Proyecto que deja de figurar y reaparece dividido en etapas ('Etapa 1', 'Fase I', 'I'/'II'…) dentro de 6 meses, "
        "con suma de MW entre 60% y 130% del original: se marca 'dividido_en_etapas' y las etapas heredan el COD prometido original.",
        "Ej.: P.E. Horizonte (812 MW, en construcción desde dic-2021) reaparece en abr-2024 como Etapa 1 y 2. Sin herencia, el "
        "atraso se mediría desde una promesa nueva y se subestimaría.")
    dec("D16", "Si el nombre termina con la primera palabra del titular pegada (desborde de columna), se elimina.",
        "Error de maquetación del PDF (ej. 'BESS PFV Malgarida IIAcciona') que duplicaba proyectos.")
    dec("D17", "Obras de transmisión: identidad solo por nombre exacto o alias (sin fusión difusa). Si dejan de figurar en "
        "construcción se marcan 'finalizada_presunta'.",
        "Los nombres de transmisión son muy parecidos entre sí (ej. 'Ampliación en S/E ...') y no tienen MW para validar; "
        "el reporte no publica tablas de transmisión en pruebas/operación.")
    dec("D18", "Título 'Proyectos en marzo' (mar-2022, Tabla 2) se interpreta como 'Proyectos en pruebas'.",
        "Errata del reporte: misma posición, columnas y contenido que la tabla de pruebas de los demás meses.")
    dec("D19", "Si la columna N trae el número pegado a texto (ej. '2Proyecto'), el texto se devuelve al inicio del nombre.",
        "Desplazamiento de columna en la maquetación de algunos PDF de 2021; sin esto se perdían tablas completas.")
    dec("D21", "Un id se divide en ciclos si, tras figurar como nuevo en operación, reaparece en SEIA/construcción 3+ meses después, "
        "Además, si un mismo nombre muestra capacidades distintas (salto > max(1 MW, 15%)) en el MISMO mes, se separan (homónimos simultáneos); "
        "si las capacidades se suceden en el tiempo se trata como revisión de capacidad del mismo proyecto.",
        "Hay nombres reutilizados (ej. PMGD 'La Quinta' operó en 2021 y otro 'La Quinta' se construyó en 2024). Sin esta regla "
        "aparecían 'adelantos' de hasta 47 meses.")
    dec("D12", "Separador de miles: '1.234,5' → 1234.5. Valores no numéricos ('-', vacío) → nulo.", "Formato chileno del reporte.")

    # ---------------- salida ----------------
    QAdf = pd.DataFrame(QA); DECdf = pd.DataFrame(DEC)
    con = sqlite3.connect(os.path.join(out_dir, "base_energia_chile_v2.sqlite"))
    for name, df in [("snapshots", S), ("proyectos", P), ("cod_historial", CH), ("totales_tabla", T),
                     ("control_calidad", QAdf), ("decisiones", DECdf), ("fusiones", F), ("vinculos_continuidad", VINC)]:
        df.to_sql(name, con, if_exists="replace", index=False)
        df.to_csv(os.path.join(out_dir, f"{name}.csv"), index=False)
    con.close()
    return S, P, CH, T, QAdf


MARCA_RE = re.compile(r"\b(\d+|i{1,3}|iv|v|vi{0,3}|ix|x|etapa|fase|bis|ampliacion|norte|sur|centro|este|oeste|oriente|poniente|u\d)\b")


def marcas(nom):
    return tuple(sorted(MARCA_RE.findall(nom or "")))


def vincular_continuidad(S):
    """D13: une proyectos que 'desaparecen' con otros que 'aparecen' poco después con la misma capacidad
    (cambio de nombre no capturado por alias). Mismo tipo, región, MW ±5% (o ±0,5 MW), aparición en ≤4 meses
    y etapa igual o más avanzada."""
    from rapidfuzz import fuzz
    vinc = []
    for _ in range(3):
        meses = sorted(S.mes.unique()); idx = {m: i for i, m in enumerate(meses)}
        G = S.groupby("proyecto_id").agg(ctg=("categoria", "first"), reg=("region_norm", "last"), mw=("mw", "median"),
                                          m0=("mes", "min"), m1=("mes", "max"), tit=("titular", "last"), nom=("nombre", "last"))
        e_last = S.sort_values("mes").groupby("proyecto_id").etapa.last()
        e_first = S.sort_values("mes").groupby("proyecto_id").etapa.first()
        G["e1"] = e_last.map(ORDEN); G["e0"] = e_first.map(ORDEN)
        ult = meses[-1]
        fin = G[(G.m1 < ult) & (G.e1.isin([2, 3]))]
        ini = G[G.m0 > meses[0]]
        cambios = {}
        usados = set()
        for pid, a in fin.iterrows():
            if pd.isna(a.mw):
                continue
            c = ini[(ini.ctg == a.ctg) & (ini.reg == a.reg) & (ini.index != pid)]
            c = c[(c.m0 > a.m1) & (c.m0.map(idx) - idx[a.m1] <= 4) & (c.e0 >= a.e1)]
            c = c[(c.mw - a.mw).abs() <= np.maximum(0.5, 0.05 * a.mw)]
            c = c[~c.index.isin(usados)]
            if len(c) == 0:
                continue
            c = c.assign(sim=[fuzz.token_set_ratio(norm_nombre(str(a.tit)), norm_nombre(str(t))) for t in c.tit])
            # si hay varios candidatos, se exige titular parecido y se toma el más cercano en el tiempo
            if len(c) > 1:
                c = c[c.sim >= 70]
                if len(c) != 1:
                    continue
            b = c.iloc[0]
            cambios[b.name] = pid; usados.add(b.name)
            vinc.append(dict(proyecto_id=pid, absorbe=b.name, nombre_antes=a.nom, nombre_despues=b.nom, mw_antes=a.mw,
                             mw_despues=b.mw, ultimo_mes_antes=a.m1, primer_mes_despues=b.m0, similitud_titular=b.sim))
            qa(b.m0[:7], "vinculo_por_continuidad", "media",
               f"'{a.nom[:45]}' ({a.mw} MW, hasta {a.m1[:7]}) = '{b.nom[:45]}' ({b.mw} MW, desde {b.m0[:7]})",
               proyecto=pid, accion="unidos como un mismo proyecto (D13)")
        if not cambios:
            break
        S["proyecto_id"] = S.proyecto_id.replace(cambios)
    return S, pd.DataFrame(vinc)


def separar_por_mw(S):
    """D21b: proyectos homónimos simultáneos (ej. varios PMGD 'Peumo') se separan por capacidad."""
    out = S.proyecto_id.copy()
    fis = S.mw.notna() & S.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])
    for pid, g in S[fis].groupby("proyecto_id"):  # solo etapas físicas; SEIA conserva el id base
        v = np.sort(g.mw.unique())
        if len(v) < 2:
            continue
        cortes = [v[i] for i in range(1, len(v)) if v[i] - v[i - 1] > max(1.0, 0.15 * v[i - 1])]
        if not cortes:
            continue
        grupo = np.searchsorted(cortes, g.mw.values, side="right")
        # solo si las capacidades distintas conviven en un mismo mes (homónimos simultáneos);
        # si se suceden en el tiempo es una revisión de capacidad del mismo proyecto
        mm = pd.Series(g.mes.values).groupby(grupo).apply(set)
        conviven = any(len(mm.iloc[i] & mm.iloc[j]) for i in range(len(mm)) for j in range(i + 1, len(mm)))
        if not conviven:
            continue
        out.loc[g.index] = [pid if k == 0 else f"{pid}m{k}" for k in grupo]
        qa(g.mes.min()[:7], "homonimos_por_capacidad", "baja",
           f"'{g.nombre.iloc[0][:50]}' agrupaba capacidades {', '.join(f'{x:g}' for x in v[:6])} MW: separado en {len(cortes)+1}",
           proyecto=pid, accion="D21b")
    # filas sin MW quedan con el id base
    S = S.copy(); S["proyecto_id"] = out
    return S


def segmentar_ciclos(S):
    """D21: un mismo nombre puede corresponder a dos proyectos en el tiempo (nombre reutilizado, repotenciación o
    nueva etapa). Se abre un nuevo ciclo (id con sufijo -2, -3) si (a) después de figurar como nuevo en operación el
    proyecto reaparece en SEIA o construcción 3+ meses después, o (b) pasa más de 12 meses sin figurar en ningún reporte."""
    S = S.sort_values(["proyecto_id", "mes"]).copy()
    nuevos = []
    for pid, g in S.groupby("proyecto_id", sort=False):
        meses = sorted(g.mes.unique()); ciclo = 1; op_m = None; prev = None; asign = {}
        for m in meses:
            et = g[g.mes == m].etapa.map(ORDEN).max()
            if et >= 2:  # solo etapas físicas abren ciclos (las tablas SEIA solo muestran el mes de ingreso/aprobación)
                gap = mdiff(prev, m) if prev is not None else 0
                if gap > 12:
                    qa(m[:7], "intermitencia", "baja", f"{g.nombre.iloc[0][:55]}: {gap} meses sin figurar en etapas físicas",
                       proyecto=pid, accion="se mantiene como un mismo proyecto")
                if op_m is not None and et == 2 and mdiff(op_m, m) >= 3:
                    ciclo += 1
                    qa(m[:7], "nuevo_ciclo_mismo_nombre", "baja",
                       f"{g.nombre.iloc[0][:55]}: reaparece en construcción en {m[:7]} tras figurar en operación en {op_m[:7]}",
                       proyecto=pid, accion=f"se crea {pid}-{ciclo} (D21)")
                    op_m = None
            if et == 4 and op_m is None:
                op_m = m
                prev = m
            asign[m] = pid if ciclo == 1 else f"{pid}-{ciclo}"
        nuevos.append(g.mes.map(asign))
    S["proyecto_id"] = pd.concat(nuevos).reindex(S.index)
    return S


def compress(etap):
    out, prev = [], None
    for m, e in etap.items():
        if e != prev:
            out.append((m, e)); prev = e
    return out


TEC = [("bess", "BESS"), ("almacen", "BESS"), ("solar", "Solar"), ("fotovolt", "Solar"), ("eolic", "Eólica"),
       ("mini", "Minihidro"), ("hidro", "Hidro"), ("termic", "Térmica"), ("geoter", "Geotérmica"), ("otras", "Otras ERNC"),
       ("biomas", "Otras ERNC"), ("csp", "Solar CSP")]


def norm_tec(t):
    s = strip_acc(t).lower()
    for k, v in TEC:
        if k in s:
            return v
    return t.strip() or None


REG = {"arica": "Arica y Parinacota", "tarapac": "Tarapacá", "antofagasta": "Antofagasta", "atacama": "Atacama",
       "coquimbo": "Coquimbo", "valpara": "Valparaíso", "metropolitana": "Metropolitana", "santiago": "Metropolitana",
       "o'higgins": "O'Higgins", "ohiggins": "O'Higgins", "o higgins": "O'Higgins", "libertador": "O'Higgins", "maule": "Maule",
       "nuble": "Ñuble", "biobio": "Biobío", "bio bio": "Biobío", "bio-bio": "Biobío", "araucan": "La Araucanía",
       "los rios": "Los Ríos", "los lagos": "Los Lagos", "aysen": "Aysén", "magallanes": "Magallanes",
       "primera": "Tarapacá", "segunda": "Antofagasta", "tercera": "Atacama", "cuarta": "Coquimbo", "quinta": "Valparaíso",
       "sexta": "O'Higgins", "septima": "Maule", "octava": "Biobío", "novena": "La Araucanía", "decima": "Los Lagos"}


def norm_region(r):
    s = strip_acc(r).lower()
    hits = [v for k, v in REG.items() if k in s]
    if not hits:
        return r.strip() or None
    u = list(dict.fromkeys(hits))
    return u[0] if len(u) == 1 else " / ".join(u)


if __name__ == "__main__":
    geo = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "geo")
    S, P, CH, T, Q = build(sys.argv[1], sys.argv[2], geo)
    print("snapshots", len(S), "proyectos", len(P), "cambios COD", len(CH), "alertas QA", len(Q))
    print(Q.groupby(["tipo", "severidad"]).size())
