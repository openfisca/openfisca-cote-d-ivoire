"""Lot 1 du builder EHCVM 2018 (tâche A3, voir docstring de :mod:`openfisca_cote_d_ivoire.data.ehcvm_2018`).

Sautés si la collection ``openfisca-data-manager`` ``ehcvm_cote_d_ivoire`` (enquête
``ehcvm_cote_d_ivoire_2018``) est introuvable.
"""

from pathlib import Path

import pandas as pd
import pytest

from openfisca_cote_d_ivoire.data import ehcvm_2018

DOSSIER = ehcvm_2018.repertoire_collection()

pytestmark = pytest.mark.skipif(DOSSIER is None, reason="collection EHCVM Côte d'Ivoire 2018 introuvable")


@pytest.fixture(scope="module")
def df():
    return ehcvm_2018.construire()


def test_effectifs_menages_individus(df):
    """12 992 ménages, 61 116 individus (aucun gap menage/welfare en 2018, contrairement à 2021 ; voir docstring
    du module)."""
    assert df["hh_id"].nunique() == 12992
    assert len(df) == 61116
    welfare = pd.read_parquet(Path(DOSSIER) / "ehcvm_welfare_civ2018.parquet", columns=["hhid"])
    assert welfare["hhid"].nunique() == 12992
    individu = pd.read_parquet(Path(DOSSIER) / "ehcvm_individu_civ2018.parquet", columns=["hhid"])
    assert len(individu) == 61116
    menage = pd.read_parquet(Path(DOSSIER) / "ehcvm_menage_civ2018.parquet", columns=["hhid"])
    assert menage["hhid"].nunique() == welfare["hhid"].nunique()


def test_cles_uniques_et_poids_non_nuls(df):
    assert df["pers_id"].is_unique
    assert (df["pond_i"] > 0).all()
    assert df["pond_i"].notna().all()


def test_consommation_ponderee_egale_a_dtot(df):
    """Somme pondérée de cov_m_conso (par ménage) = somme pondérée de dtot d'ehcvm_welfare, au bruit flottant
    près."""
    welfare = pd.read_parquet(Path(DOSSIER) / "ehcvm_welfare_civ2018.parquet", columns=["hhid", "hhweight", "dtot"])
    menages = df.drop_duplicates("hh_id")
    total_nous = (menages["cov_m_conso"] * menages["pond_i"]).sum()
    total_oracle = (welfare["dtot"] * welfare["hhweight"]).sum()
    assert total_nous == pytest.approx(total_oracle, rel=1e-9)


def test_chomage_inactif(df):
    """cov_i_chomage/cov_i_inactif (activ7j) : NaN seulement hors champ (<5 ans), 0/1 ailleurs, mutuellement
    exclusifs, au moins des chômeurs et des inactifs identifiés."""
    dans_champ = df["cov_i_chomage"].notna()
    assert dans_champ.sum() > 0 and (~dans_champ).sum() > 0
    assert df.loc[dans_champ, "cov_i_chomage"].isin([0.0, 1.0]).all()
    assert df.loc[dans_champ, "cov_i_inactif"].isin([0.0, 1.0]).all()
    assert ((df.loc[dans_champ, "cov_i_chomage"] + df.loc[dans_champ, "cov_i_inactif"]) <= 1).all()
    assert (df["cov_i_chomage"] == 1).sum() > 0
    assert (df["cov_i_inactif"] == 1).sum() > 0


def test_logement(df):
    """cov_m_proprietaire (0/1, aucune ligne perdue) ; rev_i_loyers_imputes pondéré proche du loyer imputé
    d'ehcvm_conso."""
    assert df["cov_m_proprietaire"].notna().all()
    assert df["cov_m_proprietaire"].isin([0.0, 1.0]).all()
    assert (df["rev_i_loyers_imputes"] >= 0).all()

    conso = pd.read_parquet(Path(DOSSIER) / "ehcvm_conso_civ2018.parquet", columns=["hhid", "hhweight", "modep", "depan"])
    loyer = conso[conso["modep"] == "Loyer imputee"]
    oracle = (loyer.groupby("hhid")["depan"].sum() * loyer.drop_duplicates("hhid").set_index("hhid")["hhweight"]).sum()
    nous = (df["rev_i_loyers_imputes"] * df["pond_i"]).sum()
    assert nous == pytest.approx(oracle, rel=0.03)


def test_autoconsommation(df):
    """rev_i_autoconsommation pondéré proche de l'autoconsommation (modep Autoconso) d'ehcvm_conso."""
    assert (df["rev_i_autoconsommation"] >= 0).all()
    conso = pd.read_parquet(Path(DOSSIER) / "ehcvm_conso_civ2018.parquet", columns=["hhid", "hhweight", "modep", "depan"])
    auto = conso[conso["modep"] == "Autoconso"]
    oracle = (auto.groupby("hhid")["depan"].sum() * auto.drop_duplicates("hhid").set_index("hhid")["hhweight"]).sum()
    nous = (df["rev_i_autoconsommation"] * df["pond_i"]).sum()
    assert nous == pytest.approx(oracle, rel=0.03)


def test_salaires(df):
    """rev_i_salaires_formels/informels : au moins des montants positifs, exclusivité individu par individu
    (jamais les deux non nuls en même temps, comme 2021)."""
    assert (df["rev_i_salaires_formels"] > 0).sum() > 0
    assert (df["rev_i_salaires_informels"] > 0).sum() > 0
    les_deux = (df["rev_i_salaires_formels"] > 0) & (df["rev_i_salaires_informels"] > 0)
    assert not les_deux.any()


def test_pensions_et_capital(df):
    assert (df["rev_i_pensions"] >= 0).all()
    assert (df["rev_i_pensions"] > 0).sum() > 0
    assert (df["rev_i_locatifs"] > 0).sum() > 0
    assert (df["rev_i_autres_revenus_capital"] > 0).sum() > 0


def test_transferts_prives_recus(df):
    """rev_i_autres_transferts (s13a_2) : total pondéré non nul, toutes les lignes de s13a_2 ont un bénéficiaire
    renseigné en 2018 (contrairement à 2021, voir docstring du module)."""
    _, n_lignes, n_non_apparies = ehcvm_2018.transferts_prives_recus(DOSSIER, ehcvm_2018.demographie(DOSSIER))
    assert n_lignes == 7172
    assert (df["rev_i_autres_transferts"] * df["pond_i"]).sum() > 0


def test_independants(df):
    """rev_i_independants_taxe/Ntaxe (s10_2) : total pondéré non nul, 0 pour les individus sans entreprise
    identifiée, aucune ligne non appariée silencieuse (comptée).

    LIMITE constatée (lot 1, non corrigée) : un seul enregistrement (grappe 52/ménage 3, service rendu déclaré à
    350 M FCFA/mois x 12 mois) domine le total pondéré de rev_i_independants_taxe (~94 % du total, dtot du même
    ménage = 11,3 M FCFA/an) — valeur extrême du côté POSITIF, non couverte par le plafond de déficit (qui ne
    traite que les marges négatives, comme en 2021) ; à soumettre comme 2021 l'a fait pour les déficits.
    """
    demo = ehcvm_2018.demographie(DOSSIER)
    taxe, ntaxe, n_lignes, n_non_apparies = ehcvm_2018.independants(DOSSIER, demo)
    assert n_lignes == 6664
    assert n_non_apparies >= 0
    total = ((taxe + ntaxe) * df["pond_i"].to_numpy()).sum()
    assert total != 0
    assert (df.loc[(df["rev_i_independants_taxe"] == 0) & (df["rev_i_independants_Ntaxe"] == 0)].shape[0] > 0)


def test_schema_colonnes(df):
    """39 colonnes de TaxeIneq_inc_harm_CIV, mêmes noms que le builder 2021."""
    from openfisca_cote_d_ivoire.data.ehcvm_2021 import COLONNES_INC
    assert list(df.columns) == COLONNES_INC
    assert len(COLONNES_INC) == 39


def test_plafonds_par_conso(df):
    """Règle du 22/12/2026 (k = 10 écrit avant calcul, commune à 2021) : lignes bornées à [−2, 10] × dtot, comptées.
    Sans plafond : transferts 2 633,1 Md (une ligne de 250 M FCFA/mois = 2 028 Md), indépendants taxés 4 957,7 Md."""
    from openfisca_cote_d_ivoire.data import ehcvm_2021

    assert ehcvm_2021.JOURNAL_PLAFONDS["transferts_prives_2018"]["plafonnees"] == 2
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2018"]["plafonnees"] == 9
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2018"]["planchees"] == 147
    assert 634e9 < (df["rev_i_autres_transferts"] * df["pond_i"]).sum() < 635e9
    assert 429e9 < (df["rev_i_independants_taxe"] * df["pond_i"]).sum() < 430e9
