"""Base de contratos de suministro regulado (licitaciones CNE) — vigentes a nov-2026.
Construye: bloques (energía/año, inicio, fin, estado), precios vigentes por suministrador (ITD PNP jul-2026),
serie anual de energía contratada por proceso 2026-2045 cuadrada contra Tabla 4.2.B del Informe Final CNE 2026,
demanda regulada proyectada (Tabla 3.17A) y registro de decisiones.
Uso: python licitaciones_db.py <carpeta_salida>"""
import sys, os, io
import pandas as pd, numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "salidas")
D = os.path.join(OUT, "datos"); os.makedirs(D, exist_ok=True)
Y = list(range(2026, 2046))

# ---------- 1. Bloques vigentes (GWh/año, bloque total = componente base + variable) ----------
# fuente_e: RCN = 'Resumen-Contratos-y-Necesidades_ITF-Licitaciones-2026.xlsx' (CNE); IF = Informe Final Licitaciones 2026 (CNE)
B = [
 # id, ley, proceso, bloque, suministradores, inicio, fin, gwh_adj, gwh_vig, estado, fuente
 ("L08", "20.018", "2008/01", "BS1 (Emel-SING)", "E-CL (hoy Engie)", 2012, 2026, 2530, 2530, "Vigente", "RCN hoja Contratos Ley 20.018"),
 ("L10a", "20.018", "2010/01", "BS4-BS6 (Chilquinta)", "Puyehue, Panguipulli, Endesa (hoy Enel Generación)", 2013, 2026, 715, 715, "Vigente", "RCN hoja Contratos Ley 20.018"),
 ("L10b", "20.018", "2010/01", "BS1 (Enel Distribución)", "Endesa (hoy Enel Generación)", 2014, 2027, 1485, 1485, "Vigente", "RCN hoja Contratos Ley 20.018"),
 ("L13a", "20.018", "2013/03-2", "BS1 A-C", "Carén, ERNC-1, Chungungo, Cerro El Morado, SPV P4", 2016, 2030, 335, 335, "Vigente", "RCN hoja Lic 2013.03-2 (Total adjudicado)"),
 ("L13b", "20.018", "2013/03-2", "BS2 A-C", "San Juan, Pelumpén, Santiago Solar", 2017, 2031, 620, 620, "Vigente", "RCN hoja Lic 2013.03-2"),
 ("L13c", "20.018", "2013/03-2", "BS3", "E-CL/Engie (5.040 GWh), Acciona, Carén, San Juan", 2018, 2032, 6000, 6000, "Vigente", "RCN; DF 29-may-2026 (Engie 5.040 GWh)"),
 ("L13d", "20.018", "2013/03-2", "BS4", "El Campesino (Colbún/AME), Abengoa (Cerro Dominador), Norvind", 2019, 2033, 5000, 5000, "Vigente", "RCN hoja Lic 2013.03-2"),
 ("N1502", "20.805", "2015/02", "BS4 A-C", "Aela, Cabo Leones I, SCB II, Amunche, Abengoa", 2017, 2036, 1091, 1091, "Vigente", "RCN hoja Lic 2015.02"),
 ("N1501a", "20.805", "2015/01", "BS1 + BS2 A-C", "Condor, Huemul, OPDE, WPD, Cabo Leones I/II/III, Besalco", 2021, 2040, 5280, 4626, "Vigente (654 GWh terminados)", "RCN hoja Lic 2015.01; IF §4"),
 ("N1501b", "20.805", "2015/01", "BS3", "Enel Generación, Acciona, Aela, Sonnedix-Cox, WPD Duqueco", 2022, 2041, 7150, 6864, "Vigente (286 GWh terminados)", "RCN hoja Lic 2015.01; IF §4"),
 ("N1701", "20.805", "2017/01", "BS1", "Enel Generación, Punta de Talca, Cox, Sonnedix-Cox", 2024, 2043, 2200, 1520, "Vigente (680 GWh terminados)", "RCN hoja Lic 2017.01; IF §4"),
 ("N2101", "20.805", "2021/01", "BS1 A-C", "OPDE, Sonnedix, Canadian Solar, San Andrés, Racó", 2026, 2040, 2310, 0, "Terminado / en término o arbitraje (100%)", "IF §4; Mesas de Trabajo ene-2026"),
 ("N2201", "20.805", "2022/01", "BS1", "FRV Development (651), Zapaleri (126)", 2027, 2041, 777, 0, "Terminado / incumplimiento (100%)", "IF §4"),
 ("N2301a", "20.805", "2023/01", "BS1", "Enel Generación (mix existente)", 2027, 2046, 1500, 1500, "Adjudicado, inicia 2027", "RCN hoja Lic 2023.01"),
 ("N2301b", "20.805", "2023/01", "BS2", "Enel Generación (mix existente)", 2028, 2047, 2100, 2100, "Adjudicado, inicia 2028", "RCN hoja Lic 2023.01"),
 ("N2501", "20.805", "2025/01", "BS1", "Enel Generación", 2027, 2030, 3360, 3360, "Adjudicado, inicia 2027", "RCN hoja Lic 2025.01"),
 ("N2502", "20.805", "2025/02", "BS1 Z1-Z3 (corto plazo)", "Enel Generación", 2026, 2026, 1470, 1470, "Vigente (corto plazo)", "RCN hoja Lic 2025.02"),
]
blq = pd.DataFrame(B, columns=["id", "ley", "proceso", "bloque", "suministradores", "inicio", "fin", "gwh_adjudicado", "gwh_vigente", "estado", "fuente"])

