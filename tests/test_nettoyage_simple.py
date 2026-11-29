
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from penuries.nettoyage import exclure_stations_incompletes, nettoyer_ruptures


def stations_exemple():
    return pd.DataFrame({
        "id_station": ["A", "B", "C"],
        "departement": ["75", "75", "75"],
        "carburants_2022": ["Gazole", "Gazole", "Gazole"],
    })


def test_station_incomplete():
    # A est incomplète en octobre, B a une vieille rupture, C est complète.
    ruptures = pd.DataFrame({
        "id_station": ["A", "B", "C"],
        "carburant": ["Gazole", "Gazole", "Gazole"],
        "debut": pd.to_datetime(["2022-10-02", "2018-01-01", "2022-10-02"]),
        "fin": pd.to_datetime([None, None, "2022-10-03"]),
    })

    stations, nb_exclues = exclure_stations_incompletes(
        stations_exemple(), ruptures
    )

    assert nb_exclues == 1
    assert set(stations["id_station"]) == {"B", "C"}


def test_duree_ruptures():
    # Une rupture longue et une rupture de 20 minutes.
    ruptures = pd.DataFrame({
        "id_station": ["A", "A"],
        "carburant": ["Gazole", "Gazole"],
        "debut": [
            pd.Timestamp("2022-09-01"),
            pd.Timestamp("2022-10-10 12:00"),
        ],
        "fin": [
            pd.Timestamp("2022-11-01"),
            pd.Timestamp("2022-10-10 12:20"),
        ],
    })

    stations = stations_exemple().iloc[[0]]
    ruptures_propres, bilan = nettoyer_ruptures(ruptures, stations)

    assert len(ruptures_propres) == 2
    assert bilan["ruptures_retenues"] == 2
