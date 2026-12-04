
"""
Graphique de la pression automobile et des ruptures par département.
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt


RACINE = Path(__file__).resolve().parents[1]


def main():
    # On récupère les résultats du modèle.
    fichier = RACINE / "data/propre/test_pression_automobile.json"

    if not fichier.exists():
        raise SystemExit("Il faut d'abord lancer l'estimation du modèle.")

    resultat = json.loads(fichier.read_text(encoding="utf-8"))
    points = resultat["associations_departementales"]

    if len(points) < 8:
        raise ValueError("Pas assez de départements pour tracer le graphique.")

    # On prépare les deux variables du graphique.
    x = [p["voitures_par_station"] for p in points]
    y = [p["effet_local_25pp_points"] for p in points]

    # Le graphique est descriptif : les coefficients du modèle sont dans le notebook.
    # Les marges sont calculées automatiquement pour éviter les étiquettes coupées.
    # On crée le nuage de points.
    fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")

    ax.scatter(x, y, s=24, alpha=0.68, color="#2a648f")
    ax.axhline(0, color="#777", lw=1, ls=":")

    ax.set(
        title="Pression automobile et ruptures",
        xlabel="Voitures diesel par station",
        ylabel="Variation du risque (points de %)",
    )

    ax.grid(axis="y", alpha=0.15)
    ax.spines[["top", "right"]].set_visible(False)


    # On enregistre le graphique.
    sortie = RACINE / "figures/05_pression_automobile.png"
    sortie.parent.mkdir(exist_ok=True)

    fig.savefig(sortie, dpi=165, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)

    print("Graphique créé :", sortie)


if __name__ == "__main__":
    main()
