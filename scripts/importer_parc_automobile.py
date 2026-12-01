"""Prépare les effectifs départementaux des voitures diesel à partir du SDES.

Utilisation : python scripts/importer_parc_automobile.py CHEMIN_DU_CSV
"""

from pathlib import Path
import sys

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries.parc_automobile import lire_export_csv, normaliser_parc


def main():
    if len(sys.argv) != 2:
        raise SystemExit(
            "Utilisation : python scripts/importer_parc_automobile.py CHEMIN_DU_CSV"
        )

    entree = Path(sys.argv[1]).expanduser()
    if not entree.exists():
        raise SystemExit(f"Fichier introuvable : {entree}")

    parc = normaliser_parc(lire_export_csv(entree))
    sortie = RACINE / "data/propre/parc_diesel_departements.csv"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    parc.to_csv(sortie, index=False)

    print(
        f"Import SDES : {len(parc)} départements, "
        f"{parc.voitures_diesel.sum():,.0f} voitures diesel"
    )
    print("Table produite :", sortie)
    if len(parc) < 80:
        print("Attention : vérifier que l'export couvre les départements attendus.")


if __name__ == "__main__":
    main()
