"""
Crée les principales figures du projet.
"""

from pathlib import Path
import sys

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from penuries.covid import nouvelles_hospitalisations
from penuries.epidemio import normaliser_vague
from penuries.indicateurs import prevalence
from penuries.mesures import indicateurs_quotidiens

BLEU = "#245c87"
ROUGE = "#bd5a3c"
VERT = "#27826f"
GRIS = "#cdd5dc"


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.16)
    ax.set_axisbelow(True)


def figure_une(panel, dossier):
    # Evolution générale des pénuries.
    quotidien = indicateurs_quotidiens(panel)
    national = prevalence(panel)

    periode = quotidien.loc[
        quotidien["jour"].between("2022-09-15", "2022-11-30")
    ].copy()

    pic = periode.loc[periode["prevalence_pct"].idxmax()]

    fig, (ax1, ax2) = plt.subplots(
        2, 1,
        figsize=(10, 6.6),
        sharex=True,
        gridspec_kw={"height_ratios": [1.4, 1], "hspace": 0.22},
    )

    # Part des stations en rupture.
    ax1.plot(periode["jour"], periode["prevalence_pct"], color=BLEU, lw=2.6)
    ax1.scatter([pic["jour"]], [pic["prevalence_pct"]], c=BLEU, s=27, zorder=4)
    ax1.annotate(
        f'{pic["prevalence_pct"]:.1f} % le {pic["jour"]:%d/%m}',
        xy=(pic["jour"], pic["prevalence_pct"]),
        xytext=(10, -28),
        textcoords="offset points",
        fontsize=10,
    )
    ax1.set(
        ylabel="Stations en rupture (%)",
        title="Les ruptures de carburant de septembre à novembre 2022",
    )
    ax1.set_ylim(bottom=0)
    style(ax1)

    # Entrées et sorties de rupture.
    courbes = [
        ("nouvelles", "Débuts de rupture", ROUGE),
        ("retours", "Retours à la normale", VERT),
    ]

    for colonne, etiquette, couleur in courbes:
        moyenne = periode[colonne].rolling(7, min_periods=1, center=True).mean()
        ax2.plot(periode["jour"], moyenne, color=couleur, lw=1.8, label=etiquette)

    ax2.set(
        ylabel="Stations par jour",
        xlabel="Date en 2022",
    )
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax2.legend(loc="upper right", frameon=False, ncol=2, fontsize=9)
    style(ax2)

    fig.text(
        0.12,
        0.012,
        "Statut déclaré à 13 h. Entrées et sorties lissées sur 7 jours.",
        fontsize=8,
        color="#555",
    )

    fig.subplots_adjust(left=0.10, right=0.98, top=0.91, bottom=0.14, hspace=0.24)
    fig.savefig(dossier / "01_evolution.png", dpi=165, bbox_inches="tight")
    plt.close(fig)

    return national


