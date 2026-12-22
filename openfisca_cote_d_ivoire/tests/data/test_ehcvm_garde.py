"""Garde de non-régression du builder EHCVM Côte d'Ivoire (2018 et 2021), posée le 23/12/2026 AVANT le déplacement
du code vers un module générique dans openfisca-ceq-afrique-ouest (étape A4 du plan TaxIneq).

Valeurs figées ici (pas dans un fichier généré) : nombre de lignes, empreinte ``hash_pandas_object`` du tableau
individuel et du fichier produits, totaux pondérés (``pond_i``) de chaque colonne numérique de ``inc``, comptes de
NaN, totaux non pondérés du fichier produits. Tolérance relative 1e-12 sur les totaux ; empreintes exactes (elles
dépendent aussi des types : un changement de type sans changement de valeur les fait échouer, c'est voulu).
Un changement VOULU d'un chiffre met à jour ce fichier dans le même commit, avec son motif.
"""

import math

import pytest

from openfisca_cote_d_ivoire.data import ehcvm_2018, ehcvm_2021

import pandas as pd

REFERENCE = {'2018': {'inc_hash': 9166794416083875148,  # 23/12, correction activ7j 2018 (était 4266690994931738294)
          'inc_lignes': 61116,
          'inc_nan': {'cov_i_cadre': 35798,
                      'cov_i_categorie_CGU': 61116,
                      'cov_i_chomage': 10463,
                      'cov_i_classe_frequente': 46230,
                      'cov_i_inactif': 10463,
                      'cov_i_no_mere': 32814,
                      'cov_i_no_pere': 37355,
                      'cov_i_secteur_activite': 61116,
                      'cov_i_secteur_calage': 61116,
                      'cov_i_secteur_formel_informel': 35798,
                      'cov_i_secteur_publique_prive': 35798,
                      'cov_i_type_ecole': 47825},
          'inc_totaux': {'cov_i_age': 578077660.1498365,
                         'cov_i_cadre': 77689040.20742798,
                         'cov_i_categorie_CGU': 0.0,
                         'cov_i_chomage': 373176.75371456146,
                         'cov_i_classe_frequente': 19773654.47455883,
                         'cov_i_conso': 13231340579849.098,
                         'cov_i_inactif': 12641597.202357292,  # 23/12 : libellé 2018 « TF ne cherchant pas » (était 10891219.910801888)
                         'cov_i_lien_cm': 81983690.64153957,
                         'cov_i_no_mere': 31533773.718266487,
                         'cov_i_no_pere': 10469329.064695358,
                         'cov_i_secteur_activite': 0.0,
                         'cov_i_secteur_calage': 0.0,
                         'cov_i_secteur_formel_informel': 782608.4286193848,
                         'cov_i_secteur_publique_prive': 367165.0125961304,
                         'cov_i_sexe': 38842347.95481968,
                         'cov_i_statut_matrimonial': 39987294.69155693,
                         'cov_i_type_ecole': 4498130.60541153,
                         'cov_m_conso': 69018700695204.81,
                         'cov_m_conso_incl_equipement': 69018700695204.81,
                         'cov_m_proprietaire': 13373337.372813225,
                         'cov_m_region': 321593916.94507885,
                         'cov_m_taille': 159656738.4634905,
                         'cov_m_urbain_rural': 38517759.81974411,
                         'pond_i': 19740215504.26291,
                         'rev_i_agricoles': 994028842634.7502,
                         'rev_i_autoconsommation': 756272841464.5358,
                         'rev_i_autres': 96913690506.75201,
                         'rev_i_autres_revenus_capital': 12281041548.324585,
                         'rev_i_autres_transferts': 634632998460.409,
                         'rev_i_independants_Ntaxe': 697077959480.5691,
                         'rev_i_independants_taxe': 429490603731.6351,
                         'rev_i_locatifs': 117562480881.47202,
                         'rev_i_loyers_imputes': 723841753427.7986,
                         'rev_i_pensions': 118527705423.10379,
                         'rev_i_salaires_formels': 2002719459381.9868,
                         'rev_i_salaires_informels': 1570756562778.7502,
                         'rev_i_transferts_publics': 2697425992.2281904},
          'prdt_colonnes': ['hh_id', 'prod_id', 'depense', 'bien_durable'],
          'prdt_hash': 6817413683941668206,
          'prdt_lignes': 519337,
          'prdt_totaux': {'bien_durable': 4853.0, 'depense': 25620360579.813515, 'prod_id': 77340893.0}},
 '2021': {'inc_hash': 3329505910881841597,
          'inc_lignes': 64491,
          'inc_nan': {'cov_i_cadre': 38197,
                      'cov_i_categorie_CGU': 64491,
                      'cov_i_chomage': 9567,
                      'cov_i_classe_frequente': 47404,
                      'cov_i_inactif': 9567,
                      'cov_i_no_mere': 33858,
                      'cov_i_no_pere': 37918,
                      'cov_i_secteur_activite': 64491,
                      'cov_i_secteur_calage': 64491,
                      'cov_i_secteur_formel_informel': 38197,
                      'cov_i_secteur_publique_prive': 38197,
                      'cov_i_type_ecole': 48910},
          'inc_totaux': {'cov_i_age': 715158501.5007324,
                         'cov_i_cadre': 90298209.6176529,
                         'cov_i_categorie_CGU': 0.0,
                         'cov_i_chomage': 413685.07876968384,
                         'cov_i_classe_frequente': 25088185.882728577,
                         'cov_i_conso': 16702064508865.648,
                         'cov_i_inactif': 16162195.090408325,
                         'cov_i_lien_cm': 96468538.35557556,
                         'cov_i_no_mere': 36162903.683094025,
                         'cov_i_no_pere': 12547353.596485138,
                         'cov_i_secteur_activite': 0.0,
                         'cov_i_secteur_calage': 0.0,
                         'cov_i_secteur_formel_informel': 919544.3426780701,
                         'cov_i_secteur_publique_prive': 400988.3485145569,
                         'cov_i_sexe': 45540766.49579239,
                         'cov_i_statut_matrimonial': 48093044.889045715,
                         'cov_i_type_ecole': 5471358.023269653,
                         'cov_m_conso': 89636869328459.52,
                         'cov_m_conso_incl_equipement': 89636869328459.52,
                         'cov_m_proprietaire': 16115564.783164978,
                         'cov_m_region': 369620090.66435623,
                         'cov_m_taille': 185888166.2593422,
                         'cov_m_urbain_rural': 44322470.11405182,
                         'pond_i': 30747351649.872772,
                         'rev_i_agricoles': 1352636962340.1238,
                         'rev_i_autoconsommation': 912029677553.6849,
                         'rev_i_autres': 48105175411.65161,
                         'rev_i_autres_revenus_capital': 55444388384.87244,
                         'rev_i_autres_transferts': 484049430635.9612,
                         'rev_i_independants_Ntaxe': 1828837394575.251,
                         'rev_i_independants_taxe': 455513073905.44794,
                         'rev_i_locatifs': 156174791082.56683,
                         'rev_i_loyers_imputes': 1004054086954.4541,
                         'rev_i_pensions': 253225201523.6406,
                         'rev_i_salaires_formels': 2351685471555.2188,
                         'rev_i_salaires_informels': 1731034906072.854,
                         'rev_i_transferts_publics': 7674967566.642761},
          'prdt_colonnes': ['hh_id', 'prod_id', 'depense', 'bien_durable'],
          'prdt_hash': 434583759454299613,
          'prdt_lignes': 541993,
          'prdt_totaux': {'bien_durable': 4723.0, 'depense': 29226515018.940475, 'prod_id': 79154196.0}}}

