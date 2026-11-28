"""Thème graphique (bleu marine, gris, blanc) et constructeurs de figures Plotly."""
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio

import engine as E

NAVY = "#0b2545"
NAVY2 = "#13315c"
BLUE = "#3a6ea5"
STEEL = "#8da9c4"
GREY = "#6b7785"
GREY2 = "#a7b1bc"
LINE = "#e3e7ec"
INK = "#1b2733"
RED = "#a83246"
AMBER = "#b7791f"
GREEN = "#2f6f4f"

COLOR = {"CASH": "#0b2545", "UST": "#1f4e79", "OATFR": "#3a6ea5", "CAC": "#5f7d9c", "SPX": "#8da9c4",
         "TTE": "#7d8a97", "LVMH": "#b3bcc6", "RE": "#a89f8c", "PE": "#7a6f5d"}
SHORT = {"CASH": "Trésorerie", "OATFR": "OAT", "UST": "UST", "TTE": "TotalEnergies", "LVMH": "LVMH", "CAC": "CAC 40",
         "SPX": "S&P 500", "RE": "Immobilier", "PE": "Private equity"}
TPOS = {"CASH": "middle right", "OATFR": "bottom left", "UST": "bottom right", "TTE": "top right", "LVMH": "middle right",
        "CAC": "top center", "SPX": "top center", "RE": "middle right", "PE": "middle right"}
GRADE = {"A": "#0b2545", "B": "#3a6ea5", "C": "#8da9c4", "D": "#b3bcc6", "E": "#b7791f", "F": "#a83246"}

pio.templates["sobre"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", size=12, color=INK),
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[NAVY, BLUE, STEEL, GREY, GREY2, "#1f4e79", "#a89f8c", "#7a6f5d"],
    xaxis=dict(gridcolor=LINE, linecolor="#c9d1d9", zerolinecolor="#c9d1d9", ticks="outside", tickcolor="#c9d1d9", automargin=True,
               title=dict(standoff=8, font=dict(size=11.5, color=GREY))),
    yaxis=dict(gridcolor=LINE, linecolor="#c9d1d9", zerolinecolor="#c9d1d9", automargin=True,
               title=dict(standoff=8, font=dict(size=11.5, color=GREY))),
    legend=dict(orientation="h", yanchor="top", y=-0.16, x=0, font=dict(size=11)),
    margin=dict(l=8, r=8, t=12, b=8), hoverlabel=dict(bgcolor="white", bordercolor=LINE, font=dict(color=INK)),
    hovermode="closest"))
pio.templates.default = "sobre"

CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"], "locale": "fr"}


def fr(x, nd=1):
    s = f"{x:,.{nd}f}"
    return s.replace(",", " ").replace(".", ",")


def _fig(h=320, **kw):
    f = go.Figure()
    f.update_layout(height=h, **kw)
    return f


# ---------------------------------------------------------------- bilan et allocation
def balance(r, h=320):
    f = _fig(h, barmode="stack", showlegend=False)
    for k in E.LIQ_ORDER:
        f.add_trace(go.Bar(x=["Actif"], y=[r["amt"][k]], name=E.NAMES[k], marker_color=COLOR[k],
                           hovertemplate=f"{E.NAMES[k]} : %{{y:.1f}} M€<extra></extra>"))
    pcol = ["#13315c", "#2a4d78", "#4d6e94", "#7590b0", "#a5b7cb", "#c9d4e0"]
    for (lab, v), c in zip(r["prov"].items(), pcol):
        f.add_trace(go.Bar(x=["Passif"], y=[v], name=lab, marker_color=c, showlegend=False,
                           hovertemplate=f"{lab} : %{{y:.1f}} M€<extra></extra>"))
    f.add_trace(go.Bar(x=["Passif"], y=[max(r["FP"], 0)], name="Fonds propres", marker_color="#dfe5eb",
                       marker_line=dict(color=NAVY, width=1), showlegend=False,
                       hovertemplate="Fonds propres : %{y:.1f} M€<extra></extra>"))
    f.update_layout(bargap=0.4, hovermode="closest")
    f.update_yaxes(title="M€")
    return f


