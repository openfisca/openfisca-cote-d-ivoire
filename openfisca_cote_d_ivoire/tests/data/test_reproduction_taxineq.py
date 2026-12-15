"""Reproduction des fichiers TaxIneq (Stata) de la Côte d'Ivoire à partir des fichiers bruts de l'ENV 2015.

Ces tests demandent les données sous licence et les fichiers Stata du run ; ils sont sautés sinon :

- ``OPENFISCA_COTE_D_IVOIRE_ENV_2015`` : dossier contenant ``WB/`` (sections de l'enquête) et ``AFD/`` (fichiers
  apurés) ;
- ``OPENFISCA_COTE_D_IVOIRE_TAXINEQ`` : dossier du projet TaxIneq contenant ``resultats/TaxeIneq_*_CIV.dta`` et
  ``data/micro/CIV/wip/`` (fichiers intermédiaires du run). Ces fichiers sont l'oracle : lus seulement ici.

Le fichier de l'alimentation (``aliment_apureT.dta``) manquait lors du portage : la préparation est testée sans
l'alimentation, et les étapes qui en dépendent (totaux de consommation, fichiers CEQ complets) le sont
CONDITIONNELLEMENT aux dépenses alimentaires et à l'autoconsommation du run, reprises des fichiers livrés. Le code qui
lit l'alimentation elle-même n'est pas comparé (voir CHANGELOG).
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from openfisca_cote_d_ivoire.data._stata import lire

ENQUETE = os.environ.get("OPENFISCA_COTE_D_IVOIRE_ENV_2015")
TAXINEQ = os.environ.get("OPENFISCA_COTE_D_IVOIRE_TAXINEQ")

pytestmark = pytest.mark.skipif(
    not (ENQUETE and TAXINEQ and Path(ENQUETE).is_dir() and Path(TAXINEQ).is_dir()),
    reason="données de l'ENV 2015 ou fichiers TaxIneq absents",
)

ALIMENTAIRES = ("exp_food_M", "exp_food_gift_M", "exp_autoconso_M")
DEPENDANTES_ALIMENTATION = {"rev_i_autoconsommation", "cov_m_conso", "cov_m_conso_incl_equipement", "cov_i_conso",
                            "rev_i_autres_transferts", "rev_i_agricoles"}


def wip(fichier):
    return lire(Path(TAXINEQ) / "data/micro/CIV/wip" / fichier)


def resultat(fichier):
    return lire(Path(TAXINEQ) / "resultats" / fichier)


def ecarts(attendu, obtenu, cles, colonnes):
    """Apparie un à un et rend les colonnes qui ne sont pas strictement égales (avec le nombre de lignes)."""
    a = attendu.set_index(cles)
    o = obtenu.set_index(cles)
    assert a.index.is_unique and o.index.is_unique
    assert a.index.sort_values().equals(o.index.sort_values()), "clés différentes"
    o = o.loc[a.index]
    differentes = {}
    for colonne in colonnes:
        x, y = a[colonne], o[colonne]
        if pd.api.types.is_datetime64_any_dtype(x) or x.dtype == object:
            egal = (x.astype(str) == y.astype(str)) | (x.isna() & y.isna())
        else:
            x, y = x.astype(float), y.astype(float)
            egal = (x == y) | (x.isna() & y.isna())
        if not egal.all():
            differentes[colonne] = int((~egal).sum())
    return differentes


@pytest.fixture(scope="module")
def etapes():
    from openfisca_cote_d_ivoire.data.production import etapes

    enquete = Path(ENQUETE)
    return etapes(enquete / "WB", enquete / "AFD", alimentation=False)


@pytest.fixture(scope="module")
def consommation_conditionnelle(etapes):
    """Consommation large avec les dépenses alimentaires (déjà corrigées) du fichier intermédiaire du run, insérées
    avant l'équipement comme dans le do-file, puis totaux recalculés."""
    from openfisca_cote_d_ivoire.data.consommation import totaliser

    _, _, _, conso = etapes
    oracle = wip("all_consowide_hhdata.dta")
    alimentaires = oracle[["hhid"] + [c for c in oracle.columns if c.startswith(ALIMENTAIRES)]]
    equipement = [c for c in conso.columns if c.startswith("exp_equip_K")]
    autres = [c for c in conso.columns if c not in equipement]
    m = conso[autres].merge(alimentaires, on="hhid", how="left", validate="1:1")
    m = m.merge(conso[["hhid"] + equipement], on="hhid", validate="1:1")
    return totaliser(m)


def test_effectifs(etapes):
    hh, individus, indinc, conso = etapes
    assert len(hh) == 12_899
    assert hh.hhid.is_unique and conso.hhid.is_unique
    assert not individus.duplicated(["hhid", "pid"]).any()
    assert not indinc.duplicated(["hhid", "pid"]).any()


def test_menages_et_individus(etapes):
    hh, individus, _, _ = etapes
    colonnes_hh = ["clid", "hhsize", "survdate", "nregion", "region", "depart", "strate", "strata", "stratan",
                   "district", "urban", "pond", "weight", "agehead", "sexhead"]
    colonnes_ind = ["hhsize", "age", "sexe", "linkhead", "occup98", "cov_i_cadre", "cov_i_secteur_publique_prive",
                    "cov_i_secteur_formel_informel", "cov_i_secteur_calage", "independants_taxe", "chiffre_affaire",
                    "benefice", "cov_i_categorie_CGU", "cov_i_no_mere", "cov_i_no_pere", "cov_i_classe_frequente",
                    "cov_i_type_ecole", "weight", "pond", "district", "urban", "depart", "region", "survdate"]
    assert ecarts(wip("hhdata2015.dta"), hh, ["hhid"], colonnes_hh) == {}
    assert ecarts(wip("indata2015.dta"), individus, ["hhid", "pid"], colonnes_ind) == {}


