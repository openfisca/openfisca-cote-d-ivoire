"""Inversion exacte du salaire net à payer (inversion.inverser_salaire_net)."""

import time

import numpy as np
import pytest

from openfisca_cote_d_ivoire import CountryTaxBenefitSystem, calculs_salaires
from openfisca_cote_d_ivoire.calculs_salaires import regime_its_2024
from openfisca_cote_d_ivoire.inversion import inverser_salaire_net, points_de_rupture


TAX_BENEFIT_SYSTEM = CountryTaxBenefitSystem(coicop = False)
PARTS = [1, 1.5, 2, 2.5, 3.5, 5]
PERIODES = ['1978', '2016', '2024']


def parametres(periode):
    return TAX_BENEFIT_SYSTEM.parameters(f'{periode}-01-01').prelevements_obligatoires


def salaires_tests(p, parts, regime_2024):
    """Salaires de 0 à 1e9 log-espacés, plus les nets aux points de rupture (et juste autour)."""
    nets_rupture = calculs_salaires.net_a_payer(points_de_rupture(parts, p, regime_2024), parts, p, regime_2024)
    nets_rupture = nets_rupture[nets_rupture <= 1e9]
    return np.concatenate([
        [0.0, 1e-6, 1.0],
        np.logspace(0, 9, 5000),
        nets_rupture,
        nets_rupture * (1 - 1e-9),
        nets_rupture * (1 + 1e-9),
        ])


@pytest.mark.parametrize('periode', PERIODES)
@pytest.mark.parametrize('parts', PARTS)
def test_aller_retour_net_brut_net(periode, parts):
    p = parametres(periode)
    regime_2024 = regime_its_2024(periode)
    net = salaires_tests(p, parts, regime_2024)
    brut = inverser_salaire_net(net, parts, p, regime_2024)
    assert np.all(np.diff(brut[np.argsort(net)]) >= 0)
    net_recalcule = calculs_salaires.net_a_payer(brut, parts, p, regime_2024)
    ecart = np.abs(net_recalcule - net) / np.maximum(np.abs(net), 1)
    assert ecart.max() < 1e-6


@pytest.mark.parametrize('periode', PERIODES)
@pytest.mark.parametrize('parts', PARTS)
def test_aller_retour_brut_net_brut(periode, parts):
    p = parametres(periode)
    regime_2024 = regime_its_2024(periode)
    brut = np.concatenate([[0.0], np.logspace(0, 9.5, 5000), points_de_rupture(parts, p, regime_2024)[:-1]])
    net = calculs_salaires.net_a_payer(brut, parts, p, regime_2024)
    brut_recalcule = inverser_salaire_net(net, parts, p, regime_2024)
    ecart = np.abs(brut_recalcule - brut) / np.maximum(brut, 1)
    assert ecart.max() < 1e-6


def test_salaire_nul_ou_negatif():
    p = parametres('2016')
    brut = inverser_salaire_net(np.array([0.0, -5000.0]), 1, p, False)
    assert np.all(brut == 0)


def test_parts_heterogenes():
    """Plusieurs nombres de parts dans un même tableau : chaque observation garde le sien."""
    p = parametres('2016')
    rng = np.random.default_rng(0)
    parts = rng.choice(PARTS, 10_000)
    net = rng.uniform(0, 5e7, 10_000)
    brut = inverser_salaire_net(net, parts, p, False)
    net_recalcule = calculs_salaires.net_a_payer(brut, parts, p, False)
    assert np.allclose(net_recalcule, net, rtol = 1e-9, atol = 1e-6)


@pytest.mark.parametrize('periode', PERIODES)
def test_performance(periode):
    p = parametres(periode)
    rng = np.random.default_rng(1)
    n = 1_000_000
    parts = rng.choice([1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5], n)
    net = rng.lognormal(14, 1.5, n)
    debut = time.perf_counter()
    inverser_salaire_net(net, parts, p, regime_its_2024(periode))
    assert time.perf_counter() - debut < 5
