"""
Moteur du tableau de bord : bilan, performance, flux de passif et risque de liquidité
d'un assureur prévoyance fictif. Fonctions pures (aucune dépendance à l'interface).
"""
import json
import os
from functools import lru_cache

import numpy as np
import pandas as pd

import models as M

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def _json(name):
    with open(os.path.join(DATA, name), encoding="utf8") as f:
        return json.load(f)


R = _json("results.json")          # résultats de l'article (actifs, indicateur synthétique)
A = _json("alm.json")              # bilan et calibrage ALM de l'article
LP = _json("listed_params.json")   # paramètres de liquidité des actifs cotés

KEYS = ["CASH", "OATFR", "UST", "TTE", "LVMH", "CAC", "SPX", "RE", "PE"]
LISTED = ["CAC", "SPX", "OATFR", "UST", "TTE", "LVMH"]
UNLISTED = ["RE", "PE"]
LIQ_ORDER = ["CASH", "UST", "OATFR", "CAC", "SPX", "TTE", "LVMH", "RE", "PE"]   # du plus au moins liquide

NAMES = {"CASH": "Trésorerie", "OATFR": "OAT 10 ans", "UST": "Treasury 10 ans", "TTE": "Oblig. TotalEnergies",
         "LVMH": "Oblig. LVMH", "CAC": "ETF CAC 40", "SPX": "ETF S&P 500", "RE": "Immeuble de bureaux",
         "PE": "Private equity"}
FAMILY = {"CASH": "Monétaire", "OATFR": "Souverain", "UST": "Souverain", "TTE": "Crédit", "LVMH": "Crédit",
          "CAC": "Actions", "SPX": "Actions", "RE": "Immobilier", "PE": "Non coté"}

SYN = R["synthetic"]
MU = A["MU"]                      # rendements attendus
VOL = A["vol_ann"]                # volatilités annuelles
CORR = A["corr"]
SHOCK = A["SHOCK"]                # chocs de valeur du scénario de stress
L_MIN = A["L_MIN"]                # seuil de liquidité du portefeuille retenu dans l'article
HORIZONS = [7, 30, 90, 180, 365]
ALPHA = 0.995

# ---------------------------------------------------------------- paramètres par défaut (bilan de l'article)
PROVISIONS = [("pm_inv", "PM invalidité (rentes en cours)", 215.0),
              ("pm_inc", "PM incapacité (arrêts en cours)", 85.0),
              ("psap", "PSAP décès et prestations à payer", 70.0),
              ("pm_rentes", "PM rentes éducation / conjoint", 60.0),
              ("peg", "Provision pour égalisation", 40.0),
              ("autres", "Autres provisions techniques", 25.0)]

DEFAULTS = {
    # scénario de stress
    "mort": 1.5, "ij": 2.0, "prem_drop": 20.0, "one_off": 25.0,
    # flux mensuels (M€ / mois) — sev en k€
    "prem": 14.0, "ij0": 4.5, "inval": 3.0, "rentes": 0.8, "frais": 1.6, "lam": 25, "sev": 110,
    # actif
    "a_tot": 620.0, "shock": 100, "rho": 25,
    **{key: v for key, _, v in PROVISIONS},
    **{f"w_{k}": round(100 * A["W0"][k], 1) for k in KEYS},
}


def weights(p):
    raw = {k: max(float(p.get(f"w_{k}", 0) or 0), 0.0) for k in KEYS}
    tot = sum(raw.values()) or 1.0
    return {k: v / tot for k, v in raw.items()}, sum(raw.values())


# ---------------------------------------------------------------- liquidité mobilisable
def mobilisable(k, amount, h, shock=1.0, rho_eq=0.25):
    """(net mobilisable, brut cédé) en M€ à l'horizon h jours, en stress (valeur choquée, coût q99,5 %)."""
    As = amount * (1 + shock * SHOCK[k])
    if As <= 0:
        return 0.0, 0.0
    if k == "CASH":
        return As, As
    if k in LISTED:
        p = LP[k]; Tl = SYN[k]["T_leg"]
        if h <= Tl:
            return 0.0, 0.0
        rho = rho_eq if k in ("CAC", "SPX") else 1.0
        x = min(As, rho * p["V_q005"] * (h - Tl) * M.TD / 1e6)
        s_st = p["spread_bp"] * 1e-4 * np.exp(2.33 * p["sd_log_s"])
        c = p["fees_bp"] * 1e-4 + s_st / 2 + p["Y"] * p["sigma_d_q90"] * (x * 1e6 / (p["V_q005"] * (h - Tl) * M.TD)) ** p["delta"]
        return x * (1 - min(c, 1.0)), x
    if h >= SYN[k]["t_min"]:
        return As * (1 - SYN[k]["dP995"]), As
    return 0.0, 0.0


