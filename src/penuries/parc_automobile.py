
"""
Préparation des données du parc automobile diesel en 2022.
Source : SDES.
"""

from pathlib import Path
import pandas as pd


def lire_export_csv(chemin: str | Path) -> pd.DataFrame:
    # On lit le fichier en conservant les codes des départements.
    return pd.read_csv(chemin, dtype={"geocode_departement": str})


def normaliser_parc(donnees: pd.DataFrame) -> pd.DataFrame:
    # On garde les voitures diesel de 2022.
    diesel = ["Diesel - thermique", "Diesel - hybride NR"]

    df = donnees.loc[
        (donnees["annee"] == 2022)
        & donnees["carburant"].isin(diesel)
    ].copy()

    # On prépare les codes des départements.
    df["departement"] = (
        df["geocode_departement"].str.strip().str.upper().str.zfill(2)
    )

    # On garde uniquement la France métropolitaine.
    metro = df["departement"].str.fullmatch(r"(?:[0-9]{2}|2A|2B)")
    metro = metro & ~df["departement"].str.startswith(("97", "98"))
    df = df.loc[metro].copy()

    # On utilise le nombre de véhicules et non leur pourcentage.
    df["voitures_diesel"] = pd.to_numeric(df["numerateur"], errors="coerce")

    if df["voitures_diesel"].isna().any() or (df["voitures_diesel"] < 0).any():
        raise ValueError("Certains effectifs de voitures sont invalides.")

    if df.duplicated(["departement", "carburant"]).any():
        raise ValueError("Il y a des doublons dans les données automobiles.")

    # On additionne les deux catégories diesel par département.
    parc = df.groupby("departement", as_index=False)["voitures_diesel"].sum()

    return parc.sort_values("departement").reset_index(drop=True)


def construire_pression(stations: pd.DataFrame, parc: pd.DataFrame) -> pd.DataFrame:
    # On garde les stations ayant déclaré vendre du gazole.
    gazole = stations["carburants_2022"].fillna("").str.split(";")
    s = stations.loc[gazole.map(lambda x: "Gazole" in x)].copy()

    # On compte les stations gazole par département.
    compte = s.groupby("departement")["id_station"].nunique()
    compte = compte.rename("stations_gazole")

    # On associe les voitures diesel et les stations.
    resultat = parc.merge(
        compte,
        on="departement",
        how="inner",
        validate="one_to_one",
    )

    resultat = resultat.loc[resultat["stations_gazole"] > 0].copy()

    # On calcule le nombre de voitures diesel par station.
    resultat["voitures_par_station"] = (
        resultat["voitures_diesel"] / resultat["stations_gazole"]
    )

    return resultat.sort_values("departement").reset_index(drop=True)
