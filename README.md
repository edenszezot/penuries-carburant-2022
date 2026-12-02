
# Les pénuries de carburant se propagent-elles comme une épidémie ?

Projet de Python pour la data science — ENSAE, 2A

**Eden Szezot**

## Présentation

Ce projet étudie les pénuries de carburant en France métropolitaine entre le 1er septembre et le 30 novembre 2022.

L'objectif est de voir si leur évolution présente des ressemblances avec celle d'une épidémie, puis d'étudier si les ruptures des stations voisines sont associées à l'apparition de nouvelles ruptures.

On cherche également à savoir si cette association est plus forte dans les départements où il y a davantage de voitures diesel par station-service.

## Données

Le projet utilise trois sources publiques :

- Les déclarations de rupture des stations-service publiées sur [prix-carburants.gouv.fr](https://www.prix-carburants.gouv.fr/).
- Les données de nouvelles hospitalisations COVID-19 publiées par Santé publique France.
- Les données du parc automobile publiées par le SDES.

La situation des stations est reconstruite quotidiennement à 13 h. Les fichiers sources volumineux ne sont pas inclus dans le dépôt GitHub.

Pour le parc automobile, j'utilise les données des voitures particulières par département. Le fichier contient plusieurs années, mais je sélectionne uniquement **2022** et les catégories « Diesel - thermique » et « Diesel - hybride NR ».

J'utilise la colonne `numerateur`, qui donne le nombre de véhicules, puis j'additionne les effectifs par département.

Source : [Voitures particulières en circulation par carburant – données départementales](https://www.data.gouv.fr/datasets/part-de-voitures-particulieres-vp-en-circulation-par-carburant?resource_id=34ca3062-5d5f-4295-869d-546e0d4a81d9), à partir des données du SDES.

## Méthode

On commence par nettoyer les données des stations et reconstruire leur situation chaque jour.

On calcule ensuite plusieurs indicateurs : la proportion de stations en rupture, le nombre de nouvelles ruptures et les retours à la normale.

On compare également la forme de la crise des carburants à celle d'une vague d'hospitalisations COVID, en utilisant des courbes lissées et normalisées.

Enfin, on étudie les ruptures des stations situées à moins de 5 km les unes des autres. On estime un modèle de probabilité linéaire avec des effets fixes département × jour pour tester le rôle de la pression automobile.

## Résultats

L'analyse met en évidence une forte évolution des pénuries au cours du mois d'octobre 2022, avec des différences entre les stations et les territoires.

Le coefficient d'interaction entre la proportion de stations voisines en rupture et la pression automobile n'est pas statistiquement significatif au seuil de 5 % (p-value ≈ 0,554).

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

```bash
python -m pip install -r requirements.txt
```

Les données sources ne sont pas incluses dans le dépôt. Il faut d'abord :

1. Télécharger l'[archive officielle des carburants de 2022](https://donnees.roulez-eco.fr/opendata/annee/2022) et la placer dans `data/brut/` sous le nom `PrixCarburants_annuel_2022.zip`.
2. Télécharger le fichier CSV des [voitures particulières par carburant et par département](https://www.data.gouv.fr/datasets/part-de-voitures-particulieres-vp-en-circulation-par-carburant?resource_id=34ca3062-5d5f-4295-869d-546e0d4a81d9).
3. Télécharger les données COVID avec :

```bash
python scripts/telecharger_covid.py
```

Importer ensuite le fichier automobile téléchargé, en remplaçant `CHEMIN_DU_CSV` par son emplacement sur l'ordinateur :

```bash
python scripts/importer_parc_automobile.py CHEMIN_DU_CSV
```

Enfin, lancer l'ensemble des traitements et des graphiques :

```bash
python scripts/reproduire_tout.py
```

Ce dernier script prépare les données des stations, crée les graphiques et estime le modèle statistique.

Le notebook `main.ipynb` présente la démarche complète et les résultats.

La procédure de reproduction a été exécutée avec succès dans l'environnement de développement du projet. Elle n'a pas été vérifiée sur une installation entièrement nouvelle.