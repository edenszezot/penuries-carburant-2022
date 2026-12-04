"""Prépare les données et génère les analyses du rapport."""

from pathlib import Path
import subprocess
import sys

RACINE = Path(__file__).resolve().parents[1]
SCRIPTS = (
    "preparer_donnees.py",
    "graphiques_essentiels.py",
    "estimer_pression_automobile.py",
    "analyser_voisinage.py",
)


def main():
    for nom in SCRIPTS:
        print(f"Exécution de {nom}...", flush=True)
        subprocess.run(
            [sys.executable, str(RACINE / "scripts" / nom)],
            cwd=RACINE,
            check=True,
        )
    print("Analyses terminées.")


if __name__ == "__main__":
    main()
