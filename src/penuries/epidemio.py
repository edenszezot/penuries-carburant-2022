
"""
Comparaison de la forme des vagues de pénurie et de COVID.
"""

import pandas as pd


def lisser(serie: pd.Series, fenetre: int = 7) -> pd.Series:
    # On calcule une moyenne mobile sur 7 jours.
    valeurs = pd.to_numeric(serie, errors="coerce")
    return valeurs.rolling(fenetre, center=True, min_periods=1).mean()


def phases_vague(df: pd.DataFrame, colonne: str, debut: str, fin: str) -> dict:
    # On garde les données de la période choisie.
    x = df.loc[df["jour"].between(debut, fin), ["jour", colonne]].copy()
    x = x.sort_values("jour")
    x[colonne] = pd.to_numeric(x[colonne], errors="coerce")
    x = x.dropna()

    if len(x) < 12 or (x[colonne] < 0).any() or x[colonne].max() <= 0:
        raise ValueError("Données insuffisantes pour étudier une vague.")

    x["lisse"] = lisser(x[colonne])

    # On cherche le pic de la courbe lissée.
    position_pic = int(x["lisse"].to_numpy().argmax())
    pic = x.iloc[position_pic]

    # On définit un seuil à partir du niveau initial.
    niveau_initial = float(x["lisse"].iloc[:15].median())
    seuil = niveau_initial + 0.25 * (float(pic["lisse"]) - niveau_initial)

    # On cherche le début de la montée et le retour sous le seuil.
    avant = x.iloc[15:position_pic + 1]
    apres = x.iloc[position_pic + 1:]

    montee = avant.loc[avant["lisse"] >= seuil]
    descente = apres.loc[apres["lisse"] <= seuil]

    depart = montee["jour"].iloc[0] if not montee.empty else pd.NaT
    retour = descente["jour"].iloc[0] if not descente.empty else pd.NaT

    def nb_jours(date1, date2):
        if pd.isna(date1) or pd.isna(date2):
            return None
        return int((date2 - date1).days)

    return {
        "debut_croissance": depart,
        "date_pic": pic["jour"],
        "retour_seuil": retour,
        "valeur_pic_lissee": float(pic["lisse"]),
        "seuil_25pct_excès": seuil,
        "niveau_initial": niveau_initial,
        "jours_monte": nb_jours(depart, pic["jour"]),
        "jours_descente": nb_jours(pic["jour"], retour),
        "couverture_gauche_complete": bool(pd.notna(depart) and depart > x["jour"].iloc[14]),
        "couverture_droite_complete": bool(pd.notna(retour)),
    }


def normaliser_vague(df: pd.DataFrame, colonne: str, debut: str, fin: str) -> tuple[pd.DataFrame, dict]:
    # On repère le pic et les différentes phases.
    resultat = phases_vague(df, colonne, debut, fin)

    x = df.loc[df["jour"].between(debut, fin), ["jour", colonne]].copy()
    x = x.sort_values("jour")
    x["lisse"] = lisser(x[colonne])

    # Le pic devient le jour 0 et vaut 100.
    x["jours_du_pic"] = (x["jour"] - resultat["date_pic"]).dt.days
    x["pic_100"] = 100 * x["lisse"] / resultat["valeur_pic_lissee"]

    return x, resultat