def figure_deux(panel, stations, dossier):
    # Répartition géographique à trois dates.
    positions = stations[["id_station", "latitude", "longitude"]].copy()
    positions["id_station"] = positions["id_station"].astype(str)

    positions = positions.loc[
        positions["latitude"].between(41, 51.5)
        & positions["longitude"].between(-5.7, 9.8)
    ].drop_duplicates("id_station")

    dates = ["2022-10-03", "2022-10-10", "2022-10-17"]

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), sharex=True, sharey=True)

    for ax, date in zip(axes, dates):
        statuts = panel.loc[
            panel["jour"].eq(pd.Timestamp(date)),
            ["id_station", "en_rupture"],
        ].copy()

        statuts["id_station"] = statuts["id_station"].astype(str)

        points = positions.merge(
            statuts,
            on="id_station",
            how="inner",
            validate="one_to_one",
        )

        sans_rupture = points.loc[~points["en_rupture"]]
        en_rupture = points.loc[points["en_rupture"]]

        ax.scatter(
            sans_rupture["longitude"],
            sans_rupture["latitude"],
            s=1.1,
            c=GRIS,
            alpha=0.6,
            rasterized=True,
        )

        ax.scatter(
            en_rupture["longitude"],
            en_rupture["latitude"],
            s=1.7,
            c=ROUGE,
            alpha=0.7,
            rasterized=True,
        )

        ax.set(xlim=(-5.9, 9.8), ylim=(41, 51.6))
        ax.set_aspect(1.35)
        ax.axis("off")

        part = 100 * points["en_rupture"].mean()
        ax.set_title(
            f'{pd.Timestamp(date):%d octobre}\n{part:.0f} % des stations',
            fontsize=11,
        )

    fig.suptitle(
        "En octobre, de plus en plus de stations déclarent une rupture",
        fontsize=13,
        y=0.99,
    )

    legende = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=GRIS,
               markersize=6, label="Sans rupture déclarée"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=ROUGE,
               markersize=6, label="En rupture déclarée"),
    ]

    fig.legend(
        handles=legende,
        loc="lower center",
        ncol=2,
        frameon=False,
        bbox_to_anchor=(0.5, 0.035),
    )

    fig.text(
        0.5,
        0.005,
        "France métropolitaine, stations retenues pour l'analyse.",
        ha="center",
        fontsize=8,
        color="#555",
    )

    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.13, wspace=0.01)
    fig.savefig(dossier / "02_repartition.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def figure_trois(national, dossier, source):
    # Comparaison avec la vague COVID.
    covid = nouvelles_hospitalisations(source)

    if len(covid) < 30:
        raise ValueError("Le fichier COVID ne contient pas assez d'observations.")

    carburant, _ = normaliser_vague(national, "nouvelles", "2022-09-20", "2022-11-30")
    covid_norme, _ = normaliser_vague(covid, "hospitalisations", "2020-09-01", "2020-12-15")

    fig, ax = plt.subplots(figsize=(10, 4.5))

    ax.plot(
        carburant["jours_du_pic"],
        carburant["pic_100"],
        color=BLEU,
        lw=2.6,
        label="Nouvelles stations en rupture (2022)",
    )

    ax.plot(
        covid_norme["jours_du_pic"],
        covid_norme["pic_100"],
        color=ROUGE,
        lw=2.6,
        label="Nouvelles hospitalisations COVID (2020)",
    )

    ax.axvline(0, color="#777", ls=":", lw=1.4)

    ax.set(
        xlim=(-45, 45),
        ylim=(0, 130),
        xlabel="Nombre de jours avant ou après le pic",
        ylabel="Activité de chaque crise (pic = 100)",
        title="Deux courbes qui montent et descendent, mais à des rythmes différents",
    )

    ax.legend(loc="upper left", frameon=False, fontsize=9)
    style(ax)

    fig.text(
        0.10,
        0.005,
        "Séries lissées sur 7 jours. On compare des rythmes, pas des transmissions.",
        fontsize=8,
        color="#555",
    )

    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(dossier / "03_covid.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    dossier = RACINE / "figures"
    dossier.mkdir(exist_ok=True)

    panel = pd.read_csv(
        RACINE / "data/propre/panel.csv.gz",
        parse_dates=["jour"],
        dtype={"id_station": str, "departement": str},
    )

    stations = pd.read_csv(
        RACINE / "data/propre/stations.csv.gz",
        dtype={"id_station": str},
    )

    national = figure_une(panel, dossier)
    figure_deux(panel, stations, dossier)

    source_covid = RACINE / "data/brut/covid_hospit_incid.csv"

    if source_covid.exists():
        figure_trois(national, dossier, source_covid)
        print("Comparaison COVID générée depuis", source_covid)
    else:
        print("Comparaison COVID absente : ajouter le fichier officiel puis relancer.")

    figures = sorted(dossier.glob("*.png"))
    print("Figures disponibles :", ", ".join(f.name for f in figures))


if __name__ == "__main__":
    main()