"""Evolución solar y eólica, prometido vs real, y proyección solar por nivel de certeza.

Uso: python solar_eolica.py <carpeta_db_v2> <cap_tec.csv (digitalizado)> <carpeta_salida>

- Stock por tecnología: gráfico apilado del reporte (digitalizado; validado contra CNE: dic-25 solar 11.634 MW,
  ago-26 solar 12.680 MW y eólica 6.314 MW).
- Prometido vs real: proyectos de la base con fecha prometida; MW acumulados según fecha prometida inicial vs según
  interconexión real (entrada a pruebas).
- Proyección solar: Monte Carlo (3.000 corridas) con distribuciones empíricas de la propia base:
  pruebas → operación (meses en pruebas), construcción → interconexión (desvío respecto de la fecha vigente),
  aprobado SEIA → construcción (conversión y rezago de cohortes 2021-2022), duración de construcción.
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estilo import *
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

D, CAP, OUT = sys.argv[1:4]
G = os.path.join(OUT, "graficos"); T = os.path.join(OUT, "datos"); os.makedirs(T, exist_ok=True)
P = pd.read_csv(f"{D}/proyectos.csv")
S = pd.read_csv(f"{D}/snapshots.csv", low_memory=False, usecols=["mes"])
ULT = pd.Period(S.mes.max()[:7], "M")
C = pd.read_csv(CAP); C["p"] = pd.PeriodIndex(C.mes, freq="M"); C = C[C.solar_mw > 0]
SOL, EOL = "#ffbd00", "#80b918"
tsp = lambda p: pd.Period(p, "M").to_timestamp()


def md(a, b):
    if not isinstance(a, str) or not isinstance(b, str):
        return np.nan
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


# ============================================================ E1 evolución
c20 = C[C.p >= pd.Period("2019-12", "M")].copy()
dic = c20[c20.p.dt.month == 12].set_index(c20[c20.p.dt.month == 12].p.dt.year)
ult_row = c20.iloc[-1]
anual = pd.DataFrame({"solar": dic.solar_mw.diff(), "eolica": dic.eolica_mw.diff()}).dropna()
anual.loc[ULT.year] = [ult_row.solar_mw - dic.loc[ULT.year - 1, "solar_mw"], ult_row.eolica_mw - dic.loc[ULT.year - 1, "eolica_mw"]]
c20.drop(columns="p").to_csv(f"{T}/capacidad_solar_eolica_trimestral.csv", index=False)
anual.to_csv(f"{T}/adiciones_anuales_solar_eolica.csv")

fig, ax = canvas("Desde fines de 2019, solar casi se quintuplicó y eólica se cuadruplicó",
                 "Capacidad instalada neta en operación [MW], 2020 a oct-2026, y lo que se sumó cada año",
                 ax_rect=(0.07, 0.13, 0.46, 0.62))
x = [tsp(p) for p in c20.p]
ax.fill_between(x, 0, c20.solar_mw, color=SOL, alpha=0.18, lw=0); ax.plot(x, c20.solar_mw, color=SOL, lw=3.5)
ax.fill_between(x, 0, c20.eolica_mw, color=EOL, alpha=0.18, lw=0); ax.plot(x, c20.eolica_mw, color=EOL, lw=3.5)
for col, c_ in [("solar_mw", SOL), ("eolica_mw", EOL)]:
    for p in [c20.p.iloc[0], c20.p.iloc[-1]]:
        v = c20.set_index("p").loc[p, col]
        ax.plot(tsp(p), v, "o", color=c_, ms=8)
        ax.text(tsp(p), v + 450, fmt(v), color=c_, fontsize=14, fontweight="bold", ha="left" if p == c20.p.iloc[0] else "right")
ax.text(x[-1], c20.solar_mw.iloc[-1] - 1300, "Solar", color=SOL, fontsize=15, fontweight="bold", ha="right")
ax.text(x[-1], c20.eolica_mw.iloc[-1] - 1100, "Eólica", color=EOL, fontsize=15, fontweight="bold", ha="right")
style(ax, "MW en operación"); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))
ax.set_ylim(0, 14500); ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax2 = fig.add_axes([0.6, 0.13, 0.36, 0.62], facecolor=NAVY)
yy = np.arange(len(anual)); w = 0.38
ax2.bar(yy - w / 2, anual.solar, w, color=SOL); ax2.bar(yy + w / 2, anual.eolica, w, color=EOL)
for i, (y, r) in enumerate(anual.iterrows()):
    ax2.text(i - w / 2, r.solar + 40, fmt(r.solar), ha="center", color=SOL, fontsize=11.5, fontweight="bold")
    ax2.text(i + w / 2, r.eolica + 40, fmt(r.eolica), ha="center", color=EOL, fontsize=11.5, fontweight="bold")
ax2.set_xticks(yy); ax2.set_xticklabels([f"{y}" if y != ULT.year else f"{y}\n(ene–{MES_ES[ULT.month - 1]})" for y in anual.index])
style(ax2, "MW sumados en el año"); ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))
ax2.set_title("MW sumados cada año", color=WHITE, fontsize=16, fontweight="bold", loc="left")
fig.text(0.05, 0.80, f"Solar: {fmt(c20.solar_mw.iloc[0])} → {fmt(c20.solar_mw.iloc[-1])} MW. Eólica: {fmt(c20.eolica_mw.iloc[0])} → {fmt(c20.eolica_mw.iloc[-1])} MW. "
         "El ritmo solar tocó techo en 2022-2024 (~1.850–1.900 MW/año) y luego bajó; la eólica repuntó en 2025-2026.",
         color=WHITE, alpha=0.85, fontsize=12.5)
fig.texts[2].set_text("Fuente: Ministerio de Energía, gráfico 'Evolución capacidad instalada' (reporte oct-26, digitalizado; validado con CNE: "
                      "dic-25 solar 11.634 MW; ago-26 solar 12.680 y eólica 6.314 MW).")
save(fig, G, "E1_evolucion_solar_eolica.png")

# ============================================================ E2 prometido vs real (acumulado)
def acumulado(df):
    meses = pd.period_range("2021-01", ULT, freq="M")
    prom = [df[df.cod_prometido_inicial.notna() & (pd.PeriodIndex(df.cod_prometido_inicial.fillna("2099-01-01").str[:7], freq="M") <= m)].mw.sum() for m in meses]
    real = [df[df.mes_interconexion_real.notna() & (pd.PeriodIndex(df.mes_interconexion_real.fillna("2099-01-01").str[:7], freq="M") <= m)].mw.sum() for m in meses]
    return pd.DataFrame({"mes": [str(m) for m in meses], "prometido_mw": prom, "real_mw": real})


base = P[(P.categoria == "generacion") & P.cod_prometido_inicial.notna() & (P.cohorte_construccion == "nueva")
         & ~P.estado_actual.isin(["salio_sin_registro", "dividido_en_etapas"])]
fig = plt.figure(figsize=(19.2, 10.8), facecolor=NAVY); plt.close(fig)
fig, ax = canvas("Lo prometido llega, pero tarde: la brecha que siempre está ahí",
                 "MW acumulados de proyectos nuevos según la fecha prometida vs según su conexión real (entrada a pruebas)",
                 ax_rect=(0.07, 0.15, 0.4, 0.6))
ax2 = fig.add_axes([0.55, 0.15, 0.4, 0.6], facecolor=NAVY)
res = {}
for a, tec, col in [(ax, "Solar", SOL), (ax2, "Eólica", EOL)]:
    A = acumulado(base[base.tecnologia == tec]); res[tec] = A
    xx = [tsp(m) for m in A.mes]
    a.plot(xx, A.prometido_mw, color=WHITE, lw=2.2, ls="--")
    a.plot(xx, A.real_mw, color=col, lw=3.5)
    a.fill_between(xx, A.real_mw, A.prometido_mw, where=A.prometido_mw >= A.real_mw, color=col, alpha=0.15, lw=0)
    # brecha en meses: cuánto después se alcanza lo prometido
    lag = []
    for i, v in enumerate(A.prometido_mw):
        j = np.where(A.real_mw.values >= v)[0]
        if len(j) and v > 0:
            lag.append(j[0] - i)
    gap_mw = (A.prometido_mw - A.real_mw).iloc[-1]
    a.set_title(f"{tec}", color=col, fontsize=18, fontweight="bold", loc="left")
    a.text(xx[-1], A.real_mw.iloc[-1], f" {fmt(A.real_mw.iloc[-1])} MW\n conectados", color=col, fontsize=12, va="top", fontweight="bold")
    a.text(xx[-1], A.prometido_mw.iloc[-1], f" {fmt(A.prometido_mw.iloc[-1])} MW\n prometidos", color=WHITE, fontsize=12, va="bottom")
    style(a, "MW acumulados" if tec == "Solar" else None); a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))
    a.xaxis.set_major_locator(mdates.YearLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a.set_xlim(xx[0], tsp(ULT + 9))
    a.text(xx[2], a.get_ylim()[1] * 0.9 if a.get_ylim()[1] else 0,
           f"Brecha típica: {np.median(lag):.0f} meses\nHoy: {fmt(gap_mw)} MW prometidos\nque aún no se conectan", color=WHITE, fontsize=12.5, va="top")
    A.to_csv(f"{T}/prometido_vs_real_acumulado_{tec.lower().replace('ó','o')}.csv", index=False)
leg(fig, [("Según fecha prometida", WHITE, "--")], 0.55, 0.075, fs=12); leg(fig, [("Conexión real (color de la tecnología)", MUTED, "-")], 0.72, 0.075, fs=12)
save(fig, G, "E2_prometido_vs_real_solar_eolica.png")

# ============================================================ E3/E4 proyección (Monte Carlo por tecnología)
def simular(tec, col_cap, slug):
    sol = P[(P.categoria == "generacion") & (P.tecnologia == tec)].copy()
    rng = np.random.default_rng(7)
    pr_dur = {k: sol[(sol.pmgd == k) & sol.meses_en_pruebas.notna()].meses_en_pruebas.clip(0, 24).values for k in (True, False)}
    done = sol[sol.mes_interconexion_real.notna() & sol.cod_vigente.notna()]
    resid = {k: np.array([md(a, b) for a, b in zip(done[done.pmgd == k].cod_vigente, done[done.pmgd == k].mes_interconexion_real)]) for k in (True, False)}
    resid = {k: v[~np.isnan(v)].clip(-6, 36) for k, v in resid.items()}
    cons_dur = {k: sol[(sol.pmgd == k) & sol.meses_construccion_obs.notna() & (sol.cohorte_construccion == "nueva")].meses_construccion_obs.clip(1, 48).values for k in (True, False)}
    ap_hist = sol[sol.mes_seia_aprobado.between("2021-01-01", "2022-12-01")]
    built = ap_hist.mes_inicio_construccion_obs.notna() | ap_hist.mes_entrada_pruebas.notna()
    conv_ap = ap_hist.mw[built].sum() / ap_hist.mw.sum()
    lag_ap = np.array([md(a, b) for a, b in zip(ap_hist[built].mes_seia_aprobado, ap_hist[built].mes_inicio_construccion_obs.fillna(ap_hist[built].mes_entrada_pruebas))])
    lag_ap = lag_ap[~np.isnan(lag_ap)].clip(0, 60)
    ad_hist = sol[sol.mes_seia_admitido.between("2021-01-01", "2023-12-01")]
    conv_ad = ad_hist.mw[ad_hist.mes_seia_aprobado.notna()].sum() / ad_hist.mw.sum()
    lag_ad = np.array([md(a, b) for a, b in zip(ad_hist.mes_seia_admitido, ad_hist.mes_seia_aprobado) if isinstance(b, str)])
    lag_ad = lag_ad[~np.isnan(lag_ad)].clip(1, 48)
    for dct in (pr_dur, resid, cons_dur):  # grupos sin casos (p. ej. eólica PMGD): se usa el conjunto de la tecnología
        pool = np.concatenate([v for v in dct.values() if len(v)]) if any(len(v) for v in dct.values()) else np.array([6.0])
        for k in list(dct):
            if len(dct[k]) < 3:
                dct[k] = pool
    if len(lag_ap) < 3:
        lag_ap = np.array([24.0])
    if len(lag_ad) < 3:
        lag_ad = np.array([12.0])
    p_con = 0.90

    now = ULT
    pr = sol[sol.estado_actual == "pruebas"]; co = sol[sol.estado_actual == "construccion"]
    ap = sol[sol.estado_actual.isin(["seia_aprobado", "seia_aprobado_no_vigente"]) & (sol.mes_seia_aprobado >= str(now - 35) + "-01")]
    ev = sol[sol.estado_actual.isin(["seia_admitido", "seia_admitido_no_vigente"]) & (sol.mes_seia_admitido >= str(now - 23) + "-01")]
    H = pd.period_range(now, "2029-12", freq="M"); hi = {p: i for i, p in enumerate(H)}
    NS = 3000
    add = {k: np.zeros((NS, len(H))) for k in ["pruebas", "construccion", "aprobado", "evaluacion", "pmgd_sin_seia"]}


    def put(k, s, m, mw):
        if m <= now:
            m = now + 1
        if m in hi:
            add[k][s, hi[m]:] += mw


    for s in range(NS):
        for r in pr.itertuples():
            el = md(r.mes_entrada_pruebas, str(now) + "-01")
            d = rng.choice(pr_dur[bool(r.pmgd)]); d = max(d, el + 1) if d <= el else d
            if rng.random() < 0.98:
                put("pruebas", s, pd.Period(r.mes_entrada_pruebas[:7], "M") + int(d), r.mw)
        for r in co.itertuples():
            if rng.random() < p_con:
                ic = pd.Period(r.cod_vigente[:7], "M") + int(rng.choice(resid[bool(r.pmgd)]))
                if ic <= now:
                    ic = now + 1 + int(rng.integers(0, 4))
                put("construccion", s, ic + int(rng.choice(pr_dur[bool(r.pmgd)])), r.mw)
        cv = rng.uniform(0.6, 1.4) * conv_ap  # incertidumbre en la tasa de conversión
        for r in ap.itertuples():
            if rng.random() < cv:
                st = pd.Period(r.mes_seia_aprobado[:7], "M") + int(rng.choice(lag_ap))
                if st <= now:
                    st = now + int(rng.integers(1, 13))
                k = bool(r.pmgd)
                put("aprobado", s, st + int(rng.choice(cons_dur[k])) + int(rng.choice(pr_dur[k])), r.mw)
        for r in ev.itertuples():
            if rng.random() < conv_ad * cv:
                st = pd.Period(r.mes_seia_admitido[:7], "M") + int(rng.choice(lag_ad)) + int(rng.choice(lag_ap))
                if st <= now:
                    st = now + int(rng.integers(1, 13))
                k = bool(r.pmgd)
                put("evaluacion", s, st + int(rng.choice(cons_dur[k])) + int(rng.choice(pr_dur[k])), r.mw)

        # PMGD que no pasan por el SEIA y aún no figuran en construcción: flujo de 50–200 MW/año desde jul-2027
        # (2025: 147 MW; 2026 ene-oct: 74 MW; tendencia a la baja)
        rate = (rng.uniform(50, 200) if tec == "Solar" else 0.0) / 12
        for m in pd.period_range("2027-07", H[-1], freq="M"):
            add["pmgd_sin_seia"][s, hi[m]:] += rate
    base_mw = float(C[col_cap].iloc[-1])
    tot = base_mw + sum(add.values())
    q = {k: np.percentile(tot, k, axis=0) for k in (10, 50, 90)}
    med = {k: np.median(v, axis=0) for k, v in add.items()}
    # según fechas declaradas: pruebas al mes siguiente; construcción en su fecha vigente
    decl = np.zeros(len(H))
    for r in pr.itertuples():
        decl[hi[now + 1]:] += r.mw
    for r in co.itertuples():
        m = max(pd.Period(r.cod_vigente[:7], "M"), now + 1)
        if m in hi:
            decl[hi[m]:] += r.mw
    decl += base_mw
    F = pd.DataFrame({"mes": [str(p) for p in H], "p10": q[10], "p50": q[50], "p90": q[90], "segun_fechas_declaradas": decl,
                      **{f"aporte_mediano_{k}": v for k, v in med.items()}})
    F.to_csv(f"{T}/proyeccion_{slug}_montecarlo.csv", index=False)
    emb = pd.DataFrame([
        dict(etapa="En pruebas", proyectos=len(pr), mw=pr.mw.sum(), prob=0.98, comentario="sale de pruebas en ~3–6 meses"),
        dict(etapa="En construcción", proyectos=len(co), mw=co.mw.sum(), prob=p_con, comentario="9 de 10 proyectos en construcción terminan"),
        dict(etapa="Aprobado SEIA (36 meses)", proyectos=len(ap), mw=ap.mw.sum(), prob=conv_ap, comentario="cohortes 2021-22: % de MW que llegó a construcción"),
        dict(etapa="En evaluación SEIA (24 meses)", proyectos=len(ev), mw=ev.mw.sum(), prob=conv_ad * conv_ap, comentario="aprobación × conversión"),
    ])
    emb["mw_esperados"] = emb.mw * emb.prob
    emb.to_csv(f"{T}/embudo_{slug}_certeza.csv", index=False)
    print(emb.round(2).to_string()); print("conv_ap", conv_ap, "conv_ad", conv_ad, "lag_ap med", np.median(lag_ap))
    for y in ["2026-12", "2027-12", "2028-12", "2029-12"]:
        r = F[F.mes == y].iloc[0]
        print(y, {k: round(r[k]) for k in ["p10", "p50", "p90", "segun_fechas_declaradas"]}, {k: round(r[f"aporte_mediano_{k}"]) for k in add})


    return dict(F=F, emb=emb, q=q, med=med, decl=decl, H=H, hi=hi, base_mw=base_mw, conv_ap=conv_ap, ap=ap, now=now)


R_eol = simular("Eólica", "eolica_mw", "eolica")
R = simular("Solar", "solar_mw", "solar")
F, emb, q, med, decl, H, hi, base_mw, conv_ap, ap, now = (R[k] for k in ["F", "emb", "q", "med", "decl", "H", "hi", "base_mw", "conv_ap", "ap", "now"])

# E3: fan chart
fig, ax = canvas("Solar: cuánto podemos asegurar que crece",
                 "Capacidad solar en operación proyectada [MW] con la cartera actual y las demoras históricas (3.000 simulaciones)",
                 ax_rect=(0.07, 0.13, 0.62, 0.64))
hx = [tsp(p) for p in C[C.p >= pd.Period("2023-12", "M")].p]
ax.plot(hx, C[C.p >= pd.Period("2023-12", "M")].solar_mw, color=SOL, lw=3.5)
fx = [tsp(p) for p in H]
ax.fill_between(fx, q[10], q[90], color=SOL, alpha=0.18, lw=0)
ax.plot(fx, q[50], color=SOL, lw=3, ls="-")
ax.plot(fx, decl, color=WHITE, lw=2, ls="--")
for i, r in enumerate(["2027-12", "2028-12", "2029-12"]):
    j = hi[pd.Period(r, "M")]
    ax.plot(fx[j], q[50][j], "o", color=SOL, ms=9)
    ax.text(fx[j], q[90][j] + 250, f"{fmt(q[50][j])} MW\n({fmt(q[10][j])}–{fmt(q[90][j])})", ha="center", color=WHITE, fontsize=12, fontweight="bold")
ax.axvline(tsp(now), color=MUTED, lw=1, ls=":"); ax.text(tsp(now), ax.get_ylim()[0], " hoy", color=MUTED, fontsize=11, va="bottom")
style(ax, "MW solares en operación"); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))
ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylim(9000, q[90][-1] + 1500)
y = leg(fig, [("Histórico", SOL, "-"), ("Proyección mediana", SOL, "-"), ("Rango 80% (P10–P90)", "#7a6a2a", "o"),
              ("Si todo llegara en su fecha declarada", WHITE, "--")], 0.73, 0.76, fs=12.5, step=0.042)
j27, j28 = hi[pd.Period("2027-12", "M")], hi[pd.Period("2028-12", "M")]
note(fig, 0.73, y - 0.02,
     f"Asegurado (pruebas + construcción):\n+{fmt(med['pruebas'][j28] + med['construccion'][j28])} MW, casi todo en 2027.\n\n"
     f"Lo que depende de aprobados en el SEIA\n(~{conv_ap*100:.0f}% de sus MW se construye) suma\n+{fmt(med['aprobado'][j28])} MW a dic-28 "
     f"y crece después.\n\nLos {fmt(ap.mw.sum())} MW aprobados no son\ncapacidad futura: la historia dice que\nsolo ~1 de cada {1/conv_ap:.0f} MW se construye.", fs=12.5)
save(fig, G, "E3_proyeccion_solar_certeza.png")

# E4: embudo por certeza
fig, ax = canvas("La cartera solar por nivel de certeza",
                 "MW en cada etapa hoy y MW que la historia indica que llegarán a operar",
                 ax_rect=(0.25, 0.14, 0.5, 0.62))
yv = np.arange(len(emb))[::-1]
ax.barh(yv, emb.mw, color=SOL, alpha=0.25, height=0.62)
ax.barh(yv, emb.mw_esperados, color=SOL, height=0.62)
for yy_, r in zip(yv, emb.itertuples()):
    ax.text(r.mw + 150, yy_ + 0.12, f"{fmt(r.mw)} MW en cartera · {r.proyectos} proy.", color=WHITE, fontsize=12.5, va="center")
    ax.text(r.mw + 150, yy_ - 0.2, f"→ {fmt(r.mw_esperados)} MW esperados ({r.prob*100:.0f}%)", color=SOL, fontsize=12.5, fontweight="bold", va="center")
ax.set_yticks(yv); ax.set_yticklabels(emb.etapa, fontsize=14); style(ax, grid="x")
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v))); ax.set_xlim(0, emb.mw.max() * 1.55)
ax.set_xlabel("MW", color=WHITE, fontsize=14)
note(fig, 0.78, 0.74,
     f"Certeza alta: {fmt(emb.mw_esperados.iloc[:2].sum())} MW\n(pruebas + construcción).\n\n"
     f"Certeza media: {fmt(emb.mw_esperados.iloc[2])} MW\nde aprobados, en 2027-2030.\n\n"
     f"Certeza baja: {fmt(emb.mw_esperados.iloc[3])} MW\nen evaluación.\n\n"
     "Probabilidades medidas en la\nbase 2021-2026 (ver datos).", fs=12.5)
save(fig, G, "E4_cartera_solar_por_certeza.png")