# ---------- 2. Precios adjudicados (nominal, promedio del proceso) ----------
PA = pd.DataFrame([
 ("2006/01", 2006, 53.1), ("2006/02", 2007, 61.2), ("2008/01", 2008, 103.8), ("2010/01", 2010, 90.3), ("2012/01", 2012, 131.4),
 ("2013/01", 2013, 128.9), ("2013/03-2", 2014, 108.4), ("2015/02", 2015, 79.36), ("2015/01", 2016, 47.6), ("2017/01", 2017, 32.5),
 ("2021/01", 2021, 23.8), ("2022/01", 2022, 37.38), ("2023/01", 2024, 56.68), ("2025/01", 2025, 64.499), ("2025/02", 2025, 98.699)],
 columns=["proceso", "anio_adjudicacion", "precio_adj_usd_mwh"])
PA["fuente"] = "CNE, Informe Mesas de Trabajo Licitaciones (ene-2026), Gráfico I; 2025/02: resultado CNE"

# ---------- 3. Precios vigentes por suministrador: ITD PNP julio 2026, Tabla 3 (PNELP en punto de oferta) ----------
ITD = """proceso;bloque;suministrador;titular_hoy;pnelp
2008/01;BS1;E-CL (fila sin nombre, bloque BBE-CL);Engie;120.382
2010/01 CHL;BS1;ENDESA;Enel Generación;117.918
2010/01 CHQ;BS4;PUYEHUE;Puyehue;129.902
2010/01 CHQ;BS4;PANGUIPULLI;Panguipulli;132.129
2010/01 CHQ;BS4;ENDESA;Enel Generación;117.983
2010/01 CHQ;BS5;PUYEHUE;Puyehue;129.160
2010/01 CHQ;BS5;ENDESA;Enel Generación;116.686
2010/01 CHQ;BS6;PANGUIPULLI;Panguipulli;130.645
2010/01 CHQ;BS6;ENDESA;Enel Generación;116.038
2013/03-2;BS1A;Empresa Eléctrica Carén S.A.;Carén;151.583
2013/03-2;BS1A;Empresa Eléctrica ERNC-1 SpA.;ERNC-1;150.048
2013/03-2;BS1B;Chungungo S.A.;Chungungo (Quilapilún);121.391
2013/03-2;BS1B;Empresa Eléctrica ERNC-1 SpA.;ERNC-1;163.541
2013/03-2;BS1B;Energía Cerro El Morado S.A.;Cerro El Morado;159.002
2013/03-2;BS1B;SPV P4 S.A.;SPV P4;134.035
2013/03-2;BS2A;San Juan SpA.;San Juan (eólico);137.279
2013/03-2;BS2B;Pelumpén S.A.;Pelumpén;115.935
2013/03-2;BS2B;Santiago Solar S.A.;Santiago Solar;108.954
2013/03-2;BS3;ACCIONA;Acciona;131.564
2013/03-2;BS3;Empresa Eléctrica Carén S.A.;Carén;149.156
2013/03-2;BS3;San Juan SpA.;San Juan (eólico);140.791
2013/03-2;BS3;E-CL (fila sin nombre, bloque BBE-CL);Engie;135.152
2013/03-2;BS4;El Campesino;El Campesino (GNL);133.753
2013/03-2;BS4;Abengoa;Cerro Dominador (CSP);156.613
2013/03-2;BS4;Norvind;Norvind (Totoral);154.431
2015/02;BS4A;Aela Generación S.A.;Aela;108.567
2015/02;BS4A;Consorcio Abengoa;Cerro Dominador;132.762
2015/02;BS4A;Ibereolica Cabo Leones I S.A.;Ibereólica;116.338
2015/02;BS4B;SCB II SpA;SCB II (Luz del Norte);92.580
2015/02;BS4B;Amunche Solar SpA;Amunche;88.758
2015/02;BS4C;Ibereolica Cabo Leones I S.A.;Ibereólica;130.025
2015/01;BS1;CONDOR ENERGÍA (C° Tigre);Condor;57.228
2015/01;BS1;CONDOR ENERGÍA (Tchamma);Condor;54.167
2015/01;BS1;HUEMUL ENERGÍA (Caman);Huemul;52.999
2015/01;BS1;HUEMUL ENERGÍA (Coihue);Huemul;53.829
2015/01;BS1;OPDENERGY;OPDE;52.015
2015/01;BS2;CONDOR ENERGÍA (Esperanza);Condor;58.899
2015/01;BS2;WPD MALLECO;WPD;64.846
2015/01;BS2;WPD NEGRETE;WPD;64.849
2015/01;BS2;IBEREÓLICA CABO LEONES II;Ibereólica;64.543
2015/01;BS2A;WPD MALLECO;WPD;80.425
2015/01;BS2A;PARQUE EÓLICO CABO LEONES I;Ibereólica;86.061
2015/01;BS2A;IBEREÓLICA CABO LEONES III;Ibereólica;83.329
2015/01;BS2C;WPD DUQUECO (Sta Fe);WPD;95.584
2015/01;BS2C;PARQUE EÓLICO CABO LEONES I;Ibereólica;98.082
2015/01;BS2C;BESALCO;Besalco;96.990
2015/01;BS3;ENEL GENERACIÓN;Enel Generación;69.312
2015/01;BS3;Acciona;Acciona;74.989
2015/01;BS3;Aela Generación S.A.;Aela;63.726
2015/01;BS3;SONNEDIX COX;Sonnedix-Cox;72.020
2015/01;BS3;WPD DUQUECO (Duqueco);WPD;74.409
2017/01;BS1;Parque Eólico Punta de Talca SpA;Punta de Talca;45.273
2017/01;BS1;Enel Generación Chile S.A.;Enel Generación;46.045
2017/01;BS1;Cox Energía SpA;Cox;45.704
2017/01;BS1;Sonnedix Cox Energy Chile SpA;Sonnedix-Cox;48.463
2025/02;BS1Z2;Enel Generación Chile S.A.;Enel Generación;88.000
2025/02;BS1Z3;Enel Generación Chile S.A.;Enel Generación;88.000"""
pv = pd.read_csv(io.StringIO(ITD), sep=";")
FIN = {"2008/01": 2026, "2010/01 CHL": 2027, "2010/01 CHQ": 2026, "2015/02": 2036, "2017/01": 2043, "2025/02": 2026}
F13 = {"BS1": 2030, "BS2": 2031, "BS3": 2032, "BS4": 2033}
def fin(r):
    if r.proceso == "2013/03-2": return F13[r.bloque[:3]]
    if r.proceso == "2015/01": return 2041 if r.bloque == "BS3" else 2040
    return FIN[r.proceso]
