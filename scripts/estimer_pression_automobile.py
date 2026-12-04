
"""
Test de l'effet de la pression automobile sur les pénuries.
"""

import json
import sys
import subprocess
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries.indicateurs import panel_station_jour
from penuries.parc_automobile import construire_pression
from penuries.propagation_pression import tester_hypothese


def main():
    dossier = RACINE / "data/propre"

    # On vérifie que les données automobiles sont présentes.
    chemin_parc = dossier / "parc_diesel_departements.csv"

    if not chemin_parc.exists():
        raise SystemExit("Il faut d'abord importer le fichier du parc automobile.")

    # On charge les données préparées.
    stations = pd.read_csv(
        dossier / "stations.csv.gz",
        dtype={"id_station": str, "departement": str}
    )

    ruptures = pd.read_csv(
        dossier / "ruptures.csv.gz",
        dtype={"id_station": str, "departement": str},
        parse_dates=["debut", "fin"]
    )

    parc = pd.read_csv(chemin_parc, dtype={"departement": str})

    # On calcule le nombre de voitures diesel par station gazole.
    pression = construire_pression(stations, parc)

    # On garde uniquement les stations qui vendent du gazole.
    gazole = stations["carburants_2022"].fillna("").str.split(";")
    stations_gazole = stations.loc[
        gazole.map(lambda x: "Gazole" in x)
    ].copy()

    ruptures_gazole = ruptures.loc[
        ruptures["carburant"] == "Gazole"
    ].copy()

    # On construit le panel et on estime le modèle.
    panel = panel_station_jour(ruptures_gazole, stations_gazole)
    resultat = tester_hypothese(stations_gazole, panel, pression)

    # On enregistre les résultats.
    sortie = dossier / "test_pression_automobile.json"
    sortie.write_text(
        json.dumps(resultat, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )

    print("Nombre d'observations :", resultat["observations"])
    print("Coefficient beta (voisinage à pression moyenne) :", resultat["beta_voisinage"])
    print("IC beta 95 % :", resultat["ic_beta_95"])
    print("p-value beta :", resultat["p_value_beta"])
    print("Coefficient theta :", resultat["theta_interaction"])
    print("Intervalle de confiance :", resultat["ic_theta_95"])
    print("p-value :", resultat["p_value_bilaterale"])
    print("Résultats enregistrés dans :", sortie)

    # On crée le graphique du modèle.
    subprocess.run(
        [sys.executable, str(RACINE / "scripts/tracer_pression_automobile.py")],
        cwd=RACINE,
        check=True
    )


if __name__ == "__main__":
    main()
