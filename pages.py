"""Pages du tableau de bord (construites à partir des résultats du moteur)."""
import numpy as np
from dash import dcc, html

import engine as E
import figures as F
from figures import fr


# ---------------------------------------------------------------- composants
def graph(fig, h=None):
    return dcc.Graph(figure=fig, config=F.CONFIG, className="graph")


def kpi(label, value, sub=None, tone=None, hint=None):
    return html.Div(className=f"kpi {('kpi-' + tone) if tone else ''}", title=hint, children=[
        html.Div(label, className="kpi-label"),
        html.Div(value, className="kpi-value"),
        html.Div(sub, className="kpi-sub") if sub else None])


def card(title, *children, sub=None, cls=""):
    return html.Section(className=f"card {cls}", children=[
        html.Div([html.H3(title), html.P(sub, className="card-sub") if sub else None], className="card-head"),
        *children])


def table(header, rows, cls="", num_from=1):
    return html.Div(className="table-wrap", children=html.Table(className=f"tbl {cls}", children=[
        html.Thead(html.Tr([html.Th(h, className="num" if i >= num_from else None) for i, h in enumerate(header)])),
        html.Tbody([html.Tr([html.Td(c, className="num" if i >= num_from else None) for i, c in enumerate(row)]) for row in rows])]))


def badge(text, tone):
    return html.Span(text, className=f"badge badge-{tone}")


def page_head(kicker, title, lead):
    return html.Div(className="page-head", children=[html.Div(kicker, className="kicker"), html.H1(title),
                                                     dcc.Markdown(lead, className="lead", mathjax=True)])


def alerts(r, limit=None):
    items = r["alerts"][:limit] if limit else r["alerts"]
    icon = {"danger": "▲", "warning": "●", "ok": "✓"}
    return html.Ul(className="alerts", children=[html.Li(className=f"alert alert-{t}", children=[html.Span(icon[t], className="alert-ico"), html.Span(m)])
                                                 for t, m in items])


def rl_txt(v):
    return "∞" if not np.isfinite(v) else fr(v, 2)


def rl_tone(v):
    return "danger" if np.isfinite(v) and v < 1 else "warning" if np.isfinite(v) and v < 1.5 else "ok"


def status(r):
    t = [a[0] for a in r["alerts"]]
    if "danger" in t:
        return badge("Impasse de liquidité", "danger")
    if "warning" in t:
        return badge("Sous surveillance", "warning")
    return badge("Situation saine", "ok")


# ---------------------------------------------------------------- vue d'ensemble
def overview(r):
    surv = f"{r['survival']} j" if r["survival"] else "> 12 mois"
    res_tot = r["tech_res"] + r["fin_res"]
    return html.Div([
        page_head("Vue d'ensemble", "Tableau de bord de l'assureur prévoyance",
                  "Bilan, performance et risque de liquidité d'un assureur prévoyance fictif, calibré sur l'article "
                  "*Mesurer la liquidité des actifs financiers*. Tous les paramètres du passif et de l'actif se règlent dans le panneau « Paramètres »."),
        html.Section(className="liq-hero", children=[
            html.Div(className="liq-hero-head", children=[
                html.Div([html.Div("Risque de liquidité", className="kicker kicker-light"),
                          html.H2("Peut-on payer les prestations d'un choc prévoyance sans vendre à perte ?")]),
                status(r)]),
            html.Div(className="kpi-row", children=[
                kpi("Ratio de liquidité à 30 j", rl_txt(r["RL"][30]), "mobilisable / besoin stressé q99,5 %", rl_tone(r["RL"][30])),
                kpi("Horizon de survie", surv, "avant impasse de trésorerie", "danger" if r["survival"] else "ok"),
                kpi("Score de liquidité L_p", fr(r["Lp"], 2), f"seuil {fr(E.L_MIN, 2)}", "warning" if r["Lp"] < E.L_MIN else "ok"),
                kpi("Coût de liquidité 12 mois", f"{fr(r['liq_cost'], 2)} M€", "pour couvrir le besoin stressé",
                    "danger" if r["uncovered"] > 0 else None)]),
            dcc.Link("Analyse détaillée du risque de liquidité →", href="/liquidite", className="hero-link")]),
        html.Div(className="kpi-row", children=[
            kpi("Total actif", f"{fr(r['a_tot'], 0)} M€", "valeur de marché"),
            kpi("Provisions techniques", f"{fr(r['PT'], 0)} M€", f"couverture {fr(100 * r['cover'], 0)} %"),
            kpi("Fonds propres", f"{fr(r['FP'], 0)} M€", f"après choc de marché : {fr(r['FP'] - r['loss'], 0)} M€",
                "danger" if r["FP"] - r["loss"] < 0 else None),
            kpi("Résultat attendu", f"{fr(res_tot, 1)} M€", f"technique {fr(r['tech_res'], 1)} · financier {fr(r['fin_res'], 1)}"),
            kpi("Rendement / volatilité", f"{fr(100 * r['ret'], 2)} %", f"volatilité {fr(100 * r['vol'], 1)} %"),
        ]),
        html.Div(className="grid g-3", children=[
            card("Bilan simplifié", graph(F.balance(r)), sub="Actif en valeur de marché ; passif : provisions et fonds propres (M€)"),
            card("Allocation d'actifs", graph(F.allocation_donut(r, 380)), sub="Du plus liquide (marine) au moins liquide (taupe)"),
            card("Points d'attention", alerts(r), sub="Contrôles automatiques sur les seuils de l'article"),
        ]),
        html.Div(className="grid g-2", children=[
            card("Échelle de liquidité en stress", graph(F.ladder(r, 330, compact=True)),
                 sub="Liquidité nette mobilisable par horizon et besoin stressé q99,5 % (losanges)"),
            card("Besoin de trésorerie cumulé — scénario de stress", graph(F.fan(r["cum_s"], 330, F.NAVY2, ref=r["cum_b"])),
                 sub="4 000 scénarios mensuels de prestations et cotisations"),
        ]),
    ])


