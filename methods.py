"""Pages « Méthodes de l'article » et « Données & codes » (contrôles locaux)."""
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import engine as E
import figures as F
import models as M
from figures import fr
from pages import card, graph, kpi, page_head, table, badge

DEALS = {k: pd.read_csv(os.path.join(E.DATA, f"{k.lower()}_deals.csv"), parse_dates=["date"]) for k in ("RE", "PE")}
WEEKLY = pd.read_csv(os.path.join(E.DATA, "listed_weekly.csv"), index_col=0, parse_dates=True)
CODE_DIR = os.path.join(E.HERE, "article_code")
CODE_FILES = [("gen_data.py", "Génération des données fictives calibrées"),
              ("analysis.py", "Indicateurs de liquidité, surfaces ΔPTV, indicateur synthétique"),
              ("alm.py", "Application ALM prévoyance de l'article"),
              ("style.py", "Style graphique commun"),
              ("content.py", "Texte de l'article (valeurs lues dans les résultats)"),
              ("build_docx.py", "Construction des documents Word"),
              ("omml.py", "Conversion LaTeX → équations Word")]
DATA_FILES = ["listed_weekly.csv", "re_deals.csv", "pe_deals.csv", "re_quarterly.csv", "pe_quarterly.csv", "results.json", "alm.json"]


def ctl(label, comp):
    return html.Div(className="ctl", children=[html.Div(label, className="ctl-label"), comp])


def sl(id, mn, mx, step, value):
    return dcc.Slider(id=id, min=mn, max=mx, step=step, value=value, marks=None, className="slider")


# ================================================================ méthodes
def methods():
    syn = E.SYN
    rows = [[E.NAMES[k], syn[k]["settle"], fr(syn[k]["t_min"], 1), fr(100 * syn[k]["dP995"], 2), fr(syn[k]["I1"], 2), fr(syn[k]["I2"], 2),
             fr(syn[k]["L"], 2), badge(syn[k]["note_L"], "g" + syn[k]["note_L"])]
            for k in sorted(E.LISTED + E.UNLISTED, key=lambda k: -syn[k]["L"])]
    return html.Div([
        page_head("Méthodes de l'article", "Mesurer la liquidité des actifs financiers",
                  "L'article distingue la **liquidité juridique** — le délai incompressible imposé par le droit et l'organisation des marchés "
                  "(règlement-livraison T+1/T+2, acte notarié et droit de préemption pour un immeuble, agrément pour une part de private equity) — "
                  "et la **liquidité financière** — la décote subie à la vente faute de contreparties. Le coût unitaire de liquidité "
                  "$\\Delta P(Q,t) = 1 - \\Pi(Q,t)/Q$ est résumé par son quantile $\\Delta\\mathrm{PTV}_\\alpha(Q,t)$, "
                  "médiane en scénario central et quantile 99,5 % en stress."),
        html.Div(className="grid g-1-2", children=[
            card("Actifs cotés — loi d'impact", dcc.Markdown(
                "Vendre $Q$ euros en $t$ jours de bourse coûte des frais, une demi-fourchette et un impact de marché en racine carrée : "
                "$$\\Delta P(Q,t) = f + \\frac{s}{2} + Y\\,\\sigma_d\\left(\\frac{Q}{V\\,t}\\right)^{\\delta}$$", mathjax=True, className="md"),
                ctl("Actif", dcc.Dropdown(id="m-lst-k", options=[{"label": E.NAMES[k], "value": k} for k in E.LISTED], value="CAC", clearable=False)),
                ctl("Montant vendu Q (M€)", sl("m-lst-q", 1, 500, 1, 20)),
                ctl("Durée d'exécution t (jours de bourse)", sl("m-lst-t", 0.5, 60, 0.5, 1)),
                ctl("Incertitude de marché (multiplicateur)", sl("m-lst-u", 0, 2, 0.1, 1)),
                html.Div(id="m-lst-kpi", className="mini-kpis")),
            card("Coût de liquidité selon le montant", dcc.Graph(id="m-lst-g", config=F.CONFIG, className="graph"),
                 sub="Médiane et quantile 99,5 % du coût, pour t, 5t et 20t (échelles log)"),
        ]),
        html.Div(className="grid g-1-2", children=[
            card("Actifs non cotés — modèle d'enchère", dcc.Markdown(
                "Après le délai juridique $T_{leg}$, des acheteurs arrivent au rythme $\\nu$ (processus de Poisson) et font des offres "
                "log-normales $X_j = V e^{\\mu_b + \\sigma_b \\varepsilon_j}$ ; le vendeur retient la meilleure. "
                "Plus le délai est long, plus il reçoit d'offres et plus la décote se réduit.", mathjax=True, className="md"),
                ctl("Actif", dcc.Dropdown(id="m-unl-k", options=[{"label": E.NAMES[k], "value": k} for k in E.UNLISTED], value="RE", clearable=False)),
                ctl("Régime de marché", dcc.RadioItems(id="m-unl-reg", options=[{"label": " Normal", "value": "normal"}, {"label": " Stress", "value": "stress"}],
                                                       value="stress", inline=True, className="radio")),
                ctl("Délai total de cession t (jours)", sl("m-unl-t", 100, 1000, 10, 365)),
                html.Div(id="m-unl-kpi", className="mini-kpis")),
            card("Décote selon le délai de cession", dcc.Graph(id="m-unl-g", config=F.CONFIG, className="graph"),
                 sub="Médiane et quantile 99,5 % de la décote ; points : transactions simulées"),
        ]),
        card("Indicateur synthétique", dcc.Markdown(
            "Les deux liquidités sont ramenées à des scores entre 0 et 1 puis combinées : "
            "$I_1 = 1 - \\frac{\\ln(1+t_{\\min})}{\\ln(1+T_{\\max})}$, $I_2 = 1 - \\frac{\\ln(1+\\Delta\\mathrm{PTV}/\\epsilon)}{\\ln(1+1/\\epsilon)}$, "
            f"$L = x\\,I_1 + (1-x)\\,I_2$, avec un poids calibré sur le coût ALM $x^* = {fr(E.R['meta']['x_star'], 2)}$. "
            "La note lettrée va de A (≥ 0,80) à F (< 0,20).", mathjax=True, className="md"),
            html.Div(className="grid g-2-1 inner", children=[
                table(["Actif", "Contrainte juridique", "t_min (j)", "ΔPTV 99,5 (%)", "I₁", "I₂", "L", "Note"], rows, num_from=2),
                graph(_map())])),
    ])


