# Les pénuries de carburant se propagent-elles comme une épidémie ?

Projet de Python pour la data science  ENSAE 2A  
Eden Szezot

En octobre 2022, les stations-service françaises connaissent une vague de pénuries. Lorsqu'une station n'a plus de carburant, ses clients peuvent se reporter sur les stations voisines. **Ce phénomène est-il visible dans les données ?**

[Ouvrir le notebook et découvrir l'analyse](main.ipynb)



## Du constat au test

J'étudie les ruptures entre septembre et novembre 2022, à partir de **8 943 stations** suivies chaque jour à 13 h.

L'analyse avance en trois étapes :

1. Reconstituer la crise à partir des déclarations des stations et comparer sa dynamique à celle des hospitalisations COVID-19.
2. Regarder si une station risque davantage de tomber en rupture lorsque ses voisines le sont déjà.
3. Vérifier si cette association est plus forte dans les départements comptant davantage de voitures diesel par station.

Pour les deux dernières questions, j'utilise un modèle statistique avec effets fixes département × jour. Je compare aussi trois distances de voisinage : 2, 5 et 10 km.

## Ce que je trouve

À **2, 5 et 10 km**, les ruptures des stations voisines sont positivement associées au risque de nouvelle rupture. Les trois coefficients sont statistiquement significatifs.

En revanche, **l'interaction avec la pression automobile n'est significative à aucune des trois distances**. À 5 km, sa p-value est de **0,554**.

Ces résultats suggèrent un lien entre stations proches, mais **ne prouvent pas une contagion** : plusieurs stations peuvent aussi subir les mêmes difficultés d'approvisionnement.

Les résultats détaillés, les graphiques et les limites de l'analyse sont dans [`main.ipynb`](main.ipynb).

## Reproduire le projet

Le projet utilise **Python 3.11**. Depuis le dossier du dépôt :

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Télécharger ensuite les données sources :

- [Carburants — archive 2022](https://donnees.roulez-eco.fr/opendata/annee/2022) : enregistrer le ZIP sous `data/brut/PrixCarburants_annuel_2022.zip`.
- [Parc automobile — CSV départemental du SDES](https://www.data.gouv.fr/datasets/part-de-voitures-particulieres-vp-en-circulation-par-carburant?resource_id=34ca3062-5d5f-4295-869d-546e0d4a81d9) : télécharger le fichier CSV.
- [Hospitalisations COVID-19 — Santé publique France](https://www.data.gouv.fr/datasets/donnees-hospitalieres-relatives-a-lepidemie-de-covid-19) : le téléchargement est géré par le script ci-dessous.

```bash
python scripts/telecharger_covid.py
python scripts/importer_parc_automobile.py "CHEMIN_DU_CSV"
python scripts/reproduire_tout.py
python -m pytest -q
```

Remplacer `CHEMIN_DU_CSV` par le chemin du CSV téléchargé. Le script sélectionne uniquement les données automobiles de 2022.

Le notebook principal est [`main.ipynb`](main.ipynb). Le code de traitement est dans `src/penuries/`, les scripts dans `scripts/`, les graphiques dans `figures/` et les tests dans `tests/`.
