"""Graphes et lignage de la préparation de l'ENV 2015 (sans données)."""

import os
from pathlib import Path

import pytest

from openfisca_cote_d_ivoire.data.lignage_env_2015 import CONSOMMATION, LIGNAGE, MODULES, REVENUS

DOSSIER_DATA = Path(__file__).resolve().parents[2] / "data"
TAXINEQ = os.environ.get("OPENFISCA_COTE_D_IVOIRE_TAXINEQ")


def test_etapes_et_variables_brutes():
    assert LIGNAGE.verifier_etapes() == []


def test_documentation_a_jour():
    """``data/LIGNAGE.md`` = ``python -m openfisca_cote_d_ivoire.data lignage > openfisca_cote_d_ivoire/data/LIGNAGE.md``."""
    attendu = LIGNAGE.markdown("Lignage des fichiers TaxIneq de l'ENV 2015")
    assert (DOSSIER_DATA / "LIGNAGE.md").read_text(encoding="utf-8") == attendu


@pytest.mark.skipif(not (TAXINEQ and (Path(TAXINEQ) / "do").is_dir()), reason="do-files TaxIneq absents")
def test_lignes_des_do_files():
    assert LIGNAGE.verifier_references(Path(TAXINEQ) / "do") == []


def test_cibles_conformes_a_la_correspondance_du_modele():
    correspondance = pytest.importorskip("openfisca_ceq_afrique_ouest.data_ceq_correspondence")
    attendu = {
        **correspondance.model_by_data_id_variable,
        **correspondance.model_by_data_role_index_variable,
        **correspondance.ceq_input_by_harmonized_variable,
        **correspondance.ceq_intermediate_by_harmonized_variable,
        **correspondance.non_ceq_input_by_harmonized_variable,
        **correspondance.other_model_by_harmonized_person_variable,
    }
    attendu.update({colonne: variable for variable, colonne in correspondance.data_by_model_weight_variable.items()})
    attendu = {c: v for c, v in attendu.items() if c in LIGNAGE.fichier(REVENUS)}
    assert LIGNAGE.verifier_cibles("openfisca-ceq-afrique-ouest", attendu) == []


def test_copie_conforme_du_socle():
    """``_lignage.py`` est une copie de socle-socio-fiscal/src/socle/lignage.py, non modifiée."""
    lignage = pytest.importorskip("socle.lignage")
    assert lignage.verifier_copie(DOSSIER_DATA / "_lignage.py")


def test_colonnes_declarees():
    from openfisca_cote_d_ivoire.data.ceq import COLONNES_REVENUS

    assert LIGNAGE.orphelines(REVENUS, COLONNES_REVENUS) == []
    assert LIGNAGE.orphelines(CONSOMMATION, ["hh_id", "prod_id", "depense", "bien_durable"]) == []


def test_graphes_sans_variable_morte():
    """Toute variable calculée d'une étape sert une colonne de son fichier."""
    from openfisca_cote_d_ivoire.data.production import SORTIES

    for etape, module in MODULES.items():
        assert set(module.GRAPHE.noeuds) - module.GRAPHE.amont(SORTIES[etape]) == set(), etape


def test_graphe_des_menages():
    """Les entrées de l'étape 1a sont des colonnes des sections de l'ENV et des fichiers AFD, nommées dans le
    lignage."""
    from openfisca_cote_d_ivoire.data import menages
    from openfisca_cote_d_ivoire.data.lignage_env_2015 import SOURCES_1A

    assert set(menages.GRAPHE.entrees()) == set(SOURCES_1A)
