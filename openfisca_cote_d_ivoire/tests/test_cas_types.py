"""Cas types canoniques (openfisca_cote_d_ivoire.cas_types) : définitions, SMIG, valeurs de 2014."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_cote_d_ivoire import CountryTaxBenefitSystem
from openfisca_cote_d_ivoire.cas_types import definitions, situation, smig_mensuel

ANNEE = 2014
SMIG = 60_000


@pytest.fixture(scope="module")
def tbs():
    return CountryTaxBenefitSystem(coicop=False)


def calculer(tbs, nom, annee=ANNEE, **modifications):
    simulation = SimulationBuilder().build_from_entities(tbs, situation(nom, annee, tbs, **modifications))
    return lambda variable: simulation.calculate(variable, str(annee))


def impots_salaires(calcul):
    """IGR + IS + CN (impot_revenu lit aussi les revenus du capital, fournis par le cadre CEQ)."""
    return calcul("impot_general_revenu") + calcul("impot_traitements_salaires") + calcul("contribution_nationale")


def test_definitions():
    cas = definitions()
    assert list(cas)[0] == "celibataire_smig"
    assert all(c["libelle"] for c in cas.values())


@pytest.mark.parametrize(("annee", "attendu"), [(2013, 36_607), (2014, SMIG), (2023, 75_000)])
def test_smig(tbs, annee, attendu):
    assert smig_mensuel(tbs, annee) == attendu


def test_champs_inconnus():
    with pytest.raises(ValueError, match="inconnus"):
        situation("celibataire_smig", ANNEE, None, cadre=True)
    with pytest.raises(ValueError, match="statut"):
        situation("celibataire_smig", ANNEE, None, statut="veuf_divorce")


def test_celibataire_smig(tbs):
    calcul = calculer(tbs, "celibataire_smig")
    assert calcul("salaire_brut")[0] == pytest.approx(12 * SMIG)
    # CNPS retraite 6,3 % (salarié), sous le plafond
    assert calcul("retraite_salarie")[0] == pytest.approx(0.063 * 12 * SMIG)
    assert calcul("nombre_de_parts")[0] == 1


def test_couple_2_enfants(tbs):
    calcul = calculer(tbs, "couple_2_enfants")
    assert calcul("nombre_de_parts")[0] == 3
    # à la main : brut B = 36 × 60 000 = 2 160 000 ; IS = 1,5 % × 80 % × B = 25 920 ; CN : 80 % × B / 12 =
    # 144 000 par mois, 1,5 % × 80 000 + 5 % × 14 000 = 1 900, soit 22 800 ; IGR : R = 85 % × (1 728 000 −
    # 25 920 − 22 800) = 1 427 388, R / 3 = 475 796, (475 796 − 300 000) × 9,09 % × 3 = 47 944
    assert calcul("impot_general_revenu")[0] == pytest.approx(47_944, abs=1)
    assert impots_salaires(calcul)[0] == pytest.approx(96_664, abs=1)


def test_statuts(tbs):
    # célibataire (ou divorcé) avec 2 enfants : 1 + 0,5 + 1 ; veuf avec 2 enfants : 2 + 1
    assert calculer(tbs, "celibataire_smig", nombre_enfants=2)("nombre_de_parts")[0] == 2.5
    assert calculer(tbs, "celibataire_smig", nombre_enfants=2, statut="veuf")("nombre_de_parts")[0] == 3


def test_amendement(tbs):
    calcul = calculer(tbs, "couple_2_enfants", salaires_smig=[3, 1])
    assert calcul("salaire_brut")[1] == pytest.approx(12 * SMIG)
    assert calcul("nombre_de_parts")[0] == 3


def test_retraite(tbs):
    calcul = calculer(tbs, "retraite")
    assert calcul("pension_retraite_brut")[0] == pytest.approx(2 * 12 * SMIG)
    assert calcul("veuf_ve")[0]
    assert impots_salaires(calcul)[0] == 0
