"""Construye / actualiza la base de datos de proyectos de energía a partir de los
"Reportes de proyectos en Construcción e Inversión en el Sector Energía" (Ministerio de Energía).

Uso:
    python build_db.py <carpeta_con_pdfs> <carpeta_salida>

Para actualizar mes a mes basta con dejar el nuevo PDF en la carpeta y volver a correr el script:
toda la base se reconstruye de forma determinística a partir de los PDFs.
"""
import sys, os, re, json, glob, sqlite3, unicodedata, datetime as dt
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_tables import extract
from extract_kpis import kpis

MESES = {m: i + 1 for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
     "septiembre", "octubre", "noviembre", "diciembre"])}
MES_ABR = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8,
           "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dic": 12}

HEADER_MAP = {
    "n": "n", "nombre": "nombre", "titular": "titular", "region": "region", "comuna": "comuna",
    "sistema": "sistema", "tipo": "tipo_evaluacion", "tecnologia": "tecnologia",
    "capacidad mw neto": "mw", "capacidad sistema de almacenamiento (mw)": "mw",
    "energia almacenada mwh": "mwh", "energia almacenada (mwh)": "mwh",
    "inversion usd mm": "inversion_usdmm", "inversion usd mm total": "inversion_usdmm",
    "fecha estimada de interconexion": "fecha_interconexion",
    "0echa estimada de interconexion": "fecha_interconexion",
    "voltaje kv": "kv", "longitud km": "km", "potencia mva": "mva",
    "dias habiles de tramitacion": "dias_tramitacion", "rca": "rca",
    "conexion a la red": "conexion_red",
    "potencia de generacion de h2v (mw)": "mw_h2v",
    "potencia de generacion de energia (mw)": "mw",
    "produccion anual h2 maxima (ton/ano)": "ton_h2_ano",
}
NUMERIC = ["mw", "mwh", "inversion_usdmm", "kv", "km", "mva", "dias_tramitacion", "mw_h2v", "ton_h2_ano"]