# ---------------------------------------------------------------- risque de liquidité
def liquidity(r):
    rows = []
    for h in E.HORIZONS:
        m = sum(r["ladder"][h].values()); n = r["need"][h]
        rl = r["RL"][h]
        rows.append([f"{h} jours", fr(n["b995"], 1), fr(n["s50"], 1), fr(n["s995"], 1), fr(m, 1), rl_txt(rl),
                     badge("impasse" if rl_tone(rl) == "danger" else "marge faible" if rl_tone(rl) == "warning" else "couvert", rl_tone(rl))])
    plan_rows = [[E.NAMES[x["k"]], fr(x["gross"], 1), fr(x["net"], 1), fr(x["cost"], 3),
                  fr(1e4 * x["cost"] / x["gross"], 1) if x["gross"] > 0 else "—"] for x in r["plan"]]
    if r["uncovered"] > 0:
        plan_rows.append([html.B("Non couvert"), "—", html.B(fr(r["uncovered"], 1)), "—", "—"])
    asset_rows = [[E.NAMES[k], E.SYN[k]["settle"] if k != "CASH" else "immédiat", fr(r["table"].set_index("k").loc[k, "Délai t_min (j)"], 1),
                   fr(r["table"].set_index("k").loc[k, "ΔPTV 99,5 (%)"], 2), fr(r["Lsc"][k], 2), badge(r["grade"][k], "g" + r["grade"][k]),
                   fr(r["amt"][k], 1)] for k in E.LIQ_ORDER]
    surv = f"{r['survival']} jours" if r["survival"] else "> 12 mois"
    return html.Div([
        page_head("Risque de liquidité", "Liquidité mobilisable face au besoin stressé",
                  "La liquidité mobilisable d'un actif à l'horizon $h$ est sa valeur choquée, diminuée du coût de liquidité stressé "
                  "$\\Delta\\mathrm{PTV}_{99,5\\%}$, et nulle tant que le délai juridique ou le délai de cession $t_{\\min}$ n'est pas écoulé. "
                  "Le ratio de liquidité compare cette réserve au besoin de trésorerie au quantile 99,5 % du scénario de stress : "
                  "$\\mathrm{RL}(h) = \\dfrac{\\sum_i \\mathrm{Mob}_i(h)}{B_{99,5\\%}(h)}$."),
        html.Div(className="kpi-row", children=[
            *[kpi(f"RL {h} j", rl_txt(r["RL"][h]), f"besoin {fr(max(r['need'][h]['s995'], 0), 1)} M€", rl_tone(r["RL"][h])) for h in E.HORIZONS],
            kpi("Horizon de survie", surv, None, "danger" if r["survival"] else "ok"),
        ]),
        html.Div(className="grid g-2-1", children=[
            card("Échelle de liquidité", graph(F.ladder(r, 400)), sub="Montants nets mobilisables par actif (M€), valeurs choquées, coûts au q99,5 %"),
            card("Diagnostic", alerts(r), html.Div(className="mini-kpis", children=[
                kpi("Score L_p", fr(r["Lp"], 2), f"seuil {fr(E.L_MIN, 2)}", "warning" if r["Lp"] < E.L_MIN else "ok"),
                kpi("Trésorerie / besoin 30 j", f"{fr(100 * r['amt']['CASH'] / max(r['need'][30]['s995'], 1e-9), 0)} %", None,
                    "warning" if r["amt"]["CASH"] < r["need"][30]["s995"] else "ok")])),
        ]),
        html.Div(className="grid g-2", children=[
            card("Horizon de survie", graph(F.survival(r)), sub="Jour par jour : réserve mobilisable et besoin stressé q99,5 % (échelles log)"),
            card("Besoin stressé vs central", graph(F.fan(r["cum_s"], 330, F.RED, "Besoin stressé", ref=r["cum_b"])),
                 sub=f"Besoin central à 12 mois (q99,5 %) : {fr(r['need'][365]['b995'], 1)} M€ ; stressé : {fr(r['need'][365]['s995'], 1)} M€"),
        ]),
        card("Couverture par horizon", table(["Horizon", "Besoin central q99,5", "Besoin stressé médian", "Besoin stressé q99,5", "Mobilisable", "RL", "État"], rows),
             sub="Montants en M€ ; un besoin négatif signifie un excédent de trésorerie"),
        html.Div(className="grid g-2", children=[
            card("Liquidité des actifs", graph(F.asset_liquidity(r, 340)), html.Div("Répartition du portefeuille par note de liquidité", className="small-title"),
                 graph(F.grade_bar(r)), sub="Indicateur synthétique L = x·I₁ + (1−x)·I₂ de l'article et note lettrée"),
            card("Plan de liquidation sur 12 mois", table(["Actif cédé", "Brut cédé", "Net encaissé", "Coût (M€)", "Coût (pb)"], plan_rows),
                 html.P(f"Coût total : {fr(r['liq_cost'], 3)} M€, soit {fr(1e4 * r['liq_cost'] / max(r['need'][365]['s995'], 1e-9), 1)} pb du besoin couvert. "
                        "Les actifs sont cédés par ordre décroissant de liquidité.", className="note"),
                 sub=f"Couverture du besoin stressé à 12 mois ({fr(max(r['need'][365]['s995'], 0), 1)} M€)"),
        ]),
        card("Fiche de liquidité par actif", table(["Actif", "Contrainte juridique", "t_min (j)", "ΔPTV 99,5 (%)", "L", "Note", "Encours (M€)"], asset_rows, num_from=2),
             sub="Délais et coûts stressés estimés dans l'article (marché déprimé, seuil 99,5 %)"),
    ])