def test_revenus_individuels(etapes):
    _, _, indinc, _ = etapes
    oracle = wip("indinc2015.dta")
    colonnes = [c for c in oracle.columns if c not in ("hhid", "pid", "rev_autocons_hh", "rev_i_autocons")]
    assert ecarts(oracle, indinc, ["hhid", "pid"], colonnes) == {}


def test_consommation_hors_alimentation(etapes):
    _, _, _, conso = etapes
    oracle = wip("all_consowide_hhdata.dta")
    colonnes = [c for c in oracle.columns if c != "hhid" and not c.startswith(ALIMENTAIRES + ("cov_m_conso",))]
    assert ecarts(oracle, conso, ["hhid"], colonnes) == {}


def test_totaux_conditionnels(consommation_conditionnelle):
    """Totaux de consommation, conditionnellement aux dépenses alimentaires du run."""
    oracle = wip("all_consowide_hhdata.dta")
    assert ecarts(oracle, consommation_conditionnelle, ["hhid"], ["cov_m_conso", "cov_m_conso_incl_equipement"]) == {}


def test_fichiers_ceq_sans_alimentation(etapes):
    from openfisca_cote_d_ivoire.data.ceq import PRODUITS, construire

    _, individus, indinc, conso = etapes
    inc_harm, prdt = construire(indinc, individus, conso)
    oracle = resultat("TaxeIneq_inc_harm_CIV.dta")
    assert list(inc_harm.columns) == list(oracle.columns)
    colonnes = [c for c in oracle.columns if c != "pers_id" and c not in DEPENDANTES_ALIMENTATION]
    assert ecarts(oracle, inc_harm, ["pers_id"], colonnes) == {}
    non_alimentaires = PRODUITS[~PRODUITS.variable.str.startswith(("exp_food", "exp_autoconso"))].prod_id
    oracle_prdt = resultat("TaxeIneq_prdt_CIV.dta")
    oracle_prdt = oracle_prdt[oracle_prdt.prod_id.isin(non_alimentaires)]
    assert ecarts(oracle_prdt, prdt, ["hh_id", "prod_id"], ["depense", "bien_durable"]) == {}


def test_fichiers_ceq_conditionnels(etapes, consommation_conditionnelle):
    """Fichiers CEQ complets, conditionnellement à l'alimentation du run (dépenses du fichier intermédiaire,
    autoconsommation individuelle du fichier livré)."""
    from openfisca_cote_d_ivoire.data.ceq import construire

    _, individus, indinc, _ = etapes
    oracle = resultat("TaxeIneq_inc_harm_CIV.dta")
    indinc = indinc.copy()
    pers_id = indinc.hhid.astype("int64").astype(str) + indinc.pid.astype("int64").astype(str).str.zfill(2)
    autoconsommation = oracle.set_index("pers_id").rev_i_autoconsommation
    indinc["rev_i_autocons"] = pers_id.map(autoconsommation).where(lambda s: s != 0)
    inc_harm, prdt = construire(indinc, individus, consommation_conditionnelle)
    assert ecarts(oracle, inc_harm, ["pers_id"], [c for c in oracle.columns if c != "pers_id"]) == {}
    assert ecarts(resultat("TaxeIneq_prdt_CIV.dta"), prdt, ["hh_id", "prod_id"], ["depense", "bien_durable"]) == {}
    # même comparaison, pilotée par le statut déclaré de chaque colonne
    from openfisca_cote_d_ivoire.data.lignage_env_2015 import CONSOMMATION, LIGNAGE, REVENUS

    assert LIGNAGE.orphelines(REVENUS, oracle.columns) == []
    assert LIGNAGE.comparer(REVENUS, oracle, inc_harm, ["pers_id"]) == {}
    assert LIGNAGE.comparer(CONSOMMATION, resultat("TaxeIneq_prdt_CIV.dta"), prdt, ["hh_id", "prod_id"]) == {}


def test_production_arretee_sans_alimentation(tmp_path):
    from openfisca_cote_d_ivoire.data.env_2015 import ALIMENTATION_AFD, FichiersAbsents
    from openfisca_cote_d_ivoire.data.production import produire

    enquete = Path(ENQUETE)
    if (enquete / "AFD" / ALIMENTATION_AFD).is_file():
        pytest.skip("fichier de l'alimentation présent")
    with pytest.raises(FichiersAbsents, match=ALIMENTATION_AFD):
        produire(enquete / "WB", enquete / "AFD", tmp_path / "sortie")
    assert not (tmp_path / "sortie").exists()


def test_produits_alimentaires_du_prdt():
    """La table des produits couvre les 381 produits alimentaires du do-file (127 produits × achat, don,
    autoconsommation)."""
    from openfisca_cote_d_ivoire.data.ceq import PRODUITS

    alimentaires = PRODUITS[PRODUITS.variable.str.startswith(("exp_food", "exp_autoconso"))]
    assert len(alimentaires) == 381
    assert np.array_equal(PRODUITS.prod_id.to_numpy(), np.arange(1, len(PRODUITS) + 1))
