"""Deux contrôles simples des coefficients du modèle statistique."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from penuries.propagation_pression import estimer_interaction


def exemples():
    rng = np.random.default_rng(42)
    # 12 départements et 5 journées, 20 stations par groupe.
    dep = np.repeat(np.arange(12), 100)
    jour = np.tile(np.repeat(np.arange(5), 20), 12)
    groupe = dep * 5 + jour
    voisinage = rng.uniform(0, 1, len(dep))
    pression = np.repeat(np.linspace(-1, 1, 12), 100)
    x = np.column_stack([voisinage, voisinage * pression])
    y = 0.1 + 0.2 * voisinage - 0.04 * voisinage * pression
    y += rng.normal(0, 0.05, len(dep))
    return x, y, dep, groupe


def test_coefficient_voisinage():
    x, y, dep, groupe = exemples()
    r = estimer_interaction(x, y, dep, groupe)
    assert 0.1 < r["beta_voisinage"] < 0.3
    assert r["ic_beta_95"][0] < r["beta_voisinage"] < r["ic_beta_95"][1]
    assert 0 <= r["p_value_beta"] <= 1
    assert r["observations"] == len(y)


def test_interaction_et_conversion():
    x, y, dep, groupe = exemples()
    r = estimer_interaction(x, y, dep, groupe)
    assert -0.15 < r["theta_interaction"] < 0.05
    assert np.isclose(r["effet_interaction_25pp_points"],
                      25 * r["theta_interaction"])
    assert np.isclose(r["effet_voisinage_25pp_points"],
                      25 * r["beta_voisinage"])