MODULES = {"2021": ehcvm_2021, "2018": ehcvm_2018}


def _empreinte(frame):
    return int(pd.util.hash_pandas_object(frame, index=False).sum() % (2**63))


@pytest.mark.parametrize("millesime", ["2021", "2018"])
def test_garde_inc(millesime):
    module = MODULES[millesime]
    if module.repertoire_collection() is None:
        pytest.skip(f"collection EHCVM Côte d'Ivoire {millesime} introuvable")
    ref = REFERENCE[millesime]
    inc = module.construire()
    assert len(inc) == ref["inc_lignes"]
    poids = inc["pond_i"].astype("float64")
    for colonne, total in ref["inc_totaux"].items():
        obtenu = float((inc[colonne].astype("float64") * poids).sum())
        assert math.isclose(obtenu, total, rel_tol=1e-12, abs_tol=1e-6), (colonne, obtenu, total)
    assert {c: int(n) for c, n in inc.isna().sum().items() if n} == ref["inc_nan"]
    assert _empreinte(inc) == ref["inc_hash"]


@pytest.mark.parametrize("millesime", ["2021", "2018"])
def test_garde_produits(millesime):
    module = MODULES[millesime]
    if module.repertoire_collection() is None:
        pytest.skip(f"collection EHCVM Côte d'Ivoire {millesime} introuvable")
    ref = REFERENCE[millesime]
    prd = module.construire_produits()
    assert len(prd) == ref["prdt_lignes"]
    assert list(prd.columns) == ref["prdt_colonnes"]
    for colonne, total in ref["prdt_totaux"].items():
        assert math.isclose(float(prd[colonne].astype("float64").sum()), total, rel_tol=1e-12), colonne
    assert _empreinte(prd) == ref["prdt_hash"]