# ---------------------------------------------------------------- passif
def liabilities(r):
    sp = r["claims_y"] / r["prem_y"] if r["prem_y"] else np.inf
    rows = [[lab, fr(v, 1), fr(100 * v / r["PT"], 1) if r["PT"] else "—"] for lab, v in r["prov"].items()]
    rows.append([html.B("Total"), html.B(fr(r["PT"], 1)), html.B("100,0")])
    need_rows = [[f"{h} jours", fr(r["need"][h]["b50"], 1), fr(r["need"][h]["b995"], 1), fr(r["need"][h]["s50"], 1), fr(r["need"][h]["s995"], 1)]
                 for h in E.HORIZONS]
    return html.Div([
        page_head("Passif", "Engagements et flux de prévoyance",
                  "Le passif combine les provisions techniques (bilan) et les flux mensuels de cotisations et de prestations "
                  "(décès, incapacité, invalidité, rentes). Le scénario de stress applique une surmortalité de 6 mois, un pic d'arrêts de travail "
                  "de 3 mois suivi d'une bascule vers l'invalidité, une baisse des cotisations et une sortie exceptionnelle le premier mois."),
        html.Div(className="kpi-row", children=[
            kpi("Provisions techniques", f"{fr(r['PT'], 0)} M€"),
            kpi("Cotisations annuelles", f"{fr(r['prem_y'], 1)} M€", "scénario central"),
            kpi("Prestations annuelles", f"{fr(r['claims_y'], 1)} M€", "scénario central"),
            kpi("Ratio prestations / cotisations", f"{fr(100 * sp, 1)} %", "hors frais", "danger" if sp > 1 else None),
            kpi("Résultat technique", f"{fr(r['tech_res'], 1)} M€", "12 mois, central", "danger" if r["tech_res"] < 0 else None),
        ]),
        html.Div(className="grid g-2", children=[
            card("Provisions techniques", graph(F.provisions(r)), table(["Provision", "M€", "%"], rows), sub="M€"),
            card("Flux mensuels moyens — scénario de stress", graph(F.monthly_flows(r, 420)),
                 sub="Prestations (négatives) et cotisations (positives) ; soldes central et stressé"),
        ]),
        html.Div(className="grid g-2", children=[
            card("Besoin cumulé — scénario central", graph(F.fan(r["cum_b"], 300, F.NAVY)), sub="Négatif : excédent de trésorerie"),
            card("Besoin cumulé — scénario de stress", graph(F.fan(r["cum_s"], 300, F.RED, "Besoin stressé")), sub="Positif : sorties nettes à financer"),
        ]),
        card("Besoin de trésorerie par horizon (M€)", table(["Horizon", "Central médian", "Central q99,5", "Stress médian", "Stress q99,5"], need_rows)),
    ])


