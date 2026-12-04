"""Compare l'association de voisinage pour trois distances (2, 5 et 10 km)."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries.indicateurs import panel_station_jour
from penuries.parc_automobile import construire_pression
from penuries.propagation_pression import tester_hypothese


def main():
    dossier = RACINE / "data/propre"
    fichier_parc = dossier / "parc_diesel_departements.csv"
    if not fichier_parc.exists():
        raise SystemExit("Importer d'abord le CSV automobile (voir README.md).")

    stations = pd.read_csv(
        dossier / "stations.csv.gz", dtype={"id_station": str, "departement": str}
    )
    ruptures = pd.read_csv(
        dossier / "ruptures.csv.gz", dtype={"id_station": str},
        parse_dates=["debut", "fin"]
    )
    parc = pd.read_csv(fichier_parc, dtype={"departement": str})

    pression = construire_pression(stations, parc)
    gazole = stations["carburants_2022"].fillna("").str.split(";")
    stations = stations.loc[gazole.map(lambda x: "Gazole" in x)].copy()
    ruptures = ruptures.loc[ruptures["carburant"] == "Gazole"].copy()
    panel = panel_station_jour(ruptures, stations)

    lignes = []
    for rayon in (2, 5, 10):
        print(f"Estimation avec un rayon de {rayon} km...", flush=True)
        resultat = tester_hypothese(stations, panel, pression, rayon_km=rayon)
        lignes.append({
            "rayon_km": rayon,
            "observations": resultat["observations"],
            "stations_avec_voisins": resultat["stations_gazole_avec_voisins"],
            "beta_voisinage": resultat["beta_voisinage"],
            "p_value_beta": resultat["p_value_beta"],
            "effet_voisinage_25pp_points": resultat["effet_voisinage_25pp_points"],
            "ic_beta_bas_25pp": resultat["ic_effet_voisinage_25pp_points"][0],
            "ic_beta_haut_25pp": resultat["ic_effet_voisinage_25pp_points"][1],
            "theta_interaction": resultat["theta_interaction"],
            "p_value_theta": resultat["p_value_bilaterale"],
            "effet_interaction_25pp_points": resultat["effet_interaction_25pp_points"],
            "ic_theta_bas_25pp": resultat["ic_effet_25pp_points"][0],
            "ic_theta_haut_25pp": resultat["ic_effet_25pp_points"][1],
        })

    tableau = pd.DataFrame(lignes)
    sortie_csv = dossier / "robustesse_rayons.csv"
    tableau.to_csv(sortie_csv, index=False)

    # Deux paramètres, même lecture : coefficient et intervalle de confiance.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharey=True)
    specifications = [
        ("effet_voisinage_25pp_points", "ic_beta_bas_25pp", "ic_beta_haut_25pp",
         "Voisinage à pression moyenne"),
        ("effet_interaction_25pp_points", "ic_theta_bas_25pp", "ic_theta_haut_25pp",
         "Interaction avec la pression"),
    ]
    rayons = tableau["rayon_km"].to_numpy()

    for ax, (nom, bas, haut, titre) in zip(axes, specifications):
        valeurs = tableau[nom].to_numpy()
        incertitudes = np.vstack([
            valeurs - tableau[bas].to_numpy(),
            tableau[haut].to_numpy() - valeurs,
        ])
        ax.errorbar(valeurs, rayons, xerr=incertitudes,
                    fmt="o", color="#245c83", capsize=4, markersize=6)
        ax.axvline(0, color="#888888", linestyle="--", linewidth=1)
        ax.set_title(titre)
        ax.set_xlabel("Variation du risque (points de %)")
        ax.set_yticks([2, 5, 10], labels=["2 km", "5 km", "10 km"])
        ax.set_ylim(11.5, 0.5)
        ax.grid(axis="x", alpha=0.15)
        ax.spines[["top", "right"]].set_visible(False)

    axes[0].set_ylabel("Rayon de voisinage")
    fig.suptitle("Association avec les ruptures voisines : sensibilité au rayon", fontsize=12)
    fig.text(0.5, 0.015,
             "Effets pour +25 points de voisines en rupture ; à droite, +1 écart-type de pression. "
             "Les échantillons varient selon le rayon.",
             ha="center", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.055, 1, 0.94))

    sortie_png = RACINE / "figures/06_robustesse_rayons.png"
    sortie_png.parent.mkdir(exist_ok=True)
    fig.savefig(sortie_png, dpi=165)
    plt.close(fig)

    print(tableau[["rayon_km", "observations", "beta_voisinage",
                   "p_value_beta", "theta_interaction", "p_value_theta"]]
          .round(5).to_string(index=False))
    print("Tableau :", sortie_csv)
    print("Figure :", sortie_png)


if __name__ == "__main__":
    main()
