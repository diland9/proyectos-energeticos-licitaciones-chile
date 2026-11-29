"""Calcula las tablas de análisis a partir de la base (db/) y las deja en <salida>/.

Uso: python analisis.py <carpeta_db> <carpeta_salida>
"""
import sys, os, json
import numpy as np
import pandas as pd

DB, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
S = pd.read_csv(f"{DB}/snapshots.csv")
P = pd.read_csv(f"{DB}/proyectos.csv")
# normalizaciones de presentación
TIT_ALIAS = {"AES Chile": "AES Andes", "CIP": "Copenhagen Infrastructure Partners (CIP)"}
def tec_norm(t):
    t = str(t)
    if "bombeo" in t.lower(): return "Bombeo hidráulico"
    if "lfp" in t.lower() or "ferrofosfato" in t.lower(): return "BESS LFP"
    if "litio" in t.lower(): return "BESS Ión-Litio"
    return t
for D in (S, P):
    D["titular"] = D["titular"].replace(TIT_ALIAS)
    m = D.categoria == "almacenamiento"
    D.loc[m, "tecnologia"] = D.loc[m, "tecnologia"].map(tec_norm)
K = pd.read_csv(f"{DB}/kpis_mensuales.csv").sort_values("mes").reset_index(drop=True)
MESES = sorted(S.mes.unique())
ULT = MESES[-1]
res = {}

def agg(df, cols=("mw", "mwh", "inversion_usdmm")):
    return pd.Series({c: df[c].sum(min_count=1) for c in cols} | {"n": len(df)})

# ---------------- 1. Almacenamiento: stock por etapa y mes ----------------
A = S[S.categoria == "almacenamiento"]
st = A[A.etapa.isin(["pruebas", "construccion"])].groupby(["mes", "etapa"]).apply(agg).unstack("etapa")
st.columns = [f"{b}_{a}" for a, b in st.columns]
nuevo = A[A.etapa == "nuevo_en_operacion"].groupby("mes").apply(agg)
st["nuevo_op_mw"] = nuevo["mw"].reindex(st.index).fillna(0)
st["nuevo_op_mwh"] = nuevo["mwh"].reindex(st.index).fillna(0)
st["nuevo_op_n"] = nuevo["n"].reindex(st.index).fillna(0)
Kx = K.set_index("mes")
op = Kx["alm_operativo_mw"].copy()
# completa meses sin el dato con el mes anterior + nuevos en operación del mes
for i, m in enumerate(op.index):
    if pd.isna(op[m]) and i > 0:
        op[m] = op.iloc[i - 1] + st.loc[m, "nuevo_op_mw"]
st["operacion_mw"] = op
st["ejecucion_total_mw"] = Kx["alm_ejecucion_total_mw"]
st["declarado_cne_sin_obras_mw"] = (st.ejecucion_total_mw - st.operacion_mw - st.pruebas_mw - st.construccion_mw).clip(lower=0)
st["seia_eval_mw"] = Kx["seia_eval_alm_mw"]; st["seia_eval_mwh"] = Kx["seia_eval_alm_mwh"]
st["seia_eval_usdmm"] = Kx["seia_eval_alm_usdmm"]; st["seia_eval_n"] = Kx["seia_eval_alm_n"]
# aprobados acumulados (stand alone) que aún no aparecen en construcción/pruebas/operación
apr = A[A.etapa == "seia_aprobado"]
cum = []
for m in st.index:
    ids = set(apr[apr.mes <= m].proyecto_id)
    fis = set(A[(A.mes <= m) & A.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])].proyecto_id)
    sel = P[P.proyecto_id.isin(ids - fis)]
    cum.append((sel.mw.sum(), sel.mwh.sum(), sel.inversion_usdmm.sum(), len(sel)))
st[["aprobado_sin_construir_mw", "aprobado_sin_construir_mwh", "aprobado_sin_construir_usdmm", "aprobado_sin_construir_n"]] = cum
st["horas_construccion"] = st.construccion_mwh / st.construccion_mw
st["horas_pruebas"] = st.pruebas_mwh / st.pruebas_mw
st["usd_kw_construccion"] = st.construccion_inversion_usdmm * 1e6 / (st.construccion_mw * 1e3)
st["usd_kwh_construccion"] = st.construccion_inversion_usdmm * 1e6 / (st.construccion_mwh * 1e3)
st["meta_2030_mw"] = 6000
st["avance_meta_pct"] = st.operacion_mw / 6000 * 100
st = st.reset_index()
st.to_csv(f"{OUT}/alm_mensual.csv", index=False)
res["alm_mensual"] = st