pv["fin_contrato"] = pv.apply(fin, axis=1)
pv["fuente"] = "CNE, ITD Precio de Nudo Promedio julio 2026, Tabla 3 (PNELP US$/MWh indexado, punto de oferta)"

# ---------- 4. Precio representativo por bloque (para serie de precio medio) ----------
def rep(ids):
    return pv[ids].pnelp.mean()
pr = {
 "L08": 120.382, "L10b": 117.918,
 "L10a": pv[pv.proceso == "2010/01 CHQ"].pnelp.mean(),
 "L13a": pv[(pv.proceso == "2013/03-2") & pv.bloque.str.startswith("BS1")].pnelp.mean(),
 "L13b": pv[(pv.proceso == "2013/03-2") & pv.bloque.str.startswith("BS2")].pnelp.mean(),
 "L13c": (5040 * 135.152 + 960 * pv[(pv.proceso == "2013/03-2") & (pv.bloque == "BS3") & (pv.titular_hoy != "Engie")].pnelp.mean()) / 6000,
 "L13d": pv[(pv.proceso == "2013/03-2") & (pv.bloque == "BS4")].pnelp.mean(),
 "N1502": pv[pv.proceso == "2015/02"].pnelp.mean(),
 "N1501a": pv[(pv.proceso == "2015/01") & (pv.bloque != "BS3")].pnelp.mean(),
 "N1501b": pv[(pv.proceso == "2015/01") & (pv.bloque == "BS3")].pnelp.mean(),
 "N1701": pv[pv.proceso == "2017/01"].pnelp.mean(),
 "N2101": 23.8, "N2201": 37.38, "N2301a": 56.68, "N2301b": 56.68, "N2501": 64.499, "N2502": 88.0}
