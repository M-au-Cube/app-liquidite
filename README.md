# App Liquidité — tableau de bord d'un assureur prévoyance

*Accompagne l'article de Matthieu Moreau-Le Breton et Frédéric Planchet, « Mesurer la liquidité des actifs financiers :
liquidité juridique, liquidité financière et indicateur synthétique. Application à la gestion actif-passif d'un assureur prévoyance » (15/10/2026).*

Site web (Dash / Plotly) : tableau de bord ALM d'un assureur prévoyance fictif, centré sur le **risque de liquidité**.
Tous les paramètres du passif et de l'actif se règlent à la main avec des curseurs (panneau « Paramètres »).

| Page | Contenu |
|---|---|
| Vue d'ensemble | Bilan, résultat attendu, synthèse du risque de liquidité, alertes |
| Risque de liquidité | Échelle de liquidité, ratios RL par horizon, horizon de survie, plan et coût de liquidation, notes A–F |
| Passif | Provisions techniques, flux mensuels central / stress, besoins de trésorerie simulés (4 000 scénarios) |
| Actif | Allocation, rendement / volatilité, choc de marché, corrélations |
| Méthodes | Modèles de l'article : impact en racine carrée (cotés), enchère poissonnienne (non cotés), indicateur synthétique |
| Données & codes | Historiques fictifs 2015-2025, fichiers et scripts Python téléchargeables |

Données fictives calibrées, à visée pédagogique — ce n'est pas un conseil en investissement.

## Lancer en local

```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:8050
```

## Structure

```
app.py          site Dash : mise en page, navigation, panneau de paramètres, téléchargements
engine.py       moteur ALM : bilan, performance, flux de passif, liquidité mobilisable, alertes
models.py       modèles de liquidité de l'article (fonctions pures)
pages.py        pages Vue d'ensemble, Risque de liquidité, Passif, Actif
methods.py      pages Méthodes et Données & codes
figures.py      thème graphique (marine, gris, blanc) et graphiques Plotly
assets/         feuille de style
data/           résultats et données fictives de l'article
article_code/   scripts Python ayant produit l'article
render.yaml     déploiement Render
```

## Déployer sur Render

`render.yaml` décrit le service : build `pip install -r requirements.txt`, démarrage
`gunicorn app:server --bind 0.0.0.0:$PORT --workers 2 --timeout 120`, Python 3.12.3, contrôle de santé `/sante`.

1. Pousser le dépôt sur GitHub (branche `main`).
2. Sur <https://dashboard.render.com> → **New** → **Blueprint**, choisir le dépôt, puis **Apply**.
   Si le service existe déjà, il suffit de pousser : Render redéploie automatiquement.
3. L'URL publique est du type `https://app-liquidite.onrender.com`.

Sur le plan gratuit, le service se met en veille après 15 min d'inactivité ; le premier accès suivant prend ~1 minute.
