
# Les pénuries de carburant se propagent-elles comme une épidémie ?

Projet  de Python pour la data science — ENSAE, 2A

**Eden Szezot**

## Présentation

Ce projet étudie les pénuries de carburant en France métropolitaine entre le 1er septembre et le 30 novembre 2022.

L'objectif est de voir si leur évolution présente des ressemblances avec celle d'une épidémie, puis d'étudier si les ruptures des stations voisines sont associées à l'apparition de nouvelles ruptures.

On cherche également à savoir si cette association est plus forte dans les départements où il y a davantage de voitures diesel par station-service.

## Données

Nous utilisons trois sources publiques :

- Les déclarations de rupture des stations-service publiées sur prix-carburants.gouv.fr.
- Les données de nouvelles hospitalisations COVID-19 publiées par Santé publique France.
- Les données du parc automobile diesel en 2022 publiées par le SDES.

Les données des stations sont observées quotidiennement à 13 h. Les fichiers sources volumineux ne sont pas inclus dans le dépôt GitHub.


Pour le parc automobile, j'utilise les données du SDES sur les voitures particulières au 1er janvier 2022.

À partir de l'export CSV, je sélectionne l'année 2022 et les catégories « Diesel - thermique » et « Diesel - hybride NR ». J'utilise la colonne `numerateur`, qui donne le nombre de véhicules, puis j'additionne les effectifs par département.

Source : [SDES - Parc de véhicules en circulation au 1er janvier 2022](https://www.statistiques.developpement-durable.gouv.fr/donnees-sur-le-parc-de-vehicules-en-circulation-au-1er-janvier-2022).


## Méthode

On commence par nettoyer les données des stations et reconstruire leur situation chaque jour.

On calcule ensuite plusieurs indicateurs : la proportion de stations en rupture, le nombre de nouvelles ruptures et les retours à la normale.

On compare également la forme de la crise des carburants à celle d'une vague d'hospitalisations COVID, en utilisant des courbes lissées et normalisées.

Enfin, on étudie les ruptures des stations situées à moins de 5 km les unes des autres. On estime un modèle de probabilité linéaire avec des effets fixes département × jour pour tester le rôle de la pression automobile.

## Résultats

L'analyse met en évidence une forte évolution des pénuries au cours du mois d'octobre 2022, avec des différences entre les stations et les territoires.

Le coefficient d'interaction entre la proportion de stations voisines en rupture et la pression automobile n'est pas statistiquement significatif au seuil de 5 % .

Notre analyse ne permet donc pas de confirmer l'hypothèse selon laquelle la pression automobile renforce l'association spatiale entre les ruptures. Elle ne permet pas non plus de conclure à l'absence de tout effet.

Les graphiques et les résultats détaillés sont présentés dans `main.ipynb`.

## Organisation du projet

- `main.ipynb` : notebook principal contenant l'analyse.
- `src/penuries/` : fonctions de collecte, de nettoyage et d'analyse.
- `scripts/` : programmes de préparation des données et de création des graphiques.
- `figures/` : graphiques du projet.
- `tests/` : quelques tests des fonctions de nettoyage et des indicateurs.
- `requirements.txt` : bibliothèques Python utilisées.

## Reproduire l'analyse

Le projet a été réalisé avec Python 3.11.

Pour installer les bibliothèques nécessaires :

`pip install -r requirements.txt`

Il faut ensuite récupérer les fichiers sources officiels :

1. Placer l'archive `PrixCarburants_annuel_2022.zip` dans `data/brut/`.
2. Récupérer le fichier du parc automobile du SDES (`parc_vp_departements.csv`).
3. Télécharger les données COVID avec `python scripts/telecharger_covid.py`.

La préparation des données des stations se lance avec :

`python scripts/preparer_donnees.py`

L'importation du parc automobile se fait avec :

`python scripts/importer_parc_automobile.py CHEMIN_DU_CSV`

Pour obtenir les graphiques descriptifs :

`python scripts/graphiques_essentiels.py`

Et pour estimer le modèle statistique :

`python scripts/estimer_pression_automobile.py`

Le notebook `main.ipynb` présente l'ensemble de la démarche et les résultats.

Pour relancer l'ensemble des traitements et des graphiques, une fois les données sources préparées :

```bash
python scripts/reproduire_tout.py
```