# Calibración (decisión L09): ponderados por energía publicados por SPEC (seminario 19-nov-2026, contratos vigentes 2S-2026 CNE)
_w = lambda ids: sum(pr[i] * blq.set_index("id").gwh_vigente[i] for i in ids) / sum(blq.set_index("id").gwh_vigente[i] for i in ids)
_k13 = 135.6 / _w(["L13a", "L13b", "L13c", "L13d"]); _k15 = 66.4 / _w(["N1501a", "N1501b"])
for i in ["L13a", "L13b", "L13c", "L13d"]: pr[i] *= _k13
for i in ["N1501a", "N1501b"]: pr[i] *= _k15
blq["precio_ref_usd_mwh"] = blq.id.map(pr).round(1)
blq["precio_ref_tipo"] = np.where(blq.id.isin(["N2301a", "N2301b", "N2501", "N2101", "N2201"]), "adjudicado nominal (aún no indexado en ITD)",
                          "promedio simple PNELP ITD jul-26 de sus suministradores (BS3 2013/03-2 ponderado por Engie 5.040 GWh)")
pmin = {}; pmax = {}
for i, r in blq.iterrows():
    pass
blq.to_csv(f"{D}/bloques_contratos.csv", index=False)
pv.to_csv(f"{D}/precios_vigentes_por_suministrador_itd_jul26.csv", index=False)
PA.to_csv(f"{D}/precios_adjudicados_por_proceso.csv", index=False)

# ---------- 5. Serie anual por proceso + cuadratura contra CNE ----------
rows = []
for _, r in blq.iterrows():
    for y in Y:
        if r.inicio <= y <= r.fin and r.gwh_vigente > 0:
            rows.append((y, r.proceso, r.id, r.gwh_vigente, r.precio_ref_usd_mwh))
S = pd.DataFrame(rows, columns=["anio", "proceso", "id", "gwh", "precio_ref"])
serie = S.pivot_table(index="anio", columns="proceso", values="gwh", aggfunc="sum").reindex(Y).fillna(0)
CNE_TOT = [32372, 32518, 33133, 33134, 33134, 29440, 28820, 22821, 17822, 17822, 17823, 16623, 16623, 16623, 16623, 11997, 5133, 5133, 3613, 3613]
CNE_BASE = [29494, 29773, 30423, 30424, 30424, 26920, 26357, 20903, 16358, 16359, 16360, 15269, 15269, 15269, 15269, 11063, 4823, 4823, 3442, 3442]
DEM = [31397, 31482, 31885, 32580, 33326, 33873, 34602, 35516, 36584, 37679, 38354, 39644, 41099, 42684, 44430, 46250, 48273, 50511, 53145, 55889]
serie["total_reconstruido"] = serie.sum(axis=1)
serie["cne_tabla_4_2B_total"] = CNE_TOT
serie["cne_tabla_4_2A_base"] = CNE_BASE
serie["diferencia_vs_cne"] = serie.cne_tabla_4_2B_total - serie.total_reconstruido
serie["demanda_regulada_cne_3_17A"] = DEM
serie["cobertura_%"] = (100 * serie.cne_tabla_4_2B_total / serie.demanda_regulada_cne_3_17A).round(1)
pm = S.groupby("anio").apply(lambda g: (g.gwh * g.precio_ref).sum() / g.gwh.sum()).reindex(Y)
serie["precio_medio_ref_usd_mwh"] = pm.round(1)
caro = S[S.precio_ref >= 100].groupby("anio").gwh.sum().reindex(Y).fillna(0)
serie["gwh_contratos_>=100usd"] = caro
# Escenarios de tarifa: brecha (demanda - contratado CNE) cubierta a precio de renovación 40/50/60 US$/MWh
for pren in (40, 50, 60):
    gap = (serie.demanda_regulada_cne_3_17A - serie.cne_tabla_4_2B_total).clip(lower=0)
    cont = serie[["cne_tabla_4_2B_total", "demanda_regulada_cne_3_17A"]].min(axis=1)
    serie[f"precio_medio_renov_{pren}"] = ((cont * serie.precio_medio_ref_usd_mwh + gap * pren) / (cont + gap)).round(1)