# ---------------------------------------------------------------- actif
def assets(r):
    t = r["table"]
    rows = [[row["Actif"], row["Famille"], fr(row["Encours (M€)"], 1), fr(row["Poids (%)"], 1), fr(row["Rendement (%)"], 1),
             fr(row["Volatilité (%)"], 1), fr(row["Choc (%)"], 0), fr(row["L"], 2), badge(row["Note"], "g" + row["Note"])] for _, row in t.iterrows()]
    rows.append([html.B("Portefeuille"), "", html.B(fr(r["a_tot"], 1)), html.B("100,0"), html.B(fr(100 * r["ret"], 2)),
                 html.B(fr(100 * r["vol"], 1)), html.B(fr(-100 * r["loss"] / r["a_tot"], 1)), html.B(fr(r["Lp"], 2)), ""])
    return html.Div([
        page_head("Actif", "Portefeuille de placements",
                  "Allocation, couple rendement / risque et sensibilité au choc de marché du scénario de stress. "
                  "La taille des bulles est proportionnelle au poids de l'actif, leur couleur à sa note de liquidité."),
        html.Div(className="kpi-row", children=[
            kpi("Total actif", f"{fr(r['a_tot'], 0)} M€"),
            kpi("Rendement attendu", f"{fr(100 * r['ret'], 2)} %", f"{fr(r['fin_res'], 1)} M€ par an"),
            kpi("Volatilité", f"{fr(100 * r['vol'], 1)} %", "annuelle, corrélations de l'article"),
            kpi("Perte en choc de marché", f"{fr(r['loss'], 1)} M€", f"{fr(100 * r['loss'] / r['a_tot'], 1)} % de l'actif", "warning"),
            kpi("Fonds propres après choc", f"{fr(r['FP'] - r['loss'], 1)} M€", None, "danger" if r["FP"] - r["loss"] < 0 else None),
        ]),
        card("Composition du portefeuille", table(["Actif", "Famille", "Encours (M€)", "Poids (%)", "Rendement (%)", "Volatilité (%)", "Choc (%)", "L", "Note"],
                                                  rows, num_from=2)),
        html.Div(className="grid g-2", children=[
            card("Rendement, risque et liquidité", graph(F.risk_return(r, 380))),
            card("Allocation", graph(F.allocation_donut(r, 380))),
        ]),
        html.Div(className="grid g-2", children=[
            card("Impact du choc de marché", graph(F.shock_impact(r)), sub="Variation de valeur par actif (M€)"),
            card("Corrélations des rendements", graph(F.corr_heatmap(380)), sub="Rendements trimestriels 2015-2025 (données fictives)"),
        ]),
    ])