# ---------------- 2. Inversión en construcción por categoría ----------------
C = S[S.etapa == "construccion"].groupby(["mes", "categoria"]).inversion_usdmm.sum().unstack().fillna(0)
C["total_tablas"] = C.sum(axis=1)
C["total_reporte"] = Kx["inv_construccion_usdmm"]
C["diferencia_reporte_vs_tablas"] = C.total_reporte - C.total_tablas
C["mw_gen_construccion"] = S[(S.etapa == "construccion") & (S.categoria == "generacion")].groupby("mes").mw.sum()
C["km_tx_construccion"] = S[(S.etapa == "construccion") & (S.categoria == "transmision")].groupby("mes").km.sum()
C = C.reset_index()
C.to_csv(f"{OUT}/inversion_mensual.csv", index=False)

# ---------------- 3. Tiempos: pruebas -> operación, y atrasos de COD ----------------
AP = P[P.categoria == "almacenamiento"].copy()
def mdiff(a, b):
    a = pd.to_datetime(a); b = pd.to_datetime(b)
    return (b.dt.year - a.dt.year) * 12 + (b.dt.month - a.dt.month)
AP["meses_en_pruebas"] = mdiff(AP.primer_mes_pruebas, AP.mes_entrada_operacion)
AP["pruebas_censurado"] = AP.primer_mes_pruebas == MESES[0]   # ya estaba en pruebas al inicio de la serie
tp = AP[AP.mes_entrada_operacion.notna() & AP.primer_mes_pruebas.notna()]
res["pruebas_mediana_meses_no_censurado"] = float(tp[~tp.pruebas_censurado].meses_en_pruebas.median()) if len(tp[~tp.pruebas_censurado]) else None
res["pruebas_media_meses_no_censurado"] = float(tp[~tp.pruebas_censurado].meses_en_pruebas.mean()) if len(tp[~tp.pruebas_censurado]) else None
res["pruebas_n_no_censurado"] = int((~tp.pruebas_censurado).sum())
# en pruebas hoy: meses acumulados
hoy_pr = AP[AP.estado_actual == "pruebas"].copy()
hoy_pr["meses_en_pruebas_hoy"] = mdiff(hoy_pr.primer_mes_pruebas, pd.Series([ULT] * len(hoy_pr), index=hoy_pr.index))
res["pruebas_hoy_mediana_meses"] = float(hoy_pr.meses_en_pruebas_hoy.median())
# atraso COD (construcción hoy)
for cat in ["almacenamiento", "generacion", "transmision"]:
    X = P[(P.categoria == cat) & (P.estado_actual == "construccion") & P.cod_primera.notna()].copy()
    X["atraso"] = mdiff(X.cod_primera, X.cod_ultima)
    X["cod_vencida"] = pd.to_datetime(X.cod_ultima) < pd.Timestamp(ULT)
    res[f"cod_{cat}"] = dict(n=len(X), pct_con_atraso=float((X.atraso > 0).mean() * 100),
                             atraso_medio_meses=float(X.atraso.mean()),
                             atraso_medio_atrasados=float(X[X.atraso > 0].atraso.mean()) if (X.atraso > 0).any() else 0,
                             mw_con_atraso=float(X[X.atraso > 0].mw.sum()), mw_total=float(X.mw.sum()))
