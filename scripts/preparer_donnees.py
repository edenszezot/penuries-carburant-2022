
"""
Préparation des données utilisées dans le projet.
"""

import json
import sys
from pathlib import Path

# On retrouve le dossier principal du projet.
RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries import collecte, nettoyage, indicateurs


def main():
    # 1. On lit les données.
    source = collecte.trouver_source(RACINE / "data/brut")
    print("Source :", source)

    stations_brutes, ruptures_brutes = collecte.lire_source(source)

    # 2. On nettoie les stations et les ruptures.
    stations, bilan_stations = nettoyage.nettoyer_stations(stations_brutes)

    stations, nb_incompletes = nettoyage.exclure_stations_incompletes(
        stations, ruptures_brutes
    )

    bilan_stations["stations_ruptures_incompletes_periode"] = nb_incompletes
    bilan_stations["stations_retenues"] = len(stations)

    ruptures, bilan_ruptures = nettoyage.nettoyer_ruptures(
        ruptures_brutes, stations
    )

    # 3. On construit les observations quotidiennes.
    panel = indicateurs.panel_station_jour(ruptures, stations)
    panel = indicateurs.ajouter_nouvelles_ruptures(panel)

    # 4. On enregistre les trois tableaux.
    dossier = RACINE / "data/propre"
    dossier.mkdir(parents=True, exist_ok=True)

    for nom, donnees in (
        ("stations", stations),
        ("ruptures", ruptures),
        ("panel", panel),
    ):
        sortie = nettoyage.sauver_csv_compresse(
            donnees, dossier / f"{nom}.csv.gz"
        )
        print(f"{nom} : {len(donnees)} lignes → {sortie}")

    # 5. On conserve un bilan du nettoyage.
    bilan = {"stations": bilan_stations, "ruptures": bilan_ruptures}

    (dossier / "bilan_qualite.json").write_text(
        json.dumps(bilan, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("Bilan qualité :", json.dumps(bilan, ensure_ascii=False))


if __name__ == "__main__":
    main()
