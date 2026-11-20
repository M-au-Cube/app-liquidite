# Mesurer la liquidité en finance — application interactive

*Version du 15/10/2026 — Matthieu Moreau, Frédéric Planchet*

Application Streamlit (français, anglais, allemand) accompagnant l'article
« Mesurer la liquidité des actifs financiers : liquidité juridique, liquidité financière et indicateur synthétique.
Application à la gestion actif-passif d'un assureur prévoyance ».

| Onglet | Contenu interactif |
|---|---|
| Accueil | Concepts, surface ΔPTV, résultats de l'article |
| Actifs cotés | Loi d'impact en racine carrée, coût ΔP(Q,t), quantile 99,5 %, surface 3D |
| Actifs non cotés | Modèle d'enchère poissonnien, décote selon le délai, nombre d'acheteurs N* |
| Liquidité juridique | Délai minimal de cession, notation lettrée A–F |
| Indicateur synthétique | L = x·I₁ + (1−x)·I₂, calibration de x*, carte de liquidité |
| ALM prévoyance | Stress de passif, échelle de liquidité, ratio RL, allocation |
| Données de l'article | Historiques fictifs calibrés 2015-2025 |
| Codes Python de l'article | Tous les scripts de l'article, consultables et téléchargeables |

Données fictives calibrées, à visée pédagogique — ce n'est pas un conseil en investissement.

## Lancer en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Structure

```
app.py            application Streamlit
i18n.py           textes FR / EN / DE
models.py         modèles de liquidité (fonctions pures)
data/             résultats et données fictives de l'article
article_code/     scripts Python ayant produit l'article
requirements.txt  dépendances
.streamlit/       thème
```

## Déployer sur Render

Le fichier `render.yaml` décrit le service (Blueprint Render) :

- build : `pip install -r requirements.txt`
- démarrage : `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
- Python 3.12.3 (`.python-version` + variable `PYTHON_VERSION`)
- contrôle de santé : `/_stcore/health`

Étapes :

1. Pousser ce dossier dans un dépôt GitHub (branche `main`).
2. Sur <https://dashboard.render.com> → **New** → **Blueprint**, choisir le dépôt : Render lit `render.yaml` et crée le service `app-liquidite`.
   (Variante manuelle : **New** → **Web Service**, runtime Python, mêmes commandes build / start.)
3. Cliquer sur **Apply** / **Deploy**. L'URL publique est du type `https://app-liquidite.onrender.com`.
4. Chaque `git push` sur `main` redéploie automatiquement.

Sur le plan gratuit, le service se met en veille après 15 min d'inactivité ; le premier accès suivant prend ~1 minute.
