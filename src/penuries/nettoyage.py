
"""
Nettoyage des stations et des déclarations de rupture  du 1er septembre au 30 novembre 2022.
"""

from pathlib import Path
import pandas as pd


CARBURANTS = ("Gazole", "SP95", "E10", "SP98")
DEBUT = pd.Timestamp("2022-09-01")
FIN = pd.Timestamp("2022-11-30 23:59:59")


def code_departement(code_postal: object) -> str | None:
    # On retrouve le département avec le code postal.
    if not isinstance(code_postal, str) or len(code_postal) != 5 or not code_postal.isdigit():
        return None

    if code_postal.startswith(("97", "98")):
        return None

    if code_postal.startswith("20"):
        return "2A" if int(code_postal) < 20200 else "2B"

    return code_postal[:2]


def nettoyer_stations(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    copie = df.copy()

    # On prépare les coordonnées et le département.
    copie["latitude"] = pd.to_numeric(copie["latitude"], errors="coerce") / 100_000
    copie["longitude"] = pd.to_numeric(copie["longitude"], errors="coerce") / 100_000
    copie["departement"] = copie["code_postal"].map(code_departement)

    # On définit les critères pour conserver une station.
    actif = copie["nb_maj_periode"].fillna(0) > 0
    localisation = copie["latitude"].between(41, 52) & copie["longitude"].between(-6, 10)
    principales = copie["carburants_2022"].fillna("") != ""
    departement = copie["departement"].notna()

    conserve = actif & localisation & principales & departement

    # On garde une trace des stations écartées.
    bilan = {
        "stations_initiales": len(df),
        "sans_maj_prix": int((~actif).sum()),
        "coordonnees_invalides": int((~localisation).sum()),
        "sans_prix_carburant_principal_2022": int((~principales).sum()),
        "departement_inconnu": int((~departement).sum()),
        "stations_avant_exclusion_dates": int(conserve.sum()),
    }

    propres = copie.loc[conserve].drop_duplicates("id_station").reset_index(drop=True)
    return propres, bilan


def exclure_stations_incompletes(stations: pd.DataFrame, ruptures: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    # On commence par les carburants étudiés.
    x = ruptures.loc[ruptures["carburant"].isin(CARBURANTS)].copy()
    x = x.merge(stations[["id_station", "carburants_2022"]], on="id_station", how="inner")

    # On vérifie que la station a déclaré vendre ce carburant en 2022.
    vendu = [f in str(v).split(";") for f, v in zip(x["carburant"], x["carburants_2022"])]
    x = x.loc[vendu].copy()

    # On repère les déclarations incomplètes qui concernent notre période.
    pertinent = x["debut"].between(DEBUT, FIN) | (
        x["debut"].isna() & x["fin"].between(DEBUT, FIN)
    )

    incomplet = x["debut"].isna() | x["fin"].isna() | (x["fin"] <= x["debut"])

    ids_a_exclure = set(x.loc[pertinent & incomplet, "id_station"])

    propres = stations.loc[
        ~stations["id_station"].isin(ids_a_exclure)
    ].reset_index(drop=True)

    return propres, len(ids_a_exclure)


def nettoyer_ruptures(df: pd.DataFrame, stations: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    # On conserve les carburants étudiés et les ruptures qui croisent la période.
    x = df.loc[df["carburant"].isin(CARBURANTS)].copy()

    dans_periode = (
        x["debut"].notna()
        & (x["debut"] <= FIN)
        & (x["fin"].isna() | (x["fin"] >= DEBUT))
    )

    x = x.loc[dans_periode].copy()
    apres_periode = len(x)

    # On garde seulement les stations retenues.
    x = x.merge(
        stations[["id_station", "departement", "carburants_2022"]],
        on="id_station",
        how="inner",
    )
    apres_stations = len(x)

    # On vérifie que le carburant était déclaré par la station.
    vendu = [f in str(v).split(";") for f, v in zip(x["carburant"], x["carburants_2022"])]
    x = x.loc[vendu].copy()
    apres_carburant = len(x)

    # On calcule la durée et on retire les dates incohérentes.
    x["duree_heures"] = (x["fin"] - x["debut"]).dt.total_seconds() / 3600

    complete = x["debut"].notna() & x["fin"].notna()
    valide = complete & (x["fin"] > x["debut"])

    propres = x.loc[valide].drop(columns="carburants_2022").copy()

    bilan = {
        "ruptures_toutes": len(df),
        "ruptures_principales_recoupant_periode": apres_periode,
        "ruptures_stations_retenues": apres_stations,
        "ruptures_carburant_vendu_2022": apres_carburant,
        "ruptures_sans_date_fin": int(x["fin"].isna().sum()),
        "ruptures_dates_incoherentes": int((complete & ~(x["fin"] > x["debut"])).sum()),
        "ruptures_retenues": len(propres),
    }

    return propres.reset_index(drop=True), bilan


def sauver_csv_compresse(df: pd.DataFrame, chemin: str | Path) -> Path:
    # On enregistre le tableau en CSV compressé.
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False, compression="gzip")
    return chemin
