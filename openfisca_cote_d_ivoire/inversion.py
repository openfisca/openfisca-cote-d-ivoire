from openfisca_core.model_api import *
from openfisca_cote_d_ivoire.entities import *

import numpy as np

from openfisca_cote_d_ivoire import calculs_salaires
from openfisca_cote_d_ivoire.calculs_salaires import regime_its_2024


class autres_revenus_du_capital_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu des capitaux brut"

    def formula(individu, period, parameters):
        taux = parameters(period).prelevements_obligatoires.impot_revenu.creances.taux
        return individu('autres_revenus_du_capital', period) / (1 - taux)


class revenu_foncier_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu locatif (foncier) brut"

    def formula(individu, period, parameters):
        taux = parameters(period).prelevements_obligatoires.impot_revenu.foncier
        return individu('revenu_locatif', period) / (1 - taux)


class revenu_non_salarie_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu non salarie brut"

    def formula(individu, period, parameters):
        return individu('revenu_non_salarie', period)


class pension_retraite_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR

    def formula(individu, period, parameters):
        return individu('pension_retraite', period)


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaire brut"

    def formula(person, period, parameters):
        # salaire : salaire net à payer déclaré dans les enquêtes (annuel).
        salaire = person('salaire', period)
        nombre_de_parts = person.household('nombre_de_parts', period)
        p = parameters(period).prelevements_obligatoires
        return inverser_salaire_net(salaire, nombre_de_parts, p, regime_its_2024(period))


# Inversion exacte du salaire net à payer
#
# Le net à payer (calculs_salaires.net_a_payer) est affine par morceaux et strictement croissant
# en brut. On calcule, pour chaque nombre de parts N présent dans les données, tous les points
# de rupture en brut ; entre deux points consécutifs le net est linéaire, donc l'interpolation
# linéaire (np.interp) du brut en fonction du net est exacte. Pas d'itération.

BRUT_MAXIMAL = 1e13  # dernier point de la grille ; au-delà, extrapolation linéaire exacte


def _croisements(grille, valeurs, niveaux):
    """Abscisses où une fonction linéaire par morceaux non décroissante atteint des niveaux.

    grille : abscisses croissantes ; valeurs : valeurs de la fonction en ces abscisses, la
    fonction étant linéaire entre deux abscisses consécutives. Ne renvoie que les niveaux
    atteints sur un segment strictement croissant de la grille.
    """
    niveaux = np.atleast_1d(np.asarray(niveaux, dtype = float))
    v0, v1 = valeurs[:-1], valeurs[1:]
    g0, g1 = grille[:-1], grille[1:]
    dans_segment = (v0[None, :] < niveaux[:, None]) & (niveaux[:, None] <= v1[None, :])
    atteint = dans_segment.any(axis = 1)
    segment = dans_segment.argmax(axis = 1)[atteint]
    niveaux = niveaux[atteint]
    return g0[segment] + (niveaux - v0[segment]) * (g1[segment] - g0[segment]) / (v1[segment] - v0[segment])


def _grille_commune(p, regime_2024):
    """Points de rupture indépendants du nombre de parts (brut annuel)."""
    ir = p.impot_revenu
    seuils_cotisations = 12 * np.asarray(p.prelevements_sociaux.retraite.salarie.thresholds, dtype = float)
    points = [np.array([0.0, BRUT_MAXIMAL]), seuils_cotisations]
    if not regime_2024:
        seuils_cn = np.asarray(ir.contribution_nationale.thresholds, dtype = float)
        points.append(12 * seuils_cn / ir.abattement)
    grille = np.unique(np.concatenate(points))
    return grille[(grille >= 0) & (grille <= BRUT_MAXIMAL)]


def points_de_rupture(nombre_de_parts, p, regime_2024):
    """Bruts annuels où le net à payer change de pente, pour un nombre de parts donné."""
    ir = p.impot_revenu
    grille = _grille_commune(p, regime_2024)
    if regime_2024:
        # Base mensuelle de l'ITS : (brut - cotisations) / 12, strictement croissante.
        base = (grille - calculs_salaires.cotisations_salariales(grille, p)) / 12
        seuils_its = np.asarray(ir.bareme_its.thresholds, dtype = float)
        grille = np.unique(np.concatenate([grille, _croisements(grille, base, seuils_its)]))
        # Point où l'impôt brut égale la RICF (début de l'impôt net positif).
        base = (grille - calculs_salaires.cotisations_salariales(grille, p)) / 12
        impot_brut = ir.bareme_its.calc(base)
        ricf = ir.ricf.calc(np.array([nombre_de_parts], dtype = float))
        grille = np.unique(np.concatenate([grille, _croisements(grille, impot_brut, ricf)]))
    else:
        # Base de l'IGR, strictement croissante en brut : seuils du barème par part x N.
        base = calculs_salaires.base_igr(grille, p)
        seuils_igr = np.asarray(ir.bareme.thresholds, dtype = float) * nombre_de_parts
        grille = np.unique(np.concatenate([grille, _croisements(grille, base, seuils_igr)]))
    return grille


def inverser_salaire_net(salaire, nombre_de_parts, p, regime_2024):
    """Salaire brut annuel correspondant à un salaire net à payer annuel (inversion exacte).

    salaire : net à payer (tableau) ; nombre_de_parts : tableau de même taille (ou scalaire) ;
    p : parameters(period).prelevements_obligatoires ; regime_2024 : ITS réformé ou non.
    Un salaire nul ou négatif donne un brut nul.
    """
    salaire = np.asarray(salaire, dtype = float)
    nombre_de_parts = np.broadcast_to(np.asarray(nombre_de_parts, dtype = float), salaire.shape)
    brut = np.zeros_like(salaire)
    parts_uniques, indices = np.unique(nombre_de_parts, return_inverse = True)
    indices = indices.reshape(salaire.shape)
    for rang, parts in enumerate(parts_uniques):
        selection = indices == rang
        bruts = points_de_rupture(parts, p, regime_2024)
        nets = calculs_salaires.net_a_payer(bruts, parts, p, regime_2024)
        assert np.all(np.diff(nets) > 0), "Le salaire net à payer doit être strictement croissant en brut"
        net_observe = salaire[selection]
        resultat = np.interp(net_observe, nets, bruts)
        # Au-delà du dernier point : prolongement de la dernière pente (le net y reste linéaire).
        pente = (bruts[-1] - bruts[-2]) / (nets[-1] - nets[-2])
        au_dela = net_observe > nets[-1]
        resultat[au_dela] = bruts[-1] + (net_observe[au_dela] - nets[-1]) * pente
        brut[selection] = resultat
    return np.where(salaire > 0, brut, 0.0)