def allocation_donut(r, h=360, legend=True):
    ks = [k for k in E.LIQ_ORDER if r["W"][k] > 0]
    f = _fig(h, showlegend=legend, margin=dict(l=8, r=8, t=8, b=8),
             legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.04, yanchor="top", font=dict(size=11)))
    f.add_trace(go.Pie(labels=[E.NAMES[k] for k in ks], values=[r["amt"][k] for k in ks], hole=0.6, sort=False,
                       marker=dict(colors=[COLOR[k] for k in ks], line=dict(color="white", width=2)),
                       textinfo="percent", textposition="inside", texttemplate="%{percent:.0%}", insidetextfont=dict(size=10),
                       hovertemplate="%{label} : %{value:.1f} M€<extra></extra>"))
    f.add_annotation(text=f"<b>{fr(r['a_tot'], 0)}</b><br><span style='font-size:11px;color:{GREY}'>M€</span>",
                     showarrow=False, font=dict(size=20, color=NAVY))
    return f


# ---------------------------------------------------------------- liquidité
def ladder(r, h=380, compact=False):
    xs = [f"{d} j" for d in E.HORIZONS]
    f = _fig(h, barmode="stack")
    for k in E.LIQ_ORDER:
        f.add_trace(go.Bar(x=xs, y=[r["ladder"][d][k] for d in E.HORIZONS], name=E.NAMES[k], marker_color=COLOR[k],
                           hovertemplate=f"{E.NAMES[k]} : %{{y:.1f}} M€<extra></extra>", showlegend=not compact))
    f.add_trace(go.Scatter(x=xs, y=[max(r["need"][d]["s995"], 0) for d in E.HORIZONS], mode="markers+lines",
                           name="Besoin stressé q99,5 %", line=dict(color=RED, width=1.5, dash="dot"),
                           marker=dict(symbol="diamond", size=11, color=RED, line=dict(color="white", width=1.5)),
                           hovertemplate="Besoin stressé : %{y:.1f} M€<extra></extra>"))
    if not compact:
        f.add_trace(go.Scatter(x=xs, y=[max(r["need"][d]["b995"], 0) for d in E.HORIZONS], mode="markers",
                               name="Besoin central q99,5 %", marker=dict(symbol="line-ew-open", size=22, color=GREY, line=dict(width=2)),
                               hovertemplate="Besoin central : %{y:.1f} M€<extra></extra>"))
    tot = [sum(r["ladder"][d].values()) for d in E.HORIZONS]
    for x, t, d in zip(xs, tot, E.HORIZONS):
        rl = r["RL"][d]
        f.add_annotation(x=x, y=t, yshift=12, showarrow=False, font=dict(size=11, color=RED if np.isfinite(rl) and rl < 1 else NAVY),
                         text=f"RL {('∞' if not np.isfinite(rl) else fr(rl, 1))}")
    f.update_yaxes(title="M€ mobilisables")
    f.update_layout(hovermode="x unified", bargap=0.35)
    return f


def survival(r, h=330):
    f = _fig(h)
    d = r["days"]
    f.add_trace(go.Scatter(x=d, y=r["mob_d"], name="Liquidité mobilisable", mode="lines", line=dict(color=NAVY, width=2.4, shape="hv"),
                           fill="tozeroy", fillcolor="rgba(11,37,69,0.06)", hovertemplate="%{y:.1f} M€<extra>Mobilisable</extra>"))
    f.add_trace(go.Scatter(x=d, y=np.maximum(r["need_d"], 0), name="Besoin stressé q99,5 %", mode="lines", line=dict(color=RED, width=2),
                           hovertemplate="%{y:.1f} M€<extra>Besoin</extra>"))
    if r["survival"]:
        f.add_vline(x=r["survival"], line_color=RED, line_dash="dash")
        f.add_annotation(x=r["survival"], y=1, yref="paper", text=f"Survie : {r['survival']} j", showarrow=False,
                         xanchor="left", font=dict(color=RED))
    f.update_xaxes(title="Horizon (jours)", type="log", tickvals=[1, 2, 7, 30, 90, 180, 365], ticktext=["1", "2", "7", "30", "90", "180", "365"])
    f.update_yaxes(title="M€", rangemode="tozero")
    f.update_layout(hovermode="x unified")
    return f