# COD medio ponderado de la cartera en construcción, mes a mes (¿se aleja o se acerca?)
cd = S[(S.etapa == "construccion") & S.fecha_interconexion_iso.notna()].copy()
cd["cod_ord"] = pd.to_datetime(cd.fecha_interconexion_iso).map(lambda d: d.year * 12 + d.month - 1)
cd["mes_ord"] = pd.to_datetime(cd.mes).map(lambda d: d.year * 12 + d.month - 1)
cd["meses_a_cod"] = cd.cod_ord - cd.mes_ord
w = cd.groupby(["mes", "categoria"]).apply(lambda g: np.average(g.meses_a_cod, weights=g.mw.fillna(1).clip(lower=0.1))).unstack()
w.reset_index().to_csv(f"{OUT}/meses_a_cod_ponderado.csv", index=False)
# revisiones de COD mes a mes: proyectos cuya fecha se movió respecto del mes anterior
rev = []
cs = S[(S.etapa == "construccion") & S.fecha_interconexion_iso.notna()][["mes", "proyecto_id", "categoria", "mw", "fecha_interconexion_iso"]]
for i in range(1, len(MESES)):
    a = cs[cs.mes == MESES[i - 1]].set_index("proyecto_id"); b = cs[cs.mes == MESES[i]].set_index("proyecto_id")
    j = a.join(b, lsuffix="_a", rsuffix="_b", how="inner")
    d = mdiff(j.fecha_interconexion_iso_a, j.fecha_interconexion_iso_b)
    for cat in ["almacenamiento", "generacion"]:
        sel = j.categoria_b == cat
        rev.append(dict(mes=MESES[i], categoria=cat, n_comparables=int(sel.sum()),
                        n_postergados=int((d[sel] > 0).sum()), n_adelantados=int((d[sel] < 0).sum()),
                        mw_postergados=float(j.loc[sel & (d > 0), "mw_b"].sum()),
                        meses_postergacion_total=int(d[sel & (d > 0)].sum())))
pd.DataFrame(rev).to_csv(f"{OUT}/revisiones_cod.csv", index=False)

# ---------------- 4. Proyección de almacenamiento operativo ----------------
med_pr = res["pruebas_mediana_meses_no_censurado"] or 5
ult = pd.Timestamp(ULT)
def add_m(ts, k):
    k = int(round(k)); y = ts.year + (ts.month - 1 + k) // 12; m = (ts.month - 1 + k) % 12 + 1
    return pd.Timestamp(year=y, month=m, day=1)
ev = []
for _, r in AP[AP.estado_actual == "pruebas"].iterrows():
    ya = (ult.year - pd.Timestamp(r.primer_mes_pruebas).year) * 12 + ult.month - pd.Timestamp(r.primer_mes_pruebas).month
    falta = max(1, med_pr - ya)
    ev.append(dict(proyecto_id=r.proyecto_id, nombre=r.nombre, mw=r.mw, mwh=r.mwh, origen="pruebas",
                   mes_op_base=add_m(ult, falta), mes_op_conservador=add_m(ult, max(2, falta + 3))))
for _, r in AP[AP.estado_actual == "construccion"].iterrows():
    cod = pd.Timestamp(r.cod_ultima) if pd.notna(r.cod_ultima) else add_m(ult, 6)
    cod = max(cod, add_m(ult, 1))
    ev.append(dict(proyecto_id=r.proyecto_id, nombre=r.nombre, mw=r.mw, mwh=r.mwh, origen="construccion",
                   mes_op_base=add_m(cod, med_pr), mes_op_conservador=add_m(cod, med_pr + 4)))
EV = pd.DataFrame(ev)
EV.to_csv(f"{OUT}/proyeccion_eventos_alm.csv", index=False)
fechas = pd.date_range(ult, "2028-06-01", freq="MS")
base0 = st.operacion_mw.iloc[-1]
proj = pd.DataFrame({"mes": fechas})
for esc in ["base", "conservador"]:
    proj[esc] = [base0 + EV[EV[f"mes_op_{esc}"] <= f].mw.sum() for f in fechas]
proj["mes"] = proj.mes.dt.strftime("%Y-%m-%d")
proj.to_csv(f"{OUT}/proyeccion_alm.csv", index=False)
for esc in ["base", "conservador"]:
    hit = proj[proj[esc] >= 6000]
    res[f"meta6000_{esc}"] = hit.mes.iloc[0] if len(hit) else None
res["proyeccion_fin_2026"] = {e: float(proj[proj.mes == "2026-12-01"][e].iloc[0]) for e in ["base", "conservador"]}
res["proyeccion_fin_2027"] = {e: float(proj[proj.mes == "2027-12-01"][e].iloc[0]) for e in ["base", "conservador"]}
res["upside_aprobado_mw"] = float(st.aprobado_sin_construir_mw.iloc[-1])
res["upside_declarado_cne_mw"] = float(st.declarado_cne_sin_obras_mw.iloc[-1])
res["upside_seia_eval_mw"] = float(st.seia_eval_mw.iloc[-1])

