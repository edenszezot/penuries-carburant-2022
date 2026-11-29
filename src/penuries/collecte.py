
"""
Programme qui collecte les données.
Le XML contient les mises à jour de prix et les épisodes de rupture.
"""

from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from lxml import etree

CARBURANTS = frozenset({"Gazole", "SP95", "E10", "SP98"})


def trouver_source(dossier: str | Path = "data/brut") -> Path:
    # Cherche le fichier local ZIP ou XML.
    dossier = Path(dossier)
    cand = sorted(dossier.glob("*2022*.zip")) + sorted(dossier.glob("*2022*.xml"))

    if not cand:
        raise FileNotFoundError("Aucun fichier de données trouvé dans data/brut.")

    return cand[0]




def lire_source(chemin: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Retourne deux tableaux : stations et ruptures.
    stations, ruptures = [], []

    with ExitStack() as stack:
        chemin = Path(chemin)

        if chemin.suffix.lower() == ".zip":
            archive = stack.enter_context(ZipFile(chemin))
            membres = [n for n in archive.namelist() if n.lower().endswith(".xml")]
            flux = stack.enter_context(archive.open(membres[0]))
        else:
            flux = stack.enter_context(chemin.open("rb"))

        # On parcourt les stations une par une.
        for _, element in etree.iterparse(flux, tag="pdv"):
            identifiant = element.get("id")
            nb_maj_periode = 0
            carburants_2022 = set()

            # On regarde les déclarations de prix de la station.
            for prix in element.iterchildren(tag="prix"):
                date = (prix.get("maj") or "")[:10]
                carburant = prix.get("nom")

                if "2022-01-01" <= date <= "2022-12-31" and carburant in CARBURANTS:
                    carburants_2022.add(carburant)

                if "2022-09-01" <= date <= "2022-11-30":
                    nb_maj_periode += 1

            # On enregistre les informations de la station.
            stations.append({
                "id_station": identifiant,
                "latitude": element.get("latitude"),
                "longitude": element.get("longitude"),
                "code_postal": element.get("cp"),
                "type_route": element.get("pop"),
                "nb_maj_periode": nb_maj_periode,
                "carburants_2022": ";".join(sorted(carburants_2022)),
            })

            # On enregistre les ruptures de cette station.
            for rupture in element.iterchildren(tag="rupture"):
                ruptures.append({
                    "id_station": identifiant,
                    "carburant": rupture.get("nom"),
                    "debut": rupture.get("debut"),
                    "fin": rupture.get("fin"),
                })

            # On libère la mémoire au fur et à mesure.
            element.clear()
            while element.getprevious() is not None:
                del element.getparent()[0]

    # On transforme les listes en tableaux pandas.
    df_stations = pd.DataFrame(stations)
    df_ruptures = pd.DataFrame(ruptures)

    # On convertit les dates des ruptures.
    for col in ("debut", "fin"):
        df_ruptures[col] = pd.to_datetime(df_ruptures[col], errors="coerce")

    return df_stations, df_ruptures