def fan(cum, h=300, color=NAVY, name="Besoin cumulé", ref=None):
    mm = np.arange(1, cum.shape[1] + 1)
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    f = _fig(h)
    for lo, hi, op, lab in ((0.005, 0.995, 0.10, "99 %"), (0.05, 0.95, 0.18, "90 %"), (0.25, 0.75, 0.30, "50 %")):
        f.add_trace(go.Scatter(x=np.r_[mm, mm[::-1]], y=np.r_[np.quantile(cum, hi, 0), np.quantile(cum, lo, 0)[::-1]], fill="toself",
                               fillcolor=f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{op})", line=dict(width=0), name=f"Intervalle {lab}", mode="lines",
                               hoverinfo="skip"))
    f.add_trace(go.Scatter(x=mm, y=np.median(cum, 0), name="Médiane", mode="lines", line=dict(color=color, width=2.2),
                           hovertemplate="Mois %{x} : %{y:.1f} M€<extra>médiane</extra>"))
    f.add_trace(go.Scatter(x=mm, y=np.quantile(cum, 0.995, 0), name="q99,5 %", mode="lines", line=dict(color=color, width=1.4, dash="dash"),
                           hovertemplate="Mois %{x} : %{y:.1f} M€<extra>q99,5 %</extra>"))
    if ref is not None:
        f.add_trace(go.Scatter(x=mm, y=np.quantile(ref, 0.995, 0), name="Central q99,5 %", mode="lines",
                               line=dict(color=GREY, width=1.6, dash="dot"), hovertemplate="Mois %{x} : %{y:.1f} M€<extra>central q99,5 %</extra>"))
    f.add_hline(y=0, line_color=GREY2, line_width=1)
    f.update_xaxes(title="Mois", dtick=1)
    f.update_yaxes(title=f"{name} (M€)")
    return f


def asset_liquidity(r, h=320):
    ks = sorted(E.KEYS, key=lambda k: r["Lsc"][k])
    f = _fig(h, showlegend=False)
    f.add_trace(go.Bar(y=[E.NAMES[k] for k in ks], x=[r["Lsc"][k] for k in ks], orientation="h",
                       marker_color=[GRADE[r["grade"][k]] for k in ks], text=[r["grade"][k] for k in ks],
                       textposition="outside", hovertemplate="%{y} : L = %{x:.2f}<extra></extra>"))
    f.add_vline(x=E.L_MIN, line_dash="dot", line_color=GREY)
    f.add_vline(x=r["Lp"], line_color=NAVY, line_width=2)
    f.add_annotation(x=r["Lp"], y=0, yref="paper", yshift=-2, text=f" L_p = {fr(r['Lp'], 2)}", showarrow=False, font=dict(color=NAVY, size=11),
                     xanchor="left", yanchor="bottom", bgcolor="white")
    f.update_xaxes(range=[0, 1.1], title="Indicateur de liquidité L (1 = parfaitement liquide)")
    return f


def grade_bar(r, h=110):
    f = _fig(h, barmode="stack", showlegend=True, margin=dict(l=8, r=8, t=8, b=8))
    for g in "ABCDEF":
        v = r["by_grade"][g]
        f.add_trace(go.Bar(x=[100 * v], y=[""], orientation="h", name=f"Note {g}", marker_color=GRADE[g],
                           text=[f"{g} · {100 * v:.0f} %" if v > 0.04 else ""], textposition="inside", insidetextanchor="middle",
                           textfont=dict(color="white"), hovertemplate=f"Note {g} : %{{x:.1f}} %<extra></extra>"))
    f.update_xaxes(range=[0, 100], showgrid=False, ticksuffix=" %")
    f.update_yaxes(showticklabels=False)
    f.update_layout(showlegend=False)
    return f


# ---------------------------------------------------------------- passif
def provisions(r, h=300):
    items = sorted(r["prov"].items(), key=lambda kv: kv[1])
    f = _fig(h, showlegend=False)
    f.add_trace(go.Bar(y=[k for k, _ in items], x=[v for _, v in items], orientation="h", marker_color=NAVY2,
                       text=[f"{fr(v, 0)} M€" for _, v in items], textposition="outside",
                       hovertemplate="%{y} : %{x:.1f} M€<extra></extra>"))
    f.update_xaxes(title="M€", range=[0, max(v for _, v in items) * 1.25 + 1])
    return f


