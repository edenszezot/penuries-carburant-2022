
"""
Construction du voisinage entre stations-service.
Deux stations sont voisines si elles sont à 5 km ou moins à vol d'oiseau.
"""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree


TERRE_KM = 6371


def reseau_voisinage(stations: pd.DataFrame, rayon_km: float = 5) -> csr_matrix:
    # On vérifie les coordonnées et le rayon.
    if rayon_km <= 0:
        raise ValueError("Le rayon doit être positif.")

    if not {"latitude", "longitude"}.issubset(stations.columns):
        raise ValueError("Il manque les coordonnées des stations.")

    # On convertit les coordonnées en radians.
    lat = np.deg2rad(stations["latitude"].to_numpy(dtype=float))
    lon = np.deg2rad(stations["longitude"].to_numpy(dtype=float))

    # On place les stations sur une sphère.
    xyz = np.column_stack([
        np.cos(lat) * np.cos(lon),
        np.cos(lat) * np.sin(lon),
        np.sin(lat),
    ])

    # On cherche les stations situées à moins de 5 km.
    arbre = cKDTree(xyz)
    distance = 2 * np.sin(rayon_km / (2 * TERRE_KM))
    voisins = arbre.query_ball_point(xyz, r=distance)

    lignes = []
    colonnes = []
    valeurs = []

    for i, groupe in enumerate(voisins):
        nb_voisins = len(groupe) - (i in groupe)

        if nb_voisins == 0:
            continue

        for j in groupe:
            if j != i:
                lignes.append(i)
                colonnes.append(j)
                valeurs.append(1.0 / nb_voisins)

    # On construit la matrice des voisinages.
    W = csr_matrix(
        (np.asarray(valeurs, dtype=np.float32), (lignes, colonnes)),
        shape=(len(stations), len(stations)),
    )

    return W


def construire_panel_matrices(stations: pd.DataFrame, panel: pd.DataFrame):
    # On classe les stations par identifiant.
    stations = stations.copy()
    stations["id_station"] = stations["id_station"].astype(str)

    stations = (
        stations.sort_values("id_station")
        .drop_duplicates("id_station")
        .reset_index(drop=True)
    )

    # On prépare les dates du panel.
    panel = panel.copy()
    panel["id_station"] = panel["id_station"].astype(str)
    panel["jour"] = pd.to_datetime(panel["jour"])

    dates = np.sort(panel["jour"].unique())

    # Une ligne par station et une colonne par jour.
    matrice = panel.pivot(
        index="id_station",
        columns="jour",
        values="en_rupture",
    )

    matrice = matrice.reindex(
        index=stations["id_station"],
        columns=dates,
    )

    if matrice.isna().any().any():
        raise ValueError("Il manque des observations dans le panel.")

    etats = matrice.to_numpy(dtype=bool)

    # On associe chaque station à son département.
    deps, codes = np.unique(
        stations["departement"].astype(str).to_numpy(),
        return_inverse=True,
    )

    return stations, pd.to_datetime(dates), etats, codes, deps
