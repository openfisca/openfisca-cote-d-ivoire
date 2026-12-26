"""Toute variable à formule se calcule pour chaque année d'enquête ou de cas type, dans chaque mode.

Gabarit du socle (docs/conventions/tests-modeles.md), d'après openfisca-senegal 0.29.17. Un paramètre qui
s'éteint ou qui n'existe pas encore casse toute formule non découpée par régime ; un cas type d'une seule
année ne le voit pas.
"""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_cote_d_ivoire import CountryTaxBenefitSystem

# Années d'enquête et de cas type : EPAM 1985-1988, ENV 2015, EHCVM 2018, 2019, 2021, 2022 ; années des tests
# YAML et des tests Python du modèle (1978, 2016, 2023) ; 2024 (barème de l'ITS).
YEARS = [
    "1978", "1985", "1986", "1987", "1988", "2015", "2016",
    "2018", "2019", "2021", "2022", "2023", "2024",
    ]

# Variables dont une entrée vient d'un autre paquet. Règle (roadmap, 26/12/2026) : revenus = entrées de l'injecteur ;
# impôts indirects = cadre CEQ (openfisca-ceq-afrique-ouest calcule `tva` et `droits_douane` à partir de la
# consommation et des taux effectifs) ; `impots_indirects` ne se calcule donc pas dans le modèle seul.
OUTSIDE_MODEL: set[str] = {"impots_indirects"}

# Deux modes : inversion du salaire net en brut (défaut) et calcul direct depuis le brut.
MODES = {"inversion": {"inversion": True}, "direct": {"inversion": False}}

# Revenus de la première personne : nets en inversion, bruts sinon.
INCOMES = {
    "inversion": {"salaire": 2e6},
    "direct": {"salaire_brut": 2.5e6},
    }
PERSON_CASES = {"actif": {"age": 40}, "retraite": {"age": 67, "pension_retraite": 1.2e6}}

# Défauts connus du modèle, constatés par ce balayage et NON corrigés ici (une PR par sujet) :
# {(variable, mode): années}. Chaque défaut reste visible ici ; le retirer en le corrigeant.
AVANT_2008 = {"1978", "1985", "1986", "1987", "1988"}
DEPUIS_2015 = set(YEARS) - AVANT_2008
TOUTES = set(YEARS)
KNOWN_FAILURES: dict[tuple[str, str], set[str]] = {}


def _connu(variables, modes, annees):
    for variable in variables:
        for mode in modes:
            KNOWN_FAILURES.setdefault((variable, mode), set()).update(annees)


# (1) Paramètres absents avant 2008 (date conventionnelle 2008-01-01) : impot_revenu[foncier] et
#     impot_revenu.creances[taux] ne sont pas définis (ParameterNotFoundError), alors que les formules les lisent
#     sans découpage par régime. Décision de l'auteur (26/12/2026, option D puis A) : les notes d'historique du CGI
#     (DGI, V2026, art. 156 et 193) listent les textes modificatifs sans valeur ni date d'effet ; aucun texte en
#     libre accès ne date ces taux avant 2008 (IRF : premier texte cité, ord. 2008-381 ; IRC : ord. 87-260 et
#     2007-488 citées, non lues). Le défaut reste déclaré jusqu'à un texte ; ni zéro silencieux ni date reculée.
_connu(["impot_revenu", "impot_revenu_foncier", "impots_directs"], ["direct", "inversion"], AVANT_2008)
_connu(["revenu_foncier_brut"], ["inversion"], AVANT_2008)
_connu(["impot_revenu_creances", "autres_revenus_du_capital_brut"], ["direct", "inversion"], AVANT_2008)

def _situation(mode: str, year: str, case: dict) -> dict:
    """Ménage de deux personnes (référence et conjoint) et un enfant."""
    person = {name: {year: value} for name, value in {**INCOMES[mode], **case}.items()}
    return {
        "persons": {"a": person, "b": {"age": {year: 38}}, "c": {"age": {year: 5}}},
        "households": {"h": {"personnes_de_reference": ["a"], "conjoints": ["b"], "enfants": ["c"]}},
        }


@pytest.mark.parametrize("case", sorted(PERSON_CASES))
@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("mode", sorted(MODES))
def test_every_formula_computes(mode, year, case):
    tbs = CountryTaxBenefitSystem(**MODES[mode])
    simulation = SimulationBuilder().build_from_entities(tbs, _situation(mode, year, PERSON_CASES[case]))
    errors = {}
    for name, variable in sorted(tbs.variables.items()):
        if not variable.formulas or name in OUTSIDE_MODEL:
            continue
        period = year if variable.definition_period in ("year", "eternity") else f"{year}-01"
        try:
            simulation.calculate(name, period)
        except Exception as error:  # noqa: BLE001 - tout échec est rapporté, aucun n'arrête le balayage
            errors[name] = f"{type(error).__name__}: {error}"[:200]
    known = {name for name in errors if year in KNOWN_FAILURES.get((name, mode), ())}
    unexpected = {name: message for name, message in errors.items() if name not in known}
    assert not unexpected, unexpected