serie.to_csv(f"{D}/energia_contratada_por_proceso_anual.csv")
# Sobreprecio de la 2013/03-2 vs energía nueva a 60 US$/MWh (supuesto del simulador SPEC)
sob = S[S.proceso == "2013/03-2"].assign(sobre=lambda d: d.gwh * (d.precio_ref - 60) / 1000)  # MUS$
sob.groupby("anio").sobre.sum().round(0).rename("MUSD_sobre_60").to_csv(f"{D}/sobreprecio_2013_03_2_vs_60.csv")
CHK = pd.DataFrame([
 ("Energía 2013/03-2 (GWh/año)", 11955, 11955, "Igual"),
 ("Precio medio 2013/03-2 (US$/MWh)", 140.6, 135.6, "Calibrado a SPEC (L09)"),
 ("Energía 2015/01 vigente (GWh/año)", 11490, 11490, "Igual"),
 ("Precio medio 2015/01 (US$/MWh)", 70.9, 66.4, "Calibrado a SPEC (L09)"),
 ("Energía contratada 2027 (TWh)", 32.4, 32.5, "≈ (lectura de gráfico SPEC)"),
 ("Energía contratada 2034 (TWh)", 17.7, 17.7, "≈"),
 ("Demanda regulada 2040 (TWh)", 44.4, 45.3, "CNE IF 3.17A vs Bases 2026/01"),
 ("Precio medio cartera 2027 (US$/MWh)", float(serie.loc[2027, "precio_medio_ref_usd_mwh"]), 95.4, "Ver escenarios"),
 ("BESS en operación oct-26 (MW)", 3880, 3788, "Reportes Ministerio vs CEN/Galilei"),
 ("BESS operación + pruebas oct-26 (MW)", 6767, 6847, "Reportes Ministerio vs CEN/Galilei")],
 columns=["indicador", "base_ET", "SPEC_19nov26", "comentario"])
CHK.to_csv(f"{D}/chequeo_vs_SPEC.csv", index=False)

# ---------- 6. Términos anticipados (IF §4) y próximos procesos (IF Tabla 8.1) ----------
TA = pd.DataFrame([
 ("2015/01", "Huemul Energía (Ckani)", 374, "RE CNE 292, 14-jul-2023"), ("2015/01", "María Elena Solar", 280, "RE CNE 623 y 22, dic-2023/ene-2024"),
 ("2015/01", "Copihue Energía", 286, "RE CNE 604 y 665, nov-dic 2024"), ("2017/01", "Cox Energía", 140, "Término aprobado (Anexo IF)"),
 ("2017/01", "Energía Renovable Verano Tres", 540, "Término aprobado (Anexo IF)"), ("2021/01", "OPDE Chile", 819, "Término aprobado (Anexo IF)"),
 ("2021/01", "Sonnedix PPA Holding", 903, "Fuerza mayor rechazada; conciliación y arbitraje desde sept-2025"),
 ("2021/01", "Parque Eólico San Andrés", 273, "RE CNE 437, 23-ago-2024"), ("2021/01", "Canadian Solar Libertador", 209, "Término aprobado (Anexo IF)"),
 ("2021/01", "Racó Energía", 106, "RE CNE 14, 27 y 138 (ene-mar 2026)"), ("2022/01", "FRV Development Chile I", 651, "RE CNE 751, 3-dic-2025"),
 ("2022/01", "Zapaleri", 126, "Fuerza mayor rechazada; incumplimiento")], columns=["proceso", "suministrador", "gwh_anio", "estado_fuente"])
