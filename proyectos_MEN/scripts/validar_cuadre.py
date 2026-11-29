"""Cuadre mensual: totales de las tablas extraídas vs cifras de la lámina 'Resumen' del mismo reporte.
Clasifica cada diferencia y la agrega a control_calidad.

Uso: python validar_cuadre.py <carpeta_db>
"""
import sys, os, sqlite3
import numpy as np, pandas as pd

D = sys.argv[1]
T = pd.read_csv(f"{D}/totales_tabla.csv"); K = pd.read_csv(f"{D}/kpis_mensuales.csv").set_index("mes")
pv = T.pivot_table(index="mes", columns=["categoria", "etapa"], values="mw", aggfunc="sum")
inv = T[T.etapa == "construccion"].groupby("mes").inversion_usdmm.sum()
def col(c, e): return pv[(c, e)] if (c, e) in pv.columns else pd.Series(dtype=float)

PARES = [  # (indicador, kpi, serie de tablas, tolerancia relativa)
    ("MW generación en construcción", "construccion_mw", col("generacion", "construccion"), 0.01),
    ("MW generación en pruebas", "pruebas_mw", col("generacion", "pruebas"), 0.01),
    ("MW nuevos en operación (generación)", "nuevas_op_mw", col("generacion", "nuevo_en_operacion"), 0.02),
    ("Inversión en construcción USD MM", "inv_construccion_usdmm", inv, 0.02),
]
rows = []
meses = sorted(set(K.index) | set(pv.index))
for ind, k, ser, tol in PARES:
    prev_k = None
    for i, m in enumerate(meses):
        kv = K[k].get(m, np.nan) if k in K else np.nan
        tv = ser.get(m, np.nan)
        kprev = K[k].get(meses[i - 1], np.nan) if i and k in K else np.nan
        tprev = ser.get(meses[i - 1], np.nan) if i else np.nan
        if pd.isna(kv) and pd.isna(tv):
            continue
        dif = tv - kv if pd.notna(kv) and pd.notna(tv) else np.nan
        rel = abs(dif) / kv if pd.notna(dif) and kv else np.nan
        if pd.isna(tv) and pd.notna(kv) and kv > 0:
            cl = "tabla_no_extraida"
        elif pd.isna(kv):
            cl = "sin_kpi_en_resumen"
        elif rel <= tol:
            cl = "ok"
        elif pd.notna(kprev) and kv == kprev and pd.notna(tprev) and abs(tv - tprev) > 1:
            cl = "resumen_desactualizado_en_fuente"
        elif pd.notna(tprev) and abs(tv - tprev) < 1 and pd.notna(kprev) and kv != kprev:
            cl = "tabla_desactualizada_en_fuente"
        else:
            cl = "diferencia_no_explicada"
        rows.append(dict(mes=m, indicador=ind, valor_resumen=kv, valor_tablas=tv, diferencia=dif,
                         diferencia_pct=round(rel * 100, 2) if pd.notna(rel) else np.nan, clasificacion=cl))
C = pd.DataFrame(rows)
C.to_csv(f"{D}/cuadre_kpis.csv", index=False)

# agregar a control de calidad
Q = pd.read_csv(f"{D}/control_calidad.csv")
Q = Q[~Q.tipo.str.startswith("cuadre_")]
acc = {"tabla_no_extraida": "revisar extracción", "resumen_desactualizado_en_fuente": "se usan las tablas (D20)",
       "tabla_desactualizada_en_fuente": "se usan las tablas tal como vienen; anotar", "diferencia_no_explicada": "revisar"}
sev = {"tabla_no_extraida": "alta", "diferencia_no_explicada": "media", "resumen_desactualizado_en_fuente": "baja",
       "tabla_desactualizada_en_fuente": "media"}
add = [dict(mes=r.mes[:7], tipo="cuadre_" + r.clasificacion, severidad=sev[r.clasificacion], proyecto=None,
            detalle=f"{r.indicador}: resumen {r.valor_resumen:,.0f} vs tablas {r.valor_tablas:,.0f} ({r.diferencia_pct}% dif.)",
            accion=acc[r.clasificacion]) for r in C.itertuples() if r.clasificacion in acc]
Q = pd.concat([Q, pd.DataFrame(add)], ignore_index=True)
Q.to_csv(f"{D}/control_calidad.csv", index=False)
Dd = pd.read_csv(f"{D}/decisiones.csv")
if "D20" not in set(Dd.codigo):
    Dd = pd.concat([Dd, pd.DataFrame([dict(codigo="D20",
        regla="Cuando la lámina 'Resumen' repite la cifra del mes anterior y las tablas sí cambian, se considera el resumen desactualizado y se usan las tablas.",
        justificacion="Ocurre p.ej. en jul-2021, mar-2024, oct-2024 y jul-2025: el resumen es idéntico al mes previo mientras las tablas por proyecto reflejan altas y bajas.",
        impacto="Las series agregadas de la base se construyen desde las tablas por proyecto.")])])
    Dd.to_csv(f"{D}/decisiones.csv", index=False)
con = sqlite3.connect(f"{D}/base_energia_chile_v2.sqlite")
for n, df in [("cuadre_kpis", C), ("control_calidad", Q), ("decisiones", Dd), ("kpis_mensuales", K.reset_index())]:
    df.to_sql(n, con, if_exists="replace", index=False)
con.close()
print(C.groupby(["indicador", "clasificacion"]).size().unstack(fill_value=0))
print(C[~C.clasificacion.isin(["ok", "sin_kpi_en_resumen"])].to_string())