MAPPOS = {"UST": "top center", "OATFR": "top center", "CAC": "bottom right", "SPX": "top left", "TTE": "top left",
          "LVMH": "bottom right", "RE": "middle right", "PE": "bottom right"}


def _map():
    syn = E.SYN; xs = E.R["meta"]["x_star"]
    f = go.Figure(); g = np.linspace(0, 1, 60)
    f.add_trace(go.Contour(x=g, y=g, z=xs * g[None, :] + (1 - xs) * g[:, None], showscale=False, opacity=0.35, hoverinfo="skip",
                           colorscale=[[0, "#ffffff"], [1, "#8da9c4"]], contours=dict(start=0.2, end=0.8, size=0.15, showlabels=True)))
    for k in E.LISTED + E.UNLISTED:
        f.add_trace(go.Scatter(x=[syn[k]["I1"]], y=[syn[k]["I2"]], mode="markers+text", text=[F.SHORT[k]], textposition=MAPPOS[k],
                               marker=dict(size=13, color=F.GRADE[syn[k]["note_L"]], line=dict(color="white", width=2)),
                               hovertemplate=f"{E.NAMES[k]}<br>I₁ %{{x:.2f}} · I₂ %{{y:.2f}}<extra></extra>"))
    f.update_layout(height=400, showlegend=False)
    f.update_xaxes(title="I₁ — liquidité juridique", range=[0, 1]); f.update_yaxes(title="I₂ — liquidité financière", range=[0, 1])
    return f


@callback(Output("m-lst-g", "figure"), Output("m-lst-kpi", "children"),
          Input("m-lst-k", "value"), Input("m-lst-q", "value"), Input("m-lst-t", "value"), Input("m-lst-u", "value"))
def _listed(k, Q, t, unc):
    p = E.LP[k]
    args = dict(sigma_d=p["sigma_d"], V=p["adv"], s=p["spread_bp"] * 1e-4, fees_bp=p["fees_bp"], Y=p["Y"], delta=p["delta"],
                sd_sigma=p["sd_log_sigma"], sd_V=p["sd_log_V"], sd_s=p["sd_log_s"], resid_sd=p["resid_sd"], unc=unc)
    x = M.listed_cost_samples(Q * 1e6, t, M=8000, **args)
    q50, q995 = np.quantile(x, [0.5, 0.995])
    Qg = np.logspace(0, np.log10(max(Q * 30, 1000)), 36)
    f = go.Figure()
    for tt, dash in ((t, "solid"), (min(t * 5, 60), "dot"), (min(t * 20, 60), "dash")):
        qs = np.array([np.quantile(M.listed_cost_samples(qq * 1e6, tt, M=1500, **args), [0.5, 0.995]) for qq in Qg])
        f.add_trace(go.Scatter(x=Qg, y=qs[:, 0] * 1e4, name=f"médiane, t = {tt:g} j", line=dict(color=F.NAVY, dash=dash, width=2)))
        f.add_trace(go.Scatter(x=Qg, y=qs[:, 1] * 1e4, name=f"q99,5 %, t = {tt:g} j", line=dict(color=F.RED, dash=dash, width=1.4)))
    f.add_vline(x=Q, line_color=F.GREY2, line_dash="dot")
    f.update_layout(height=430, hovermode="x unified")
    f.update_xaxes(type="log", title="Q (M€)", dtick=1); f.update_yaxes(type="log", title="ΔP (pb)", dtick=1)
    k_ = [kpi("Coût médian", f"{fr(q50 * 1e4, 1)} pb"), kpi("Coût stressé q99,5", f"{fr(q995 * 1e4, 1)} pb", None, "warning"),
          kpi("Coût en euros", f"{fr(q50 * Q * 1e6 / 1e3, 0)} k€"), kpi("Participation Q/(V·t)", f"{fr(100 * Q * 1e6 / (p['adv'] * t), 1)} %")]
    return f, k_


