
"""
Lecture et préparation des données COVID de Santé publique France.
On utilise les nouvelles hospitalisations quotidiennes.
"""

import json
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd


API = "https://www.data.gouv.fr/api/1/datasets/donnees-hospitalieres-relatives-a-lepidemie-de-covid-19/"

FALLBACK = "https://static.data.gouv.fr/resources/donnees-hospitalieres-relatives-a-lepidemie-de-covid-19/20230331-180200/covid-hospit-incid-2023-03-31-18h01.csv"


def trouver_url_covid(timeout: int = 25) -> str:
    # On cherche le fichier des nouvelles hospitalisations sur data.gouv.fr.
    try:
        requete = Request(API, headers={"User-Agent": "Mozilla/5.0"})

        with urlopen(requete, timeout=timeout) as reponse:
            ressources = json.load(reponse)["resources"]

        fichiers = []

        for ressource in ressources:
            url = ressource.get("url") or ""
            titre = ressource.get("title") or ""
            nom = (titre + " " + url).lower()

            if "covid-hospit-incid-" in nom and "incid-reg" not in nom and url.lower().endswith(".csv"):
                fichiers.append(ressource)

        if fichiers:
            dernier = max(fichiers, key=lambda x: x.get("last_modified") or "")
            return dernier["url"]

    except (OSError, ValueError, KeyError):
        pass

    # Si la recherche échoue, on utilise une ancienne version officielle.
    return FALLBACK


def telecharger_covid(destination: str | Path, timeout: int = 55) -> Path:
    cible = Path(destination)
    cible.parent.mkdir(parents=True, exist_ok=True)

    # On évite de télécharger un fichier déjà présent.
    if cible.exists() and cible.stat().st_size > 10000:
        return cible

    url = trouver_url_covid()
    requete = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    temporaire = cible.with_suffix(".tmp")

    try:
        with urlopen(requete, timeout=timeout) as reponse:
            with temporaire.open("wb") as fichier:
                while True:
                    bloc = reponse.read(1024 * 1024)
                    if not bloc:
                        break
                    fichier.write(bloc)

        temporaire.replace(cible)

    except Exception as erreur:
        temporaire.unlink(missing_ok=True)
        raise RuntimeError(
            "Téléchargement impossible. Placer le CSV COVID dans data/brut/covid_hospit_incid.csv."
        ) from erreur

    return cible


def nouvelles_hospitalisations(
    source: str | Path,
    debut: str = "2020-09-01",
    fin: str = "2020-12-15",
) -> pd.DataFrame:

    # On lit le fichier CSV.
    df = pd.read_csv(
        source,
        sep=";",
        dtype={"dep": str, "sexe": str},
        low_memory=False,
    )

    colonnes = {"jour", "incid_hosp", "dep"}

    if not colonnes.issubset(df.columns):
        raise ValueError("Il manque des colonnes dans le fichier COVID.")

    # On garde le total des hospitalisations, sans compter deux fois les sexes.
    if "sexe" in df.columns:
        df = df.loc[df["sexe"].astype(str) == "0"].copy()

    # On prépare les dates, les départements et les hospitalisations.
    df["dep"] = df["dep"].astype("string").str.strip()
    df["jour"] = pd.to_datetime(df["jour"], errors="coerce")
    df["incid_hosp"] = pd.to_numeric(df["incid_hosp"], errors="coerce")

    # On conserve les données valides de France métropolitaine.
    metro = df["dep"].str.fullmatch(r"(?:[0-9]{2}|2A|2B)", na=False)

    df = df.loc[
        metro
        & df["jour"].between(debut, fin)
        & (df["incid_hosp"] >= 0)
    ].copy()

    # On vérifie qu'il n'y a pas de doublons.
    if df.duplicated(["dep", "jour"]).any():
        raise ValueError("Plusieurs lignes pour le même département et le même jour.")

    if df.empty:
        raise ValueError("Aucune donnée COVID trouvée pour cette période.")

    # On additionne les hospitalisations de tous les départements.
    resultat = df.groupby("jour", as_index=False)["incid_hosp"].sum()

    resultat = resultat.rename(columns={"incid_hosp": "hospitalisations"})
    resultat = resultat.sort_values("jour").reset_index(drop=True)

    return resultat
