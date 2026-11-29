
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from penuries.nettoyage import code_departement
from penuries.indicateurs import panel_station_jour, ajouter_nouvelles_ruptures


def test_codes_postaux():
    assert code_departement("01000") == "01"
    assert code_departement("20000") == "2A"
    assert code_departement("20200") == "2B"
    assert code_departement("97100") is None
    assert code_departement("bad") is None


def test_nouvelle_rupture():
    # Une station tombe en rupture le 1er octobre à 18 h.
    stations = pd.DataFrame({
        "id_station": ["A"],
        "departement": ["75"],
    })

    ruptures = pd.DataFrame({
        "id_station": ["A"],
        "debut": [pd.Timestamp("2022-10-01 18:00")],
        "fin": [pd.Timestamp("2022-10-03 10:00")],
    })

    panel = panel_station_jour(
        ruptures, stations, "2022-10-01", "2022-10-03"
    )
    panel = ajouter_nouvelles_ruptures(panel)

    assert panel["en_rupture"].tolist() == [False, True, False]
    assert panel["nouvelle_rupture"].tolist() == [False, True, False]
