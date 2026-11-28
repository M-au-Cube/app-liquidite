"""
App Liquidité — tableau de bord ALM d'un assureur prévoyance, centré sur le risque de liquidité.
Accompagne l'article de M. Moreau-Le Breton et F. Planchet « Mesurer la liquidité des actifs financiers ».

Lancement local :   python app.py            (http://127.0.0.1:8050)
Production :        gunicorn app:server
"""
import io
import os
import zipfile

from dash import ALL, Dash, Input, Output, State, dcc, html
from flask import abort, send_file

import engine as E
import methods
import pages

app = Dash(__name__, title="App Liquidité — Tableau de bord prévoyance", suppress_callback_exceptions=True,
           update_title=None, external_stylesheets=["https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"])
server = app.server

NAV = [("/", "Vue d'ensemble"), ("/liquidite", "Risque de liquidité"), ("/passif", "Passif"), ("/actif", "Actif"),
       ("/methodes", "Méthodes"), ("/donnees", "Données & codes")]
NO_PANEL = {"/methodes", "/donnees"}

# ---------------------------------------------------------------- panneau de paramètres
GROUPS = [
    ("Scénario de stress", True, [
        ("mort", "Surmortalité (6 mois)", 1, 3, 0.05, "×"),
        ("ij", "Pic d'arrêts de travail (3 mois)", 1, 4, 0.1, "×"),
        ("prem_drop", "Baisse des cotisations", 0, 60, 1, "%"),
        ("one_off", "Sortie exceptionnelle (mois 1)", 0, 400, 5, "M€"),
        ("shock", "Sévérité du choc de marché", 0, 200, 5, "%"),
        ("rho", "Participation max. au volume (actions)", 5, 100, 5, "%"),
    ]),
    ("Passif — provisions techniques", False, [(k, lab, 0, 600, 5, "M€") for k, lab, _ in E.PROVISIONS]),
    ("Passif — flux mensuels", False, [
        ("prem", "Cotisations", 0, 40, 0.5, "M€/mois"),
        ("ij0", "Indemnités journalières", 0, 15, 0.1, "M€/mois"),
        ("inval", "Rentes d'invalidité", 0, 10, 0.1, "M€/mois"),
        ("rentes", "Rentes éducation / conjoint", 0, 5, 0.1, "M€/mois"),
        ("frais", "Frais de gestion", 0, 5, 0.1, "M€/mois"),
        ("lam", "Nombre de décès", 0, 100, 1, "/mois"),
        ("sev", "Capital décès moyen", 20, 500, 5, "k€"),
    ]),
    ("Actif — encours et allocation", False, [
        ("a_tot", "Total des placements", 200, 1500, 5, "M€"),
        *[(f"w_{k}", E.NAMES[k], 0, 60, 0.5, "%") for k in E.LIQ_ORDER],
    ]),
]
PARAMS = [x[0] for _, _, items in GROUPS for x in items]


def control(key, label, mn, mx, step, unit):
    return html.Div(className="ctl", children=[
        html.Div(className="ctl-label", children=[html.Span(label), html.Span(unit, className="unit")]),
        dcc.Slider(id={"type": "param", "key": key}, min=mn, max=mx, step=step, value=E.DEFAULTS[key], marks=None,
                   className="slider", persistence=True, persistence_type="session")])


def panel():
    groups = []
    for title, open_, items in GROUPS:
        body = [control(*it) for it in items]
        if title.startswith("Actif"):
            body.append(html.Div(id="w-total", className="w-total"))
        groups.append(html.Details(open=open_, className="grp", children=[html.Summary(title), html.Div(body, className="grp-body")]))
    return html.Aside(id="panel", className="panel", children=[
        html.Div(className="panel-head", children=[
            html.Button(["Paramètres", html.Span("▾", className="chev")], id="panel-toggle", className="panel-toggle", n_clicks=0),
            html.Button("Réinitialiser", id="reset", className="btn-ghost", n_clicks=0)]),
        *groups,
        html.P("Valeurs par défaut : bilan au 31/12/2025 de l'assureur fictif de l'article.", className="panel-note")])