# ---------------- 5. Foto actual almacenamiento (proyecto a proyecto) ----------------
foto = AP[AP.estado_actual.isin(["operacion", "pruebas", "construccion", "seia_aprobado", "seia_admitido"])].copy()
foto["etapa"] = foto.estado_actual.map({"operacion": "Operación (desde oct-25)", "pruebas": "Pruebas",
                                        "construccion": "Construcción", "seia_aprobado": "Aprobado SEIA",
                                        "seia_admitido": "Ingresado a SEIA"})
cols = ["proyecto_id", "nombre", "titular", "region", "comuna", "tecnologia", "mw", "mwh", "horas", "inversion_usdmm",
        "etapa", "mes_entrada_operacion", "primer_mes_pruebas", "primer_mes_construccion", "cod_primera", "cod_ultima",
        "atraso_cod_meses", "lat", "lon", "precision_geo", "historial"]
foto[cols].sort_values(["etapa", "mw"], ascending=[True, False]).to_csv(f"{OUT}/alm_foto_actual.csv", index=False)

import re as _re
gen_tc = set(zip(P[P.categoria == "generacion"].titular, P[P.categoria == "generacion"].comuna))
def _hib(r):
    if _re.search(r"pfv|fotovolt|solar|parque|h[ií]brido|eólic|planta", str(r.nombre).lower()) or (r.titular, r.comuna) in gen_tc:
        return "Híbrido (asociado a generación)"
    return "Stand-alone / sin asociación identificada"
foto["configuracion"] = foto.apply(_hib, axis=1)
foto[cols + ["configuracion"]].sort_values(["etapa", "mw"], ascending=[True, False]).to_csv(f"{OUT}/alm_foto_actual.csv", index=False)
apr_ids = set(A[A.etapa == "seia_aprobado"].proyecto_id)
fis_ids = set(A[A.etapa.isin(["construccion", "pruebas", "nuevo_en_operacion"])].proyecto_id)
res["seia_alm_aprobados_n"] = len(apr_ids); res["seia_alm_aprobados_a_construccion_n"] = len(apr_ids & fis_ids)
res["config_fisica_mw"] = foto[foto.etapa.isin(["Operación (desde oct-25)", "Pruebas", "Construcción"])].groupby("configuracion").mw.sum().to_dict()
# por región y etapa
reg = foto.groupby(["region", "etapa"]).mw.sum().unstack().fillna(0)
reg["total"] = reg.sum(axis=1)
reg.sort_values("total", ascending=False).reset_index().to_csv(f"{OUT}/alm_region_etapa.csv", index=False)
# por titular
tit = foto[foto.etapa.isin(["Operación (desde oct-25)", "Pruebas", "Construcción"])].groupby("titular").agg(
    mw=("mw", "sum"), mwh=("mwh", "sum"), inversion_usdmm=("inversion_usdmm", "sum"), n=("nombre", "size")).sort_values("mw", ascending=False)
tit.reset_index().to_csv(f"{OUT}/alm_titulares.csv", index=False)

# ---------------- 6. Generación: foto actual y mapa ----------------
GP = P[(P.categoria == "generacion") & P.estado_actual.isin(["operacion", "pruebas", "construccion", "seia_aprobado", "seia_admitido"])].copy()
GP["etapa"] = GP.estado_actual.map({"operacion": "Operación (desde oct-25)", "pruebas": "Pruebas", "construccion": "Construcción",
                                    "seia_aprobado": "Aprobado SEIA", "seia_admitido": "Ingresado a SEIA"})
GP[["proyecto_id", "nombre", "titular", "region", "comuna", "tecnologia", "mw", "inversion_usdmm", "etapa",
    "cod_ultima", "atraso_cod_meses", "lat", "lon", "precision_geo"]].to_csv(f"{OUT}/gen_foto_actual.csv", index=False)
