
"""
Test de l'effet de la pression automobile sur la propagation des pénuries.
On tient compte du département et du jour dans le modèle.
"""

import numpy as np
import pandas as pd
from scipy.stats import t as loi_student

from penuries.propagation import construire_panel_matrices, reseau_voisinage


def estimer_interaction(x: np.ndarray, y: np.ndarray,
                        dep: np.ndarray, groupe: np.ndarray) -> dict:
    # On prépare les données pour la régression.
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    dep = np.asarray(dep, dtype=int)
    groupe = np.asarray(groupe, dtype=int)

    if x.ndim != 2 or x.shape[1] != 2 or len(y) != len(x):
        raise ValueError("Dimensions incorrectes pour le modèle.")

    # On retire les moyennes de chaque groupe département-jour.
    nb_groupes = int(groupe.max()) + 1
    tailles = np.bincount(groupe, minlength=nb_groupes)
    denominateurs = np.maximum(tailles, 1)

    moyennes_x = np.column_stack([
        np.bincount(groupe, weights=x[:, k], minlength=nb_groupes) / denominateurs
        for k in range(2)
    ])

    moyennes_y = np.bincount(
        groupe, weights=y, minlength=nb_groupes
    ) / denominateurs

    xc = x - moyennes_x[groupe]
    yc = y - moyennes_y[groupe]

    # On estime les coefficients de la régression.
    xtx = xc.T @ xc

    if np.linalg.cond(xtx) > 1e10:
        raise ValueError("Les coefficients du modèle ne sont pas identifiables.")

    beta = np.linalg.solve(xtx, xc.T @ yc)
    residus = yc - xc @ beta

    # On calcule les erreurs-types regroupées par département.
    valeurs_dep = np.unique(dep)
    nb_deps = len(valeurs_dep)

    if nb_deps < 8:
        raise ValueError("Pas assez de départements pour le test.")

    scores = np.array([
        xc[dep == d].T @ residus[dep == d]
        for d in valeurs_dep
    ])

    nb_obs = len(y)
    groupes_actifs = int((tailles > 0).sum())
    ddl_res = max(nb_obs - groupes_actifs - x.shape[1], 1)

    inverse = np.linalg.inv(xtx)

    covariance = (
        inverse @ (scores.T @ scores) @ inverse
    ) * (nb_deps / (nb_deps - 1)) * ((nb_obs - 1) / ddl_res)

    erreurs_types = np.sqrt(np.diag(covariance))

    # On peut maintenant interpréter séparément deux coefficients :
    # beta : voisinage à la pression automobile moyenne (standardisée à 0).
    # theta : différence de cette association pour +1 écart-type de pression.
    quantile = float(loi_student.ppf(0.975, nb_deps - 1))
    beta_voisinage, theta = map(float, beta)
    erreur_beta, erreur_theta = map(float, erreurs_types)

    def intervalle(coefficient, erreur):
        return [float(coefficient - quantile * erreur),
                float(coefficient + quantile * erreur)]

    def valeur_p(coefficient, erreur):
        if erreur <= 0:
            return 0.0 if coefficient != 0 else 1.0
        return float(2 * loi_student.sf(abs(coefficient / erreur), df=nb_deps - 1))

    ic_beta = intervalle(beta_voisinage, erreur_beta)
    ic_theta = intervalle(theta, erreur_theta)
    p_beta = valeur_p(beta_voisinage, erreur_beta)
    p_value = valeur_p(theta, erreur_theta)

    return {
        "beta_voisinage": beta_voisinage,
        "erreur_type_beta": erreur_beta,
        "ic_beta_95": ic_beta,
        "p_value_beta": p_beta,
        "effet_voisinage_25pp_points": beta_voisinage * 25,
        "ic_effet_voisinage_25pp_points": [v * 25 for v in ic_beta],
        "theta_interaction": float(theta),
        "erreur_type_theta": float(erreur_theta),
        "ic_theta_95": ic_theta,
        "p_value_bilaterale": p_value,
        "departements_clusters": nb_deps,
        "groupes_departement_jour": groupes_actifs,
        "observations": nb_obs,
        "nouvelles_ruptures": int(y.sum()),
        "effet_interaction_25pp_points": float(theta * 25),
        "ic_effet_25pp_points": [v * 25 for v in ic_theta],
    }