def strip_acc(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm_header(h):
    return re.sub(r"\s+", " ", strip_acc(h).lower()).strip()


def to_num(s):
    if s is None:
        return None
    s = str(s).strip().replace("*", "")
    if s in ("", "-", "–"):
        return None
    # kV "2x220" o "220/110" -> primer número
    m = re.match(r"^\d+x(\d+)", s)
    if m:
        s = m.group(1)
    s = re.split(r"[/ ]", s)[0]
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def parse_fecha(s):
    if not s:
        return None
    m = re.match(r"([a-zA-Z]+)[-\s/]*(\d{2,4})", s.strip().lower())
    if not m:
        return None
    mo = MES_ABR.get(m.group(1)[:4]) or MES_ABR.get(m.group(1)[:3])
    if not mo:
        return None
    y = int(m.group(2))
    y = y + 2000 if y < 100 else y
    return f"{y:04d}-{mo:02d}-01"


def mes_de_reporte(path):
    with open(path, "rb"):
        pass
    import subprocess
    t = subprocess.run(["pdftotext", "-l", "1", path, "-"], capture_output=True, text=True).stdout
    m = re.search(r"mes de ([a-záéíóú]+) de (\d{4})", t.lower())
    return dt.date(int(m.group(2)), MESES[strip_acc(m.group(1))], 1)


def clasificar(titulo, header, tablas_mes):
    t = strip_acc(titulo).lower()
    h = " ".join(norm_header(x) for x in header)
    if "hidrogeno" in t:
        cat = "hidrogeno"
    elif "transmision" in t:
        cat = "transmision"
    elif "almacenamiento" in t or "energia almacenada" in h:
        cat = "almacenamiento"
    else:
        cat = "generacion"
    if "operacion" in t:
        etapa = "nuevo_en_operacion"
    elif "pruebas" in t:
        etapa = "pruebas"
    elif "construccion" in t:
        etapa = "construccion"
    elif "admitid" in t:
        etapa = "seia_admitido"
    elif "aprobad" in t:
        etapa = "seia_aprobado"
    else:
        etapa = "otro"
    return cat, etapa


def parse_rows(tb):
    rows = tb["rows"]
    hi = next((i for i, r in enumerate(rows) if r and norm_header(r[0]) == "n"), None)
    if hi is None:
        return [], []
    header = rows[hi]
    cols = [HEADER_MAP.get(norm_header(x), norm_header(x) or f"c{j}") for j, x in enumerate(header)]
    out = []
    for r in rows[hi + 1:]:
        if any("total" in (c or "").lower() for c in r):
            continue
        rec = dict(zip(cols, r))
        nval = (rec.get("n") or "").strip()
        if not nval.isdigit():
            if out and not any(to_num(rec.get(k)) for k in ("mw", "km", "inversion_usdmm")):
                for k in ("nombre", "titular", "region", "comuna"):
                    if rec.get(k):
                        out[-1][k] = (out[-1].get(k, "") + " " + rec[k]).strip()
            continue
        out.append(rec)
    return header, out


ALIAS_RE = re.compile(r"\((?:ex[\s\-\.]*|ex-)([^)]*)\)", re.I)


def norm_nombre(s):
    s = strip_acc(s or "").lower()
    s = re.sub(r"[\"“”'’]", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\b(proyecto|parque|planta|central|pfv|pe|ps|ni|pmg|pmgd|de|del|la|el|los|las|y|sistema|almacenamiento|energia|solar|fotovoltaico|fotovoltaica)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def nombres_de(nombre):
    base = ALIAS_RE.sub("", nombre or "").strip()
    alias = [a.strip() for a in ALIAS_RE.findall(nombre or "")]
    return [n for n in [base] + alias if n]


class UF:
    def __init__(self):
        self.p = {}

    def f(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


def _nk(x):
    x = strip_acc(str(x or "")).lower()
    x = re.sub(r"\(.*?\)", "", x)
    x = re.sub(r"^region (de |del )?", "", x)
    return re.sub(r"[^a-z0-9]+", " ", x).strip()


def geocode(P, geo_dir, out_dir):
    import geopandas as gpd
    from rapidfuzz import process, fuzz
    com = gpd.read_file(os.path.join(geo_dir, "comunas.geojson"))
    reg = gpd.read_file(os.path.join(geo_dir, "regiones.geojson"))
    comp = com.to_crs(32719)
    pts = comp.representative_point().to_crs(4326)
    com["lon"], com["lat"] = pts.x, pts.y
    regp = reg.to_crs(32719).representative_point().to_crs(4326)
    reg["lon"], reg["lat"] = regp.x, regp.y
    reg["k"] = reg["name"].map(_nk)
    com["k"] = com["name"].map(_nk)
    alias_reg = {"metropolitana": "metropolitana de santiago", "o higgins": "libertador general bernardo o higgins",
                 "bio bio": "biobio", "aysen": "aysen del general carlos ibanez del campo",
                 "magallanes": "magallanes y de la antartica chilena", "araucania": "la araucania"}
    def find_reg(r):
        k = _nk(re.split(r"\s*[-–,/]\s*", str(r))[0])
        k = alias_reg.get(k, k)
        m = process.extractOne(k, reg["k"].tolist(), scorer=fuzz.token_set_ratio)
        return reg.iloc[reg["k"].tolist().index(m[0])] if m and m[1] >= 80 else None
    rows = []
    for _, p in P.iterrows():
        rg = find_reg(p.region) if p.region else None
        lat = lon = code = None; prec = None; cname = None
        if p.comuna:
            k = _nk(re.split(r"\s*[-–,/;]\s*|\s+y\s+", str(p.comuna))[0])
            cand = com if rg is None else com[com["region"] == rg["code"]]
            if len(cand) == 0:
                cand = com
            m = process.extractOne(k, cand["k"].tolist(), scorer=fuzz.ratio)
            if m and m[1] >= 80:
                c = cand.iloc[cand["k"].tolist().index(m[0])]
                lat, lon, code, cname, prec = c.lat, c.lon, c.code, c["name"], "comuna"
        if lat is None and rg is not None:
            lat, lon, prec = rg.lat, rg.lon, "region"
        rows.append(dict(lat=lat, lon=lon, cod_comuna=code, comuna_bcn=cname,
                         cod_region=(rg["code"] if rg is not None else None), precision_geo=prec))
    G = pd.DataFrame(rows, index=P.index)
    P = pd.concat([P, G], axis=1)
    # coordenadas manuales (más precisas) si existen: proyecto_id,lat,lon,fuente
    man = os.path.join(out_dir, "coordenadas_manual.csv")
    if os.path.exists(man):
        M = pd.read_csv(man)
        for _, m in M.iterrows():
            sel = P.proyecto_id == m.proyecto_id
            P.loc[sel, ["lat", "lon"]] = [m.lat, m.lon]
            P.loc[sel, "precision_geo"] = "manual: " + str(m.get("fuente", ""))
    else:
        pd.DataFrame(columns=["proyecto_id", "nombre", "lat", "lon", "fuente"]).to_csv(man, index=False)
    return P


def mejor_nombre(ns):
    vc = ns.value_counts()
    limpios = [n for n in vc.index if not re.search(r"[a-záéíóúñ][A-ZÁÉÍÓÚÑ][a-z]", n)]
    return (limpios or list(vc.index))[0]


def build(pdf_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    pdfs = sorted(glob.glob(os.path.join(pdf_dir, "*.pdf")))
    snaps, kp = [], []
    for p in pdfs:
        mes = mes_de_reporte(p)
        cache = os.path.join(out_dir, "cache", os.path.basename(p) + ".json")
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        if os.path.exists(cache):
            tabs = json.load(open(cache))
        else:
            tabs = extract(p)
            json.dump(tabs, open(cache, "w"), ensure_ascii=False)
        k = kpis(p)
        k["mes"] = mes.isoformat()
        k["archivo"] = os.path.basename(p)
        kp.append(k)
        clasif = []
        for tb in tabs:
            header, recs = parse_rows(tb)
            if not header:
                continue
            cat, etapa = clasificar(tb["titulo"], header, tabs)
            clasif.append((tb, cat, etapa, recs))
        # Corrección de rótulo: en algunos meses la tabla de nuevos BESS en operación aparece
        # rotulada como "en pruebas" y numerada antes que las centrales en pruebas.
        gen_pr = [tb["tabla"] for tb, c, e, _ in clasif if c == "generacion" and e == "pruebas"]
        fixed = []
        for tb, c, e, recs in clasif:
            if c == "almacenamiento" and e == "pruebas" and gen_pr and tb["tabla"] < min(gen_pr):
                e = "nuevo_en_operacion"
            fixed.append((tb, c, e, recs))
        for tb, c, e, recs in fixed:
            for r in recs:
                d = dict(mes=mes.isoformat(), categoria=c, etapa=e, tabla=tb["tabla"],
                         pagina=tb["pagina"], titulo_tabla=tb["titulo"])
                for kk, v in r.items():
                    if kk in ("n",):
                        continue
                    d[kk] = v
                for kk in NUMERIC:
                    if kk in d:
                        d[kk] = to_num(d[kk])
                if d.get("fecha_interconexion"):
                    d["fecha_interconexion_iso"] = parse_fecha(d["fecha_interconexion"])
                snaps.append(d)
    S = pd.DataFrame(snaps)
    K = pd.DataFrame(kp).sort_values("mes")
    # correcciones de lectura conocidas (separador de miles perdido)
    for c in ["seia_eval_gen_mw", "cap_total_mw"]:
        if c in K:
            K.loc[K[c] < 100, c] = K.loc[K[c] < 100, c] * 1000

    # ---------- identidad de proyectos ----------
    uf = UF()
    S["nombre"] = S["nombre"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip()
    keys = []
    for _, r in S.iterrows():
        ks = [f"{r.categoria}|{norm_nombre(n)}" for n in nombres_de(r.nombre)]
        ks = [k for k in ks if k.split("|")[1]]
        for k in ks[1:]:
            uf.u(k, ks[0])
        keys.append(ks[0] if ks else f"{r.categoria}|{norm_nombre(r.nombre)}")
    S["_k"] = keys
    # 2ª pasada: nombres muy parecidos, misma categoría, región y capacidad (±2 MW) -> mismo proyecto
    from rapidfuzz import fuzz
    reps = S.assign(_r=[uf.f(k) for k in keys]).groupby("_r").agg(
        cat=("categoria", "first"), reg=("region", "first"), mw=("mw", "median"),
        nom=("nombre", lambda x: norm_nombre(ALIAS_RE.sub("", x.iloc[-1])))).reset_index()
    for (_, g) in reps.groupby(["cat", "reg"]):
        rr = g.to_dict("records")
        for i in range(len(rr)):
            for j in range(i + 1, len(rr)):
                a_, b_ = rr[i], rr[j]
                mw_ok = (pd.notna(a_["mw"]) and pd.notna(b_["mw"]) and abs(a_["mw"] - b_["mw"]) <= 2) or \
                        (pd.isna(a_["mw"]) and pd.isna(b_["mw"]))
                if mw_ok and \
                        (fuzz.token_set_ratio(a_["nom"], b_["nom"]) >= 92 or
                         (len(a_["nom"]) > 6 and len(b_["nom"]) > 6 and
                          (a_["nom"] in b_["nom"] or b_["nom"] in a_["nom"]))):
                    uf.u(a_["_r"], b_["_r"])
    S["proyecto_id"] = [uf.f(k) for k in keys]
    ids = {k: f"P{i:04d}" for i, k in enumerate(sorted(S["proyecto_id"].unique()), 1)}
    S["proyecto_id"] = S["proyecto_id"].map(ids)
    S = S.drop(columns=["_k"])

    # ---------- maestro de proyectos ----------
    orden = {"seia_admitido": 0, "seia_aprobado": 1, "construccion": 2, "pruebas": 3, "nuevo_en_operacion": 4}
    ult = S["mes"].max()
    P = []
    for pid, g in S.sort_values("mes").groupby("proyecto_id"):
        last = g.iloc[-1]
        fis = g[g.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])]
        op = g[g.etapa == "nuevo_en_operacion"]
        # estado actual
        if len(op):
            estado = "operacion"
            mes_op = op.mes.min()
        else:
            mes_op = None
            le = g[g.mes == g.mes.max()]
            estado = max(le.etapa, key=lambda e: orden.get(e, -1))
            if g.mes.max() < ult and estado in ("construccion", "pruebas"):
                estado = f"no_reportado_desde_{g.mes.max()[:7]}"
        cods = g.dropna(subset=["fecha_interconexion_iso"]) if "fecha_interconexion_iso" in g else g.iloc[0:0]
        ref = fis.iloc[-1] if len(fis) else last
        rec = dict(
            proyecto_id=pid, nombre=mejor_nombre(g.nombre), categoria=last.categoria, titular=ref.get("titular"),
            region=ref.get("region"), comuna=ref.get("comuna"), sistema=ref.get("sistema"),
            tecnologia=ref.get("tecnologia"),
            mw=ref.get("mw"), mwh=ref.get("mwh"),
            horas=(ref.get("mwh") / ref.get("mw")) if ref.get("mw") and ref.get("mwh") else None,
            inversion_usdmm=g["inversion_usdmm"].dropna().iloc[-1] if g["inversion_usdmm"].notna().any() else None,
            km=ref.get("km"), kv=ref.get("kv"),
            estado_actual=estado,
            primer_mes=g.mes.min(), ultimo_mes=g.mes.max(),
            mes_seia_admitido=g[g.etapa == "seia_admitido"].mes.min() if (g.etapa == "seia_admitido").any() else None,
            mes_seia_aprobado=g[g.etapa == "seia_aprobado"].mes.min() if (g.etapa == "seia_aprobado").any() else None,
            primer_mes_construccion=g[g.etapa == "construccion"].mes.min() if (g.etapa == "construccion").any() else None,
            primer_mes_pruebas=g[g.etapa == "pruebas"].mes.min() if (g.etapa == "pruebas").any() else None,
            mes_entrada_operacion=mes_op,
            cod_primera=cods.fecha_interconexion_iso.iloc[0] if len(cods) else None,
            cod_ultima=cods.fecha_interconexion_iso.iloc[-1] if len(cods) else None,
            meses_reportado=g.mes.nunique(),
            historial=" → ".join(f"{m[:7]}:{e}" for m, e in g.groupby("mes").etapa.agg(lambda x: max(x, key=lambda e: orden.get(e, -1))).items()),
        )
        if rec["cod_primera"] and rec["cod_ultima"]:
            a = dt.date.fromisoformat(rec["cod_primera"]); b = dt.date.fromisoformat(rec["cod_ultima"])
            rec["atraso_cod_meses"] = (b.year - a.year) * 12 + b.month - a.month
        P.append(rec)
    P = pd.DataFrame(P)

    # ---------- geocodificación (centroide de comuna, cartografía BCN) ----------
    P = geocode(P, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "geo"), out_dir)

    # ---------- salida ----------
    con = sqlite3.connect(os.path.join(out_dir, "base_energia_chile.sqlite"))
    S.to_sql("snapshots", con, if_exists="replace", index=False)
    P.to_sql("proyectos", con, if_exists="replace", index=False)
    K.to_sql("kpis_mensuales", con, if_exists="replace", index=False)
    con.close()
    S.to_csv(os.path.join(out_dir, "snapshots.csv"), index=False)
    P.to_csv(os.path.join(out_dir, "proyectos.csv"), index=False)
    K.to_csv(os.path.join(out_dir, "kpis_mensuales.csv"), index=False)
    return S, P, K


if __name__ == "__main__":
    S, P, K = build(sys.argv[1], sys.argv[2])
    print("snapshots", len(S), "proyectos", len(P), "meses", K.mes.nunique())
