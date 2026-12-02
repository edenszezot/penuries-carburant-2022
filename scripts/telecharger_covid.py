"""Télécharge et vérifie le fichier des hospitalisations COVID-19."""

from pathlib import Path
import sys

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries.covid import nouvelles_hospitalisations, telecharger_covid


def main():
    cible = RACINE / "data/brut/covid_hospit_incid.csv"
    telecharger_covid(cible)
    donnees = nouvelles_hospitalisations(cible)
    print(
        f"COVID : {len(donnees)} jours entre "
        f"{donnees.jour.min():%d/%m/%Y} et {donnees.jour.max():%d/%m/%Y}."
    )
    print("Fichier :", cible)


if __name__ == "__main__":
    main()
