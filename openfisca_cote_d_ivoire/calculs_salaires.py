"""Fonctions numpy pures du passage du salaire brut au salaire net à payer.

Partagées par les formules des variables (``variables/prelevements_obligatoires``) et par
l'inversion net -> brut (``inversion.py``), pour qu'une seule écriture de la législation serve
aux deux sens.

Tous les montants sont annuels (salaire mensuel supposé constant : les barèmes mensuels sont
appliqués au douzième). ``p`` désigne le nœud ``parameters(period).prelevements_obligatoires``.

Avant 2024 : net = brut - cotisations salariales - IS - CN - IGR, avec
    IS  = 1,5 % x 80 % x brut,
    CN  = 12 x barème mensuel CN(80 % x brut / 12),
    R   = [80 % x brut - (IS + CN)] x 85 %   (base de l'IGR, DGI 2022 p. 20),
    IGR = N x barème(R / N).
À partir de 2024 (ordonnance n° 2023-719) : net = brut - cotisations salariales - ITS, avec
    ITS = 12 x max(barème ITS((brut - cotisations) / 12) - RICF(N), 0).
"""

import numpy as np

from openfisca_core import periods


DEBUT_ITS_2024 = periods.instant('2024-01-01')


def regime_its_2024(period):
    """Vrai si la période relève de l'ITS réformé (revenus à partir du 1er janvier 2024)."""
    return periods.period(period).start >= DEBUT_ITS_2024


def retraite_salarie(brut, p):
    return 12 * p.prelevements_sociaux.retraite.salarie.calc(np.asarray(brut, dtype = float) / 12)


def cotisations_salariales(brut, p):
    return retraite_salarie(brut, p)


def impot_salaires(brut, p):
    """Impôt sur les salaires (IS), avant 2024."""
    ir = p.impot_revenu
    return ir.impot_salaires * ir.abattement * np.asarray(brut, dtype = float)


def contribution_nationale(brut, p):
    """Contribution nationale (CN), avant 2024."""
    ir = p.impot_revenu
    return 12 * ir.contribution_nationale.calc(ir.abattement * np.asarray(brut, dtype = float) / 12)


def base_igr(brut, p):
    """Revenu net imposable à l'IGR R = [80 % B - (IS + CN)] x 85 %, avant 2024."""
    ir = p.impot_revenu
    brut = np.asarray(brut, dtype = float)
    return ir.abattement_igr * (
        ir.abattement * brut - impot_salaires(brut, p) - contribution_nationale(brut, p)
        )


def igr(base, nombre_de_parts, p):
    """IGR = N x barème(R / N), avant 2024."""
    nombre_de_parts = np.asarray(nombre_de_parts, dtype = float)
    return nombre_de_parts * p.impot_revenu.bareme.calc(np.asarray(base, dtype = float) / nombre_de_parts)


def its_mensuel(base_mensuelle, nombre_de_parts, p):
    """ITS mensuel après RICF (avant réduction des retraités), à partir de 2024."""
    ir = p.impot_revenu
    impot_brut = ir.bareme_its.calc(np.asarray(base_mensuelle, dtype = float))
    ricf = ir.ricf.calc(np.asarray(nombre_de_parts, dtype = float))
    return np.maximum(impot_brut - ricf, 0)


def its_2024(brut, nombre_de_parts, p):
    """ITS annuel sur un salaire seul (sans pension), à partir de 2024."""
    brut = np.asarray(brut, dtype = float)
    return 12 * its_mensuel((brut - cotisations_salariales(brut, p)) / 12, nombre_de_parts, p)


def net_a_payer(brut, nombre_de_parts, p, regime_2024):
    """Salaire net à payer annuel en fonction du brut annuel et du nombre de parts."""
    brut = np.asarray(brut, dtype = float)
    imposable = brut - cotisations_salariales(brut, p)
    if regime_2024:
        return imposable - its_2024(brut, nombre_de_parts, p)
    return (
        imposable
        - impot_salaires(brut, p)
        - contribution_nationale(brut, p)
        - igr(base_igr(brut, p), nombre_de_parts, p)
        )