@callback(Output("m-unl-g", "figure"), Output("m-unl-kpi", "children"),
          Input("m-unl-k", "value"), Input("m-unl-reg", "value"), Input("m-unl-t", "value"))
def _unlisted(k, reg, ts):
    o = E.R["unlisted"][k]; f_ = o[reg]; Tl = o["T_leg"]; nud = f_["nu"]
    mu, sg = f_["mu_b"], f_["sig_b"]
    ts = max(ts, Tl + 5)
    med = float(M.auction_discount(0.5, ts, Tl, nud, mu, sg)); q = float(M.auction_discount(0.995, ts, Tl, nud, mu, sg))
    pfail = float(np.exp(-nud * (ts - Tl))); tmin = M.t_min_unlisted(0.995, Tl, nud)
    tt = np.linspace(Tl + 1, 1000, 300)
    f = go.Figure()
    dd = DEALS[k].dropna(subset=["discount"])
    f.add_trace(go.Scatter(x=dd["t_total_days"], y=100 * dd["discount"], mode="markers", name="Transactions simulées",
                           marker=dict(size=4, color=F.STEEL, opacity=0.45), hoverinfo="skip"))
    f.add_trace(go.Scatter(x=tt, y=100 * M.auction_discount(0.5, tt, Tl, nud, mu, sg), name="Décote médiane", line=dict(color=F.NAVY, width=2.4)))
    f.add_trace(go.Scatter(x=tt, y=100 * M.auction_discount(0.995, tt, Tl, nud, mu, sg), name="Décote q99,5 %", line=dict(color=F.RED, width=2)))
    f.add_vline(x=Tl, line_dash="dot", line_color=F.GREY2); f.add_vline(x=ts, line_dash="dash", line_color=F.GREY)
    f.update_layout(height=430, hovermode="x unified")
    f.update_xaxes(title="Délai total de cession (jours)"); f.update_yaxes(title="Décote (%)", rangemode="tozero")
    k_ = [kpi("Décote médiane", f"{fr(100 * med, 1)} %"), kpi("Décote q99,5", f"{fr(100 * q, 1)} %", None, "warning"),
          kpi("Aucune offre", f"{fr(100 * pfail, 1)} %"), kpi("Délai minimal t_min", f"{fr(tmin, 0)} j")]
    return f, k_


# ================================================================ données & codes
def data_page():
    f = go.Figure()
    stress = WEEKLY["stress"] > 0.35
    for a, b in zip(WEEKLY.index[stress & ~stress.shift(1, fill_value=False)], WEEKLY.index[stress & ~stress.shift(-1, fill_value=False)]):
        f.add_vrect(x0=a, x1=b, fillcolor="#e3e7ec", opacity=0.7, line_width=0)
    for k in E.LISTED:
        s = WEEKLY[f"{k}_price"]
        f.add_trace(go.Scatter(x=WEEKLY.index, y=100 * s / s.iloc[0], name=E.NAMES[k], line=dict(color=F.COLOR[k], width=1.6)))
    f.update_layout(height=400, hovermode="x unified"); f.update_yaxes(title="Prix (base 100)")
    deals = []
    for k in E.UNLISTED:
        dd = DEALS[k].dropna(subset=["discount"])
        g = go.Figure(go.Scatter(x=dd["date"], y=100 * dd["discount"], mode="markers", marker=dict(size=5, color=F.COLOR[k], opacity=0.5),
                                 hovertemplate="%{x|%d/%m/%Y} : %{y:.1f} %<extra></extra>"))
        g.update_layout(height=300); g.update_yaxes(title="Décote (%)")
        deals.append(card(f"Transactions simulées — {E.NAMES[k]}", graph(g)))
    files = [html.Li(html.A(n, href=f"/telecharger/data/{n}")) for n in DATA_FILES]
    codes = [html.Details(className="code", children=[html.Summary([html.Code(fn), html.Span(f" — {d}")]),
                                                     html.A("Télécharger", href=f"/telecharger/code/{fn}", className="dl"),
                                                     dcc.Markdown(f"```python\n{open(os.path.join(CODE_DIR, fn), encoding='utf8').read()}\n```",
                                                                  className="code-md")])
             for fn, d in CODE_FILES]
    return html.Div([
        page_head("Données & codes", "Données fictives et scripts de l'article",
                  "Historiques fictifs calibrés 2015-2025 (zones grisées : épisodes de stress) et ensemble des scripts Python qui ont produit l'article. "
                  "Les scripts sont déterministes : les exécuter dans l'ordre reproduit les résultats."),
        card("Actifs cotés — prix hebdomadaires", graph(f)),
        html.Div(className="grid g-2", children=deals),
        html.Div(className="grid g-1-2", children=[
            card("Fichiers de données", html.Ul(files, className="files")),
            card("Codes Python", html.A("Télécharger tous les codes (.zip)", href="/telecharger/codes.zip", className="btn"), *codes),
        ]),
    ])