def monthly_flows(r, h=340):
    mm = [f"M{i}" for i in range(1, 13)]
    f = _fig(h, barmode="relative")
    cols = {"Décès": "#13315c", "Incapacité (IJ)": "#3a6ea5", "Invalidité": "#8da9c4", "Rentes": "#b3bcc6",
            "Frais": "#a7b1bc", "Sortie exceptionnelle": RED}
    fs, fb = r["flows_s"], r["flows_b"]
    for lab, c in cols.items():
        if fs[lab].sum() <= 0:
            continue
        f.add_trace(go.Bar(x=mm, y=-fs[lab], name=lab, marker_color=c, hovertemplate=f"{lab} : %{{y:.2f}} M€<extra></extra>"))
    f.add_trace(go.Bar(x=mm, y=fs["Cotisations"], name="Cotisations", marker_color="#5f7d9c",
                       hovertemplate="Cotisations : %{y:.2f} M€<extra></extra>"))
    net_s = fs["Cotisations"] - sum(fs[k] for k in cols)
    net_b = fb["Cotisations"] - sum(fb[k] for k in cols)
    f.add_trace(go.Scatter(x=mm, y=net_s, name="Solde stressé", mode="lines+markers", line=dict(color=RED, width=2)))
    f.add_trace(go.Scatter(x=mm, y=net_b, name="Solde central", mode="lines+markers", line=dict(color=NAVY, width=2, dash="dot")))
    f.add_hline(y=0, line_color=GREY2)
    f.update_yaxes(title="M€ par mois (moyenne)")
    f.update_layout(hovermode="x unified", bargap=0.3)
    return f


# ---------------------------------------------------------------- actif
def risk_return(r, h=360):
    f = _fig(h, showlegend=False)
    for k in E.KEYS:
        f.add_trace(go.Scatter(x=[100 * E.VOL[k]], y=[100 * E.MU[k]], mode="markers+text", text=[SHORT[k]], textposition=TPOS[k],
                               marker=dict(size=10 + 40 * np.sqrt(r["W"][k]), color=GRADE[r["grade"][k]], opacity=0.9,
                                           line=dict(color="white", width=1.5)),
                               hovertemplate=f"{E.NAMES[k]}<br>Vol. %{{x:.1f}} % · Rend. %{{y:.1f}} %<br>Note de liquidité {r['grade'][k]}<extra></extra>"))
    f.add_trace(go.Scatter(x=[100 * r["vol"]], y=[100 * r["ret"]], mode="markers+text", text=["Portefeuille"], textposition="top left",
                           marker=dict(symbol="star", size=18, color=RED, line=dict(color="white", width=1)),
                           hovertemplate="Portefeuille<br>Vol. %{x:.1f} % · Rend. %{y:.2f} %<extra></extra>"))
    f.update_xaxes(title="Volatilité annuelle (%)", rangemode="tozero")
    f.update_yaxes(title="Rendement attendu (%)", rangemode="tozero")
    return f


def shock_impact(r, h=300):
    ks = [k for k in E.LIQ_ORDER if r["shock_loss"][k] > 0.01]
    f = _fig(h, showlegend=False)
    f.add_trace(go.Bar(x=[E.NAMES[k] for k in ks], y=[-r["shock_loss"][k] for k in ks], marker_color=[COLOR[k] for k in ks],
                       hovertemplate="%{x} : %{y:.1f} M€<extra></extra>"))
    f.update_yaxes(title="Variation de valeur (M€)")
    return f


def corr_heatmap(h=360):
    ks = [k for k in E.KEYS if k != "CASH"]
    z = [[E.CORR[a][b] for b in ks] for a in ks]
    f = _fig(h, margin=dict(l=8, r=8, t=8, b=8))
    f.add_trace(go.Heatmap(z=z, x=[SHORT[k] for k in ks], y=[SHORT[k] for k in ks], zmin=-1, zmax=1,
                           colorscale=[[0, "#a83246"], [0.5, "#ffffff"], [1, "#0b2545"]], text=[[f"{v:.2f}" for v in row] for row in z],
                           texttemplate="%{text}", textfont=dict(size=10), hovertemplate="%{y} / %{x} : %{z:.2f}<extra></extra>", showscale=False))
    f.update_xaxes(tickangle=-35, showgrid=False); f.update_yaxes(showgrid=False)
    f.update_yaxes(autorange="reversed")
    return f