def associations_par_departement(x1: np.ndarray, y: np.ndarray,
                                  departements: np.ndarray, groupes: np.ndarray,
                                  noms_departements: np.ndarray,
                                  pressions: np.ndarray) -> list[dict]:
    # On retire les moyennes des groupes département-jour.
    n = int(groupes.max()) + 1
    comptes = np.bincount(groupes, minlength=n)

    moyenne_x = np.bincount(
        groupes, weights=x1, minlength=n
    ) / np.maximum(comptes, 1)

    moyenne_y = np.bincount(
        groupes, weights=y, minlength=n
    ) / np.maximum(comptes, 1)

    xc = x1 - moyenne_x[groupes]
    yc = y - moyenne_y[groupes]

    resultats = []

    for i, departement in enumerate(noms_departements):
        masque = departements == i

        nb_obs = int(masque.sum())
        nb_ruptures = int(y[masque].sum())
        variation_x = float(xc[masque] @ xc[masque])

        # On écarte les départements avec trop peu d'informations.
        if nb_obs < 500 or nb_ruptures < 20 or variation_x < 0.1:
            continue

        coefficient = float(
            (xc[masque] @ yc[masque]) / variation_x
        )

        resultats.append({
            "departement": str(departement),
            "voitures_par_station": float(pressions[i]),
            "effet_local_25pp_points": coefficient * 25,
            "observations": nb_obs,
            "nouvelles_ruptures": nb_ruptures,
        })

    return resultats


def tester_hypothese(stations: pd.DataFrame, panel: pd.DataFrame,
                     pression: pd.DataFrame, rayon_km: int = 5,
                     debut="2022-09-20", fin="2022-11-20") -> dict:

    # On garde les départements pour lesquels on connaît la pression automobile.
    colonnes = {"departement", "voitures_par_station"}

    if not colonnes.issubset(pression.columns):
        raise ValueError("Il manque les données de pression automobile.")

    p = pression.set_index("departement")["voitures_par_station"]

    s = stations.loc[stations["departement"].isin(p.index)].copy()
    panel = panel.loc[panel["id_station"].isin(s["id_station"])].copy()

    s, dates, statuts, codes, deps = construire_panel_matrices(s, panel)

    if len(deps) < 8:
        raise ValueError("Pas assez de départements avec des données automobiles.")

    # On centre et réduit la pression automobile.
    pression_dep = p.reindex(deps).to_numpy(dtype=float)

    if not np.isfinite(pression_dep).all() or pression_dep.std() <= 1e-10:
        raise ValueError("Pression automobile manquante ou sans variation.")

    pression_standard = (
        (pression_dep - pression_dep.mean()) / pression_dep.std()
    )

    # On calcule la proportion de voisines en rupture.
    W = reseau_voisinage(s, rayon_km)
    nb_voisins = np.diff(W.indptr)

    voisins = np.asarray(
        W @ statuts[:, :-1].astype(np.float32)
    )

    # On garde les stations sans rupture au jour t, sur la période choisie.
    dates_valides = (
        (dates[:-1] >= pd.Timestamp(debut))
        & (dates[:-1] <= pd.Timestamp(fin))
    )

    a_risque = (
        (~statuts[:, :-1])
        & (nb_voisins[:, None] > 0)
        & dates_valides[None, :]
    )

    # On prépare les départements et les groupes département-jour.
    nb_jours = statuts.shape[1] - 1

    dmat = np.broadcast_to(
        codes[:, None], a_risque.shape
    )

    groupe = np.broadcast_to(
        codes[:, None] * nb_jours + np.arange(nb_jours)[None, :],
        a_risque.shape,
    )

    # Les variables utilisées dans la régression.
    x1 = voisins[a_risque]
    depts = dmat[a_risque]

    x = np.column_stack([
        x1,
        x1 * pression_standard[depts],
    ])

    # Y vaut 1 si la station entre en rupture le lendemain.
    y = statuts[:, 1:][a_risque].astype(float)
    groupes_eligibles = groupe[a_risque]

    # On lance le test statistique.
    resultat = estimer_interaction(x, y, depts, groupes_eligibles)

    # Associations descriptives par département.
    resultat["associations_departementales"] = associations_par_departement(
        x1.astype(float),
        y,
        depts,
        groupes_eligibles,
        deps,
        pression_dep,
    )

    # On conserve les informations sur le modèle.
    resultat.update({
        "rayon_km": rayon_km,
        "debut": debut,
        "fin": fin,
        "stations_gazole_avec_voisins": int((nb_voisins > 0).sum()),
        "stations_gazole_total": int(len(s)),
        "departements_pression": int(len(deps)),
        "pression_moyenne": float(pression_dep.mean()),
        "pression_ecart_type": float(pression_dep.std()),
        "unite": "points de pourcentage de risque par +25 points de voisinage et +1 écart-type de pression",
        "test": "H0 : theta = 0 ; H1 : theta != 0",
        "test_voisinage": "H0 : beta = 0 à pression standardisée nulle",
        "methode": "Régression linéaire de probabilité, effets fixes département×jour, SE cluster département",
    })

    return resultat
