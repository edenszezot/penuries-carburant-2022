
"""
Calcul des entrées, des sorties et des durées de rupture.
"""

import pandas as pd


def transitions(panel: pd.DataFrame) -> pd.DataFrame:
    # On vérifie les colonnes du tableau.
    colonnes = {"id_station", "jour", "en_rupture"}

    if not colonnes.issubset(panel.columns):
        raise ValueError("Il manque des colonnes dans le tableau.")

    x = panel.sort_values(["id_station", "jour"]).copy()

    x["jour"] = pd.to_datetime(x["jour"])

    # On compare chaque station avec sa situation la veille.
    veille = x.groupby("id_station", sort=False)["en_rupture"].shift(1)

    x["precedemment_en_rupture"] = veille
    x["entree"] = x["en_rupture"].eq(True) & veille.eq(False)
    x["sortie"] = x["en_rupture"].eq(False) & veille.eq(True)

    return x


def indicateurs_quotidiens(panel: pd.DataFrame) -> pd.DataFrame:
    x = transitions(panel)

    # Stations pouvant entrer ou sortir de rupture.
    x["eligible_entree"] = x["precedemment_en_rupture"].eq(False)
    x["eligible_sortie"] = x["precedemment_en_rupture"].eq(True)

    # On compte les différents cas pour chaque jour.
    resultat = x.groupby("jour").agg(
        stations=("id_station", "nunique"),
        en_rupture=("en_rupture", "sum"),
        nouvelles=("entree", "sum"),
        retours=("sortie", "sum"),
        a_risque=("eligible_entree", "sum"),
        en_rupture_veille=("eligible_sortie", "sum"),
    ).reset_index()

    # On transforme les effectifs en pourcentages.
    resultat["prevalence_pct"] = 100 * resultat["en_rupture"] / resultat["stations"]

    resultat["incidence_pct"] = (
        100 * resultat["nouvelles"] / resultat["a_risque"].replace(0, float("nan"))
    )

    resultat["retour_pct"] = (
        100 * resultat["retours"] / resultat["en_rupture_veille"].replace(0, float("nan"))
    )

    return resultat


def durees_observees(panel: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    x = transitions(panel)

    premier = x["jour"].min()
    dernier = x["jour"].max()

    # On repère le début de chaque période de rupture.
    x["debut_sequence"] = (
        x["en_rupture"] & x["precedemment_en_rupture"].ne(True)
    )

    x["numero_sequence"] = x.groupby("id_station", sort=False)["debut_sequence"].cumsum()

    # On calcule la durée de chaque période en nombre de jours observés.
    ruptures = x.loc[x["en_rupture"]].groupby(
        ["id_station", "numero_sequence"], sort=False
    ).agg(
        debut=("jour", "min"),
        fin=("jour", "max"),
        jours=("jour", "size"),
    ).reset_index()

    # On écarte les périodes qui touchent les limites de l'étude.
    complete = (ruptures["debut"] > premier) & (ruptures["fin"] < dernier)

    nb_censurees = int((~complete).sum())
    return ruptures.loc[complete].reset_index(drop=True), nb_censurees