gt = GP[GP.etapa.isin(["Pruebas", "Construcción"])].groupby(["tecnologia", "etapa"]).agg(mw=("mw", "sum"), inv=("inversion_usdmm", "sum")).unstack().fillna(0)
gt.columns = [f"{a}_{b}" for a, b in gt.columns]
gt.reset_index().to_csv(f"{OUT}/gen_tecnologia.csv", index=False)
# costo unitario por tecnología (construcción, último mes)
gc = S[(S.mes == ULT) & (S.categoria == "generacion") & (S.etapa == "construccion")].groupby("tecnologia").agg(mw=("mw", "sum"), inv=("inversion_usdmm", "sum"))
gc["usd_kw"] = gc.inv * 1e6 / (gc.mw * 1e3)
gc.reset_index().to_csv(f"{OUT}/gen_costo_unitario.csv", index=False)
# adiciones de capacidad de generación previstas por mes de COD (construcción) + pruebas
add = []
for _, r in P[(P.categoria == "generacion") & (P.estado_actual == "construccion")].iterrows():
    add.append(dict(tecnologia=r.tecnologia, mw=r.mw, mes=r.cod_ultima or ULT, origen="construccion"))
for _, r in P[(P.categoria == "generacion") & (P.estado_actual == "pruebas")].iterrows():
    add.append(dict(tecnologia=r.tecnologia, mw=r.mw, mes=add_m(ult, 2).strftime("%Y-%m-%d"), origen="pruebas"))
pd.DataFrame(add).to_csv(f"{OUT}/gen_adiciones_previstas.csv", index=False)

# ---------------- 7. SEIA: flujos y stock ----------------
seia = K[["mes", "seia_eval_gen_n", "seia_eval_gen_mw", "seia_eval_gen_usdmm", "seia_eval_alm_n", "seia_eval_alm_mw",
          "seia_eval_alm_mwh", "seia_eval_alm_usdmm", "aprob_gen_n", "aprob_gen_mw", "aprob_gen_usdmm",
          "aprob_gen_pct_con_almacenamiento"]]
seia.to_csv(f"{OUT}/seia_mensual.csv", index=False)
fl = S[S.etapa.isin(["seia_admitido", "seia_aprobado"])].groupby(["mes", "categoria", "etapa"]).agg(
    n=("nombre", "size"), mw=("mw", "sum"), mwh=("mwh", "sum"), usdmm=("inversion_usdmm", "sum")).reset_index()
fl.to_csv(f"{OUT}/seia_flujos.csv", index=False)

# ---------------- 8. Resumen numérico ----------------
last = st.iloc[-1]; first = st.iloc[0]
res["foto"] = dict(mes=ULT, operacion_mw=float(last.operacion_mw), pruebas_mw=float(last.pruebas_mw), pruebas_mwh=float(last.pruebas_mwh),
                   pruebas_n=int(last.pruebas_n), construccion_mw=float(last.construccion_mw), construccion_mwh=float(last.construccion_mwh),
                   construccion_n=int(last.construccion_n), construccion_usdmm=float(last.construccion_inversion_usdmm),
                   declarado_cne_mw=float(last.declarado_cne_sin_obras_mw), ejecucion_total=float(last.ejecucion_total_mw),
                   seia_eval_mw=float(last.seia_eval_mw), seia_eval_mwh=float(last.seia_eval_mwh), seia_eval_n=int(last.seia_eval_n),
                   aprobado_sin_construir_mw=float(last.aprobado_sin_construir_mw), aprobado_sin_construir_n=int(last.aprobado_sin_construir_n),
                   horas_construccion=float(last.horas_construccion), usd_kwh=float(last.usd_kwh_construccion), usd_kw=float(last.usd_kw_construccion))
res["inicio"] = dict(mes=MESES[0], operacion_mw=float(first.operacion_mw), pruebas_mw=float(first.pruebas_mw),
                     construccion_mw=float(first.construccion_mw), seia_eval_mw=float(first.seia_eval_mw),
                     horas_construccion=float(first.horas_construccion), usd_kwh=float(first.usd_kwh_construccion), usd_kw=float(first.usd_kw_construccion))
res["nuevo_op_12m_mw"] = float(st.nuevo_op_mw.iloc[1:].sum())
res["nuevo_op_12m_mwh"] = float(st.nuevo_op_mwh.iloc[1:].sum())
for k in ["alm_mensual"]:
    res.pop(k)
json.dump(res, open(f"{OUT}/resumen.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
