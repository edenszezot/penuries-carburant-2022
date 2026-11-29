
"""
Construction des indicateurs quotidiens de pénurie.
"""

import numpy as np
import pandas as pd


HEURE_RELEVE = pd.Timedelta(hours=13)


def panel_station_jour(
    ruptures: pd.DataFrame,
    stations: pd.DataFrame,
    date_debut: str = "2022-09-01",
    date_fin: str = "2022-11-30",
) -> pd.DataFrame:

    # On crée la liste des jours et des stations.
    jours = pd.date_range(date_debut, date_fin, freq="D")
    ids = stations["id_station"].astype(str).to_numpy()

    nb_stations = len(ids)
    nb_jours = len(jours)

    # Chaque station reçoit un numéro pour remplir la matrice.
    indice = pd.Series(np.arange(nb_stations), index=ids)

    # Au départ, aucune station n'est marquée en rupture.
    matrice = np.zeros((nb_stations, nb_jours), dtype=bool)

    dates = (jours + HEURE_RELEVE).to_numpy(dtype="datetime64[ns]")

    # On regarde les épisodes de rupture de chaque station.
    for debut, fin, identifiant in ruptures[["debut", "fin", "id_station"]].itertuples(index=False, name=None):

        k = indice.get(identifiant)

        if k is None or pd.isna(debut) or pd.isna(fin):
            continue

        # On repère les jours où la station est en rupture à 13 h.
        a = int(np.searchsorted(dates, np.datetime64(debut), side="left"))
        b = int(np.searchsorted(dates, np.datetime64(fin), side="left"))

        if b > a:
            matrice[k, max(0, a):min(b, nb_jours)] = True

    # On construit un tableau avec une ligne par station et par jour.
    panel = pd.DataFrame({
        "id_station": np.repeat(ids, nb_jours),
        "jour": np.tile(jours.to_numpy(), nb_stations),
        "en_rupture": matrice.ravel(),
        "departement": np.repeat(stations["departement"].to_numpy(), nb_jours),
    })

    return panel


def ajouter_nouvelles_ruptures(panel: pd.DataFrame) -> pd.DataFrame:

    # On classe les observations par station et par jour.
    x = panel.sort_values(["id_station", "jour"]).copy()

    # On regarde si la station était en rupture la veille.
    veille = x.groupby("id_station", sort=False)["en_rupture"].shift(1)

    # Une nouvelle rupture commence après une journée sans rupture.
    x["nouvelle_rupture"] = x["en_rupture"] & veille.eq(False)

    # On ne connaît pas la situation la veille du premier jour.
    x.loc[x.groupby("id_station", sort=False).head(1).index, "nouvelle_rupture"] = False

    return x


def prevalence(panel: pd.DataFrame, par: str | None = None) -> pd.DataFrame:

    # On peut calculer les indicateurs pour la France ou par département.
    group = ["jour"] if par is None else ["jour", par]

    resultat = panel.groupby(group, observed=True).agg(
        part=("en_rupture", "mean"),
        nouvelles=("nouvelle_rupture", "sum"),
        stations=("id_station", "nunique"),
    ).reset_index()

    resultat["pct_en_rupture"] = 100 * resultat["part"]

    return resultat