app.layout = html.Div(className="app", children=[
    dcc.Location(id="url"),
    html.Header(className="topbar", children=[
        html.Div(className="topbar-inner", children=[
            dcc.Link(className="brand", href="/", children=[html.Span(className="brand-mark"),
                                                           html.Span([html.B("App Liquidité"), html.Small("Tableau de bord prévoyance")])]),
            html.Button("☰", id="nav-toggle", className="nav-toggle", n_clicks=0),
            html.Nav(id="nav", className="nav", children=[dcc.Link(lab, href=h, id={"type": "nav", "href": h}, className="nav-link") for h, lab in NAV]),
        ])]),
    html.Div(id="body", className="body", children=[
        panel(),
        html.Main(className="main", children=[dcc.Loading(html.Div(id="page"), type="dot", color="#0b2545", delay_show=400)]),
    ]),
    html.Footer(className="footer", children=[
        html.Div(className="footer-inner", children=[
            html.Span(["© 2026 Matthieu Moreau-Le Breton (",
                       html.A("site-mmlb.onrender.com", href="https://site-mmlb.onrender.com", target="_blank", rel="noopener",
                              className="footer-link"),
                       "), Frédéric Planchet (",
                       html.A("ressources-actuarielles.net", href="https://www.ressources-actuarielles.net/", target="_blank",
                              rel="noopener", className="footer-link"),
                       ") — article du 15/10/2026"]),
            html.Span("Données fictives calibrées, à visée pédagogique. Ceci n'est pas un conseil en investissement.")])]),
])


# ---------------------------------------------------------------- callbacks
@app.callback(Output("page", "children"), Input("url", "pathname"), Input({"type": "param", "key": ALL}, "value"),
              State({"type": "param", "key": ALL}, "id"))
def render(path, values, ids):
    path = path or "/"
    if path == "/methodes":
        return methods.methods()
    if path == "/donnees":
        return methods.data_page()
    r = E.compute({i["key"]: v for i, v in zip(ids, values)})
    builder = {"/": pages.overview, "/liquidite": pages.liquidity, "/passif": pages.liabilities, "/actif": pages.assets}.get(path)
    if builder is None:
        return html.Div(className="page-head", children=[html.H1("Page introuvable"), dcc.Link("Retour à l'accueil", href="/")])
    return builder(r)


@app.callback(Output({"type": "nav", "href": ALL}, "className"), Output("body", "className"), Output("nav", "className"),
              Input("url", "pathname"), State({"type": "nav", "href": ALL}, "id"))
def nav(path, ids):
    path = path or "/"
    return ([f"nav-link{' active' if i['href'] == path else ''}{' nav-liq' if i['href'] == '/liquidite' else ''}" for i in ids],
            "body no-panel" if path in NO_PANEL else "body", "nav")


@app.callback(Output("nav", "className", allow_duplicate=True), Input("nav-toggle", "n_clicks"), State("nav", "className"),
              prevent_initial_call=True)
def toggle_nav(_, cls):
    return "nav" if "open" in (cls or "") else "nav open"


@app.callback(Output("panel", "className"), Input("panel-toggle", "n_clicks"), State("panel", "className"), prevent_initial_call=True)
def toggle_panel(_, cls):
    return "panel" if "show" in (cls or "") else "panel show"


@app.callback(Output({"type": "param", "key": ALL}, "value"), Input("reset", "n_clicks"), State({"type": "param", "key": ALL}, "id"),
              prevent_initial_call=True)
def reset(_, ids):
    return [E.DEFAULTS[i["key"]] for i in ids]


@app.callback(Output("w-total", "children"), Input({"type": "param", "key": ALL}, "value"), State({"type": "param", "key": ALL}, "id"))
def w_total(values, ids):
    tot = sum((v or 0) for i, v in zip(ids, values) if i["key"].startswith("w_"))
    ok = abs(tot - 100) < 0.05
    return [html.Span(f"Total saisi : {pages.fr(tot, 1)} %"),
            html.Span(" — poids renormalisés à 100 %" if not ok else " ✓", className="muted" if not ok else "ok")]


# ---------------------------------------------------------------- téléchargements
@server.route("/telecharger/data/<name>")
def dl_data(name):
    if name not in methods.DATA_FILES:
        abort(404)
    return send_file(os.path.join(E.DATA, name), as_attachment=True)


@server.route("/telecharger/code/<name>")
def dl_code(name):
    if name not in dict(methods.CODE_FILES):
        abort(404)
    return send_file(os.path.join(methods.CODE_DIR, name), as_attachment=True)


@server.route("/telecharger/codes.zip")
def dl_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, _ in methods.CODE_FILES:
            z.write(os.path.join(methods.CODE_DIR, fn), fn)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="codes_article_liquidite.zip", mimetype="application/zip")


@server.route("/sante")
def health():
    return "ok"


if __name__ == "__main__":
    app.run(debug=os.environ.get("DASH_DEBUG") == "1", host="127.0.0.1", port=int(os.environ.get("PORT", 8050)))