@lru_cache(maxsize=64)
def _liabilities(mort, ij, prem_drop, one_off, prem, ij0, inval, rentes, frais, lam, sev):
    kw = dict(prem=prem, ij0=ij0, inval=inval, rentes=rentes, frais=frais, lam=lam, sev=sev)
    base = M.simulate_liabilities(1.0, 1.0, 0.0, 0.0, **kw)
    stress = M.simulate_liabilities(mort, ij, prem_drop, one_off, **kw)
    return base, stress


def compute(p):
    """Calcule l'ensemble des indicateurs du tableau de bord à partir des paramètres p."""
    p = {**DEFAULTS, **{k: v for k, v in p.items() if v is not None}}
    W, w_input = weights(p)
    a_tot = float(p["a_tot"])
    amt = {k: a_tot * W[k] for k in KEYS}
    shock = float(p["shock"]) / 100
    rho = float(p["rho"]) / 100

    # ------------------------------------------------ bilan
    prov = {lab: float(p[key]) for key, lab, _ in PROVISIONS}
    PT = sum(prov.values())
    FP = a_tot - PT

    # ------------------------------------------------ performance financière
    ret = sum(W[k] * MU[k] for k in KEYS)
    risky = [k for k in KEYS if k != "CASH"]
    v = np.array([W[k] * VOL[k] for k in risky])
    C = np.array([[CORR[a][b] for b in risky] for a in risky])
    vol = float(np.sqrt(v @ C @ v + (W["CASH"] * VOL["CASH"]) ** 2))
    shock_loss = {k: -amt[k] * shock * SHOCK[k] for k in KEYS}
    loss = sum(shock_loss.values())

    # ------------------------------------------------ passif : flux
    flow_kw = dict(prem=float(p["prem"]), ij0=float(p["ij0"]), inval=float(p["inval"]), rentes=float(p["rentes"]),
                   frais=float(p["frais"]), lam=float(p["lam"]), sev=float(p["sev"]) / 1000)
    st_kw = dict(mort=float(p["mort"]), ij=float(p["ij"]), prem_drop=float(p["prem_drop"]) / 100, one_off=float(p["one_off"]))
    cum_b, cum_s = _liabilities(**st_kw, **flow_kw)
    flows_b = M.expected_flows(**flow_kw)
    flows_s = M.expected_flows(**st_kw, **flow_kw)
    prem_y = flows_b["Cotisations"].sum()
    claims_y = sum(flows_b[x].sum() for x in ("Décès", "Incapacité (IJ)", "Invalidité", "Rentes"))
    fees_y = flows_b["Frais"].sum()
    tech_res = prem_y - claims_y - fees_y
    fin_res = ret * a_tot

    need = {h: {"b50": M.need_at(cum_b, h, 0.5), "b995": M.need_at(cum_b, h, ALPHA),
                "s50": M.need_at(cum_s, h, 0.5), "s995": M.need_at(cum_s, h, ALPHA)} for h in HORIZONS}

    # ------------------------------------------------ liquidité
    ladder = {h: {k: mobilisable(k, amt[k], h, shock, rho)[0] for k in KEYS} for h in HORIZONS}
    RL = {}
    for h in HORIZONS:
        n = need[h]["s995"]; m = sum(ladder[h].values())
        RL[h] = m / n if n > 1e-9 else np.inf
    days = np.arange(1, 366)
    mob_d = np.array([sum(mobilisable(k, amt[k], d, shock, rho)[0] for k in KEYS) for d in days])
    need_d = np.array([np.quantile(M.cum_at(cum_s, d), ALPHA) for d in days])
    short = np.nonzero(mob_d < need_d)[0]
    survival = int(days[short[0]]) if len(short) else None

    Lsc = {k: (1.0 if k == "CASH" else SYN[k]["L"]) for k in KEYS}
    Lp = sum(W[k] * Lsc[k] for k in KEYS)
    grade = {k: ("A" if k == "CASH" else SYN[k]["note_L"]) for k in KEYS}
    by_grade = {g: sum(W[k] for k in KEYS if grade[k] == g) for g in "ABCDEF"}

    # plan de liquidation : couvrir le besoin stressé à 12 mois en cédant d'abord les actifs les plus liquides
    gap = max(need[365]["s995"], 0.0)
    plan, cost = [], 0.0
    for k in sorted(KEYS, key=lambda k: -Lsc[k]):
        if gap <= 1e-9:
            break
        net, gross = mobilisable(k, amt[k], 365, shock, rho)
        if net <= 0:
            continue
        f = min(1.0, gap / net)
        plan.append({"k": k, "net": f * net, "gross": f * gross, "cost": f * (gross - net)})
        cost += f * (gross - net); gap -= f * net
    uncovered = max(gap, 0.0)

    # ------------------------------------------------ alertes
    alerts = []
    for h in HORIZONS:
        if np.isfinite(RL[h]) and RL[h] < 1:
            alerts.append(("danger", f"Impasse de trésorerie à {h} jours : la liquidité mobilisable couvre {100 * RL[h]:.0f} % du besoin stressé."))
    if survival is not None:
        alerts.append(("danger", f"Horizon de survie de {survival} jours seulement en scénario de stress."))
    if Lp < L_MIN:
        alerts.append(("warning", f"Score de liquidité du portefeuille L_p = {Lp:.2f}, sous le seuil de {L_MIN:.2f}."))
    if np.isfinite(RL[30]) and 1 <= RL[30] < 1.5:
        alerts.append(("warning", f"Marge de liquidité réduite à 30 jours (RL = {RL[30]:.2f})."))
    if amt["CASH"] < need[30]["s995"]:
        alerts.append(("warning", "La trésorerie seule ne couvre pas le besoin stressé à 30 jours : des cessions seraient nécessaires."))
    if FP <= 0:
        alerts.append(("danger", "Fonds propres négatifs : l'actif ne couvre pas les provisions techniques."))
    elif FP - loss < 0:
        alerts.append(("danger", "Le choc de marché absorbe la totalité des fonds propres."))
    elif FP - loss < 0.25 * FP:
        alerts.append(("warning", "Le choc de marché absorbe plus de 75 % des fonds propres."))
    if uncovered > 0:
        alerts.append(("danger", f"{uncovered:.1f} M€ du besoin stressé à 12 mois ne peuvent pas être couverts par des cessions."))
    if not alerts:
        alerts.append(("ok", "Aucune impasse de trésorerie à 99,5 % sur 12 mois ; tous les indicateurs sont au-dessus de leurs seuils."))

    table = pd.DataFrame([{
        "k": k, "Actif": NAMES[k], "Famille": FAMILY[k], "Encours (M€)": amt[k], "Poids (%)": 100 * W[k],
        "Rendement (%)": 100 * MU[k], "Volatilité (%)": 100 * VOL[k], "Choc (%)": 100 * shock * SHOCK[k],
        "Délai t_min (j)": 0.0 if k == "CASH" else SYN[k]["t_min"], "ΔPTV 99,5 (%)": 0.0 if k == "CASH" else 100 * SYN[k]["dP995"],
        "L": Lsc[k], "Note": grade[k]} for k in KEYS])

    return dict(p=p, W=W, w_input=w_input, amt=amt, a_tot=a_tot, prov=prov, PT=PT, FP=FP, cover=a_tot / PT if PT else np.inf,
                ret=ret, vol=vol, shock_loss=shock_loss, loss=loss, cum_b=cum_b, cum_s=cum_s, flows_b=flows_b, flows_s=flows_s,
                prem_y=prem_y, claims_y=claims_y, fees_y=fees_y, tech_res=tech_res, fin_res=fin_res,
                need=need, ladder=ladder, RL=RL, days=days, mob_d=mob_d, need_d=need_d, survival=survival,
                Lsc=Lsc, Lp=Lp, grade=grade, by_grade=by_grade, plan=plan, liq_cost=cost, uncovered=uncovered,
                alerts=alerts, table=table)
