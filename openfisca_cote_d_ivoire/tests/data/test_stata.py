"""Équivalents des gestes Stata et blocs de la préparation (sans données d'enquête)."""

import numpy as np
import pandas as pd
import pytest

from openfisca_cote_d_ivoire.data._stata import f32, mediane_aw, moyenne_ecart_type_aw, niveaux, recode, rowtotal


def test_recode_premiere_regle_et_valeur_sans_regle():
    x = pd.Series([1.0, 3.0, 5.0, np.nan, 9.0])
    assert recode(x, [([1], 10), ((2, 5), 20), ("nonmiss", 0)]).tolist()[:3] == [10, 20, 20]
    sortie = recode(x, [([1], 10)])
    assert sortie[4] == 9 and np.isnan(sortie[3])


def test_rowtotal_float_et_missing():
    a = pd.Series([1.0, np.nan])
    b = pd.Series([0.1, np.nan])
    assert rowtotal(a, b).tolist() == [f32(1.1), 0.0]
    assert np.isnan(rowtotal(a, b, missing=True)[1])


def test_mediane_ponderee():
    x = pd.Series([1.0, 2.0, 3.0, 4.0])
    assert mediane_aw(x, pd.Series([1.0, 1.0, 1.0, 1.0])) == 2.5  # égalité exacte : moyenne avec le suivant
    assert mediane_aw(x, pd.Series([1.0, 1.0, 5.0, 1.0])) == 3.0


def test_ecart_type_poids_analytiques():
    x = pd.Series([1.0, 2.0, 3.0])
    moyenne, ecart_type = moyenne_ecart_type_aw(x, pd.Series([2.0, 2.0, 2.0]))
    assert moyenne == 2.0 and ecart_type == pytest.approx(1.0)


def test_niveaux():
    ln = pd.Series([0.0, 1.5, 3.5, np.nan])
    assert niveaux(ln, 0.0, 1.0, defaut=0).tolist() == [0, 1, 3, 0]


def test_inlist_un_quart_et_secteur_de_calage():
    """``inlist(eb3b, 1/4, ...)`` : 1/4 vaut 0,25 dans une expression Stata, aucune profession n'en relève."""
    from openfisca_cote_d_ivoire.data.menages import SECTEURS, secteur_eb2a

    assert len(SECTEURS) == 376
    texte = pd.Series(["AFFAIRES ETRANGERES", "INCONNU"])
    sortie = secteur_eb2a(texte, pd.Series([np.nan, np.nan]))
    assert sortie[0] == 1 and np.isnan(sortie[1])
    assert secteur_eb2a(texte, pd.Series([3.0, np.nan]))[0] == 3  # une valeur déjà fixée ne change pas


def test_correction_des_aberrants():
    from openfisca_cote_d_ivoire.data.consommation import corriger

    v = pd.Series([100.0] * 20 + [110.0] * 20 + [1e9, 0.0])
    sortie = corriger(v, pd.Series(1.0, index=v.index))
    assert sortie.iloc[-2] in (100.0, 110.0, 105.0)
    assert sortie.iloc[-1] == 0 and sortie.iloc[0] == 100.0


def test_depenses_alimentaires_sur_un_fichier_factice(tmp_path):
    """Alimentation (non vérifiée sur données) : forme de la table et calcul d'une ligne (table relue d'un .dta)."""
    from openfisca_cote_d_ivoire.data._stata import lire
    from openfisca_cote_d_ivoire.data.consommation import DAYINY, WEEKINM, depenses_alimentaires

    t = pd.DataFrame({"hh1": [1.0, 1.0], "hh2": [2.0, 2.0], "mid": [1.0, 3.0], "m4": [700.0, np.nan],
                      "m5": [3000.0, 999999.0], "m6": [20.0, 2.0], "m10": [40.0, np.nan], "m11": [6.0, np.nan],
                      "m13": [100.0, np.nan], "m15": [np.nan, 2.0], "m16": [np.nan, 3.0], "m18": [np.nan, 50.0]})
    chemin = tmp_path / "Section M.dta"
    t.to_stata(chemin, write_index=False)
    sortie = depenses_alimentaires(lire(chemin))
    assert list(sortie.columns) == ["hhid", "exp_food_M1", "exp_food_gift_M1", "exp_autoconso_M1", "exp_food_M3",
                                    "exp_food_gift_M3", "exp_autoconso_M3"]
    achat = (f32(3000 * 12 / DAYINY) + f32(700 * WEEKINM * 12 / DAYINY)) / 2
    assert sortie.exp_food_M1[0] == f32(achat)
    assert sortie.exp_autoconso_M1[0] == f32(f32(365 / 12) * 6 * 100 / DAYINY)
    assert sortie.exp_food_gift_M3[0] == f32(2 * 3 * 50 / DAYINY)
    assert sortie.exp_food_M3[0] == 0  # m5 manquant (999999), m4 manquant


def test_production_refuse_un_dossier_incomplet(tmp_path):
    from openfisca_cote_d_ivoire.data.env_2015 import FichiersAbsents
    from openfisca_cote_d_ivoire.data.production import main

    with pytest.raises(SystemExit):
        main(["produire", "--wb", str(tmp_path), "--afd", str(tmp_path), "--sortie", str(tmp_path / "s")])
    with pytest.raises(FichiersAbsents):
        from openfisca_cote_d_ivoire.data.env_2015 import verifier

        verifier(tmp_path, tmp_path)