TA.to_csv(f"{D}/terminos_anticipados.csv", index=False)
PROX = pd.DataFrame([("2026/01", 2027, "2029-2030", None), ("2027", 2027, 2031, 4300), ("2027", 2027, 2032, 1400), ("2028", 2028, 2033, 6700),
                     ("2029", 2029, 2034, 5800), ("2030", 2030, 2035, 1100)], columns=["proceso", "adjudicacion", "inicio_suministro", "gwh_cb"])
PROX.to_csv(f"{D}/proximos_procesos_cne.csv", index=False)

DEC = pd.DataFrame([
 ("L01", "Fila de ITD sin suministrador en 2013/03-2 BS3 y 2008/01 (tipo de bloque 'BBE-CL') se asigna a E-CL (hoy Engie).", "El sufijo E-CL del tipo de bloque y la hoja Contratos Ley 20.018 (Empresa Gx = E-CL) lo identifican; DF confirma 5.040 GWh de Engie a 2032."),
 ("L02", "2025/02 se modela solo en 2026 (1.470 GWh).", "Con esa hipótesis la serie reconstruida cuadra con la Tabla 4.2.B del IF en todos los años 2026-2045 (residuo constante ~116 GWh, contratos menores/pre-ley). La hoja del Excel muestra la cifra en la columna 2027, que no cuadra."),
 ("L03", "Bloques 2013/03-2: energías adjudicadas reales (335/620/6.000/5.000) y fin a 15 años (2030/2031/2032/2033).", "La hoja 'Contratos Ley 20.018' muestra 11.955 GWh constantes y escalones en 2031, 2032, 2033 y 0 en 2034, igual a esos fines."),
 ("L04", "2023/01: fin 2046 y 2047 (20 años).", "La Tabla 4.2.A deja ~3.440 GWh vigentes en 2044-2045, que solo pueden ser 2023/01. La fecha exacta de término no está en los documentos: revisar bases."),
 ("L05", "2021/01 y 2022/01 se consideran con 0 GWh vigentes.", "Criterio CNE en IF §4: términos anticipados o incumplimiento (Sonnedix en arbitraje)."),
 ("L06", "Precio representativo de bloque = promedio simple de PNELP ITD jul-26 de sus suministradores.", "No hay energía por suministrador en los archivos (está en 'Modelo PNP.xlsm', hoja Despacho contratos). Es una aproximación; con ese archivo se pondera exacto."),
 ("L07", "PNELP de ITD extraído por lectura web del PDF (cne.cl bloquea descarga directa en este entorno).", "Verificar cifras contra el PDF ITD PNP jul-2026 Tabla 3 antes de publicar; las de la muestra coinciden con las revisadas antes."),
 ("L09", "Precios de bloque 2013/03-2 y 2015/01 escalados para reproducir los promedios ponderados por energía de SPEC (135,6 y 66,4 US$/MWh).", "SPEC pondera con energía por contrato (CNE 2S-2026); mi promedio simple daba 140,6 y 70,9. Factor 0,964 y 0,937."),
 ("L08", "No se usa la cifra 'precio medio contratos 92,3 US$/MWh' de un análisis anterior.", "No encontré su fuente en los documentos entregados; se reemplaza por el precio medio de referencia calculado aquí.")],
 columns=["id", "decision", "justificacion"])
DEC.to_csv(f"{D}/decisiones_licitaciones.csv", index=False)

with pd.ExcelWriter(os.path.join(OUT, "Base_Licitaciones_Suministro_Chile_nov26.xlsx")) as w:
    for name, df in [("Bloques_vigentes", blq), ("Serie_anual_vs_CNE", serie.reset_index()), ("Precios_ITD_jul26", pv),
                     ("Precios_adjudicados", PA), ("Terminos_anticipados", TA), ("Proximos_procesos", PROX), ("Decisiones", DEC), ("Chequeo_vs_SPEC", CHK)]:
        df.to_excel(w, sheet_name=name, index=False)
print(serie[["total_reconstruido", "cne_tabla_4_2B_total", "diferencia_vs_cne", "cobertura_%", "precio_medio_ref_usd_mwh", "gwh_contratos_>=100usd"]].to_string())
print(blq[["id", "gwh_vigente", "fin", "precio_ref_usd_mwh"]].to_string())
