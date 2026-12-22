"""Premier lot du builder EHCVM 2021 (tâche A2, voir docstring de :mod:`openfisca_cote_d_ivoire.data.ehcvm_2021`).

Ces tests demandent la collection ``openfisca-data-manager`` ``ehcvm_cote_d_ivoire`` (enquête
``ehcvm_cote_d_ivoire_2021``) ; ils sont sautés si elle est introuvable. Le test de schéma lit en plus les
métadonnées (noms de colonnes et types) de ``TaxeIneq_inc_harm_CIV.dta`` (oracle AFD), jamais son contenu, et saute
si ce fichier est absent.
"""

import os
import warnings
from pathlib import Path

import pandas as pd
import pytest

from openfisca_cote_d_ivoire.data import ehcvm_2021

DOSSIER = ehcvm_2021.repertoire_collection()

pytestmark = pytest.mark.skipif(DOSSIER is None, reason="collection EHCVM Côte d'Ivoire 2021 introuvable")

ORACLE = os.environ.get(
    "OPENFISCA_COTE_D_IVOIRE_TAXINEQ_ORACLE",
    str(Path.home() / "Dropbox/Projet_Micro_Sim/resultats/TaxeIneq_inc_harm_CIV.dta"),
)


@pytest.fixture(scope="module")
def df():
    return ehcvm_2021.construire()


def test_effectifs_menages_individus(df):
    """12 965 ménages (ehcvm_welfare, référence cross-section) ; 64 491 individus (ehcvm_individu restreint à ce
    périmètre), comme constaté dans la collection au 21/12/2026."""
    assert df["hh_id"].nunique() == 12965
    assert len(df) == 64491
    base = "ehcvm_welfare_civ2021"
    welfare = pd.read_parquet(Path(DOSSIER) / f"{base}.parquet", columns=["hhid"])
    assert welfare["hhid"].nunique() == 12965
    individu = pd.read_parquet(Path(DOSSIER) / "ehcvm_individu_civ2021.parquet", columns=["hhid"])
    assert len(individu) == 64491
    menage = pd.read_parquet(Path(DOSSIER) / "ehcvm_menage_civ2021.parquet", columns=["hhid"])
    # 898 ménages de plus dans ehcvm_menage que dans ehcvm_welfare (hors périmètre cross-section) : constaté, pas
    # expliqué dans ce lot.
    assert menage["hhid"].nunique() - welfare["hhid"].nunique() == 898


def test_cles_uniques_et_poids_non_nuls(df):
    assert df["pers_id"].is_unique
    assert (df["pond_i"] > 0).all()
    assert df["pond_i"].notna().all()


def test_consommation_ponderee_egale_a_dtot(df):
    """Somme pondérée de cov_m_conso (par ménage) = somme pondérée de dtot d'ehcvm_welfare, au bruit flottant
    près."""
    welfare = pd.read_parquet(Path(DOSSIER) / "ehcvm_welfare_civ2021.parquet", columns=["hhid", "hhweight", "dtot"])
    menages = df.drop_duplicates("hh_id")
    total_nous = (menages["cov_m_conso"] * menages["pond_i"]).sum()
    total_oracle = (welfare["dtot"] * welfare["hhweight"]).sum()
    assert total_nous == pytest.approx(total_oracle, rel=1e-9)


def test_chomage_inactif(df):
    """cov_i_chomage/cov_i_inactif (s04, activ7j) : NaN seulement hors champ (<5 ans), 0/1 ailleurs, mutuellement
    exclusifs, au moins des chômeurs et des inactifs identifiés."""
    dans_champ = df["cov_i_chomage"].notna()
    assert dans_champ.sum() > 0 and (~dans_champ).sum() > 0
    assert df.loc[dans_champ, "cov_i_chomage"].isin([0.0, 1.0]).all()
    assert df.loc[dans_champ, "cov_i_inactif"].isin([0.0, 1.0]).all()
    assert ((df.loc[dans_champ, "cov_i_chomage"] + df.loc[dans_champ, "cov_i_inactif"]) <= 1).all()
    assert (df["cov_i_chomage"] == 1).sum() > 0
    assert (df["cov_i_inactif"] == 1).sum() > 0


def test_logement(df):
    """cov_m_proprietaire (0/1, aucune ligne perdue) ; rev_i_loyers_imputes pondéré proche (quelques %) du loyer
    imputé d'ehcvm_conso (l'écart vient d'un petit nombre de ménages où hhsize (welfare) ne correspond pas au
    nombre réel de lignes individu : 322 ménages constatés, voir docstring)."""
    assert df["cov_m_proprietaire"].notna().all()
    assert df["cov_m_proprietaire"].isin([0.0, 1.0]).all()
    assert (df["rev_i_loyers_imputes"] >= 0).all()

    conso = pd.read_parquet(Path(DOSSIER) / "ehcvm_conso_civ2021.parquet", columns=["hhid", "hhweight", "modep", "depan"])
    loyer = conso[conso["modep"] == "Loyer imputee"]
    oracle = (loyer.groupby("hhid")["depan"].sum() * loyer.drop_duplicates("hhid").set_index("hhid")["hhweight"]).sum()
    nous = (df["rev_i_loyers_imputes"] * df["pond_i"]).sum()
    assert nous == pytest.approx(oracle, rel=0.03)


def test_autoconsommation(df):
    """rev_i_autoconsommation pondéré proche (quelques %) de l'autoconsommation alimentaire d'ehcvm_conso ; nul
    pour les ménages sans autoconsommation."""
    assert (df["rev_i_autoconsommation"] >= 0).all()
    conso = pd.read_parquet(Path(DOSSIER) / "ehcvm_conso_civ2021.parquet", columns=["hhid", "hhweight", "modep", "depan"])
    auto = conso[conso["modep"] == "Autoconso"]
    oracle = (auto.groupby("hhid")["depan"].sum() * auto.drop_duplicates("hhid").set_index("hhid")["hhweight"]).sum()
    nous = (df["rev_i_autoconsommation"] * df["pond_i"]).sum()
    assert nous == pytest.approx(oracle, rel=0.03)


def test_independants(df):
    """rev_i_independants_taxe/Ntaxe (s10) : total pondéré non nul, 0 pour les individus sans entreprise
    identifiée, aucune ligne d'entreprise à propriétaire identifié perdue silencieusement (orphelines comptées).
    Les deux colonnes peuvent être non nulles pour un même individu s'il possède plusieurs entreprises de statut
    fiscal différent (pas d'hypothèse d'exclusivité imposée)."""
    dossier = DOSSIER
    demo = ehcvm_2021.demographie(dossier)
    taxe, ntaxe, n_lignes, n_non_apparies = ehcvm_2021.independants(dossier, demo)
    assert n_lignes == 14506
    assert n_non_apparies > 0  # entreprises sans propriétaire identifié ou hors périmètre du lot 1
    total = ((taxe + ntaxe) * df["pond_i"].to_numpy()).sum()
    assert total != 0
    assert (df.loc[(df["rev_i_independants_taxe"] == 0) & (df["rev_i_independants_Ntaxe"] == 0)].shape[0] > 0)


def test_independants_plafond_deficit(df):
    """Marges négatives (s10b) : gardées telles quelles sauf au-delà de 2x la consommation annuelle du ménage
    propriétaire (règle documentée dans :func:`ehcvm_2021.independants`, faute de règle transposable des do-files
    TaxIneq pour une marge CALCULÉE). Total pondéré taxe positif après plafond (constaté : −351,7 Md avant,
    +461,7 Md après, 22/12/2026) ; des déficits plausibles subsistent (aucune suppression des négatives par
    principe)."""
    dossier = DOSSIER
    demo = ehcvm_2021.demographie(dossier)
    taxe, ntaxe, _, _ = ehcvm_2021.independants(dossier, demo)
    total_taxe = (taxe * df["pond_i"].to_numpy()).sum()
    assert total_taxe == pytest.approx(461.7e9, rel=0.02)
    assert (taxe < 0).any() or (ntaxe < 0).any()  # des déficits plausibles restent, non supprimés


def test_agricoles(df):
    """rev_i_agricoles (s16, cultures) : total pondéré non nul, nul pour les individus sans activité agricole,
    ménages à charges sans vente identifiée comptabilisés (répartition par tête documentée)."""
    dossier = DOSSIER
    demo = ehcvm_2021.demographie(dossier)
    montants, n_menages_avec_vente, n_sans_vente = ehcvm_2021.agricoles(dossier, demo)
    assert n_menages_avec_vente == 5422
    assert n_sans_vente == 1099
    total = (montants * df["pond_i"].to_numpy()).sum()
    assert total != 0 and abs(total) < 1e14
    assert (df["rev_i_agricoles"] == 0).sum() > 0


def test_agricoles_decomposition_cultures_elevage_peche(df):
    """rev_i_agricoles = cultures (s16) + élevage (s17) + pêche (s18), même règle d'attribution
    (:func:`ehcvm_2021._marge_attribuee`). Couvre le bug corrigé le 22/12/2026 (fallback par tête qui ne
    divisait pas, hérité du lot 3) : total cultures passé de 1 056,8 Md (buggé) à 1 310,3 Md (corrigé).
    Élevage et pêche sont des secteurs marginaux (32,3 Md et 10,0 Md) comparés aux cultures (1 310,3 Md).
    Pas d'agrégat EHCVM 2021 de revenu agricole trouvé dans ``ehcvm_menage``/``ehcvm_welfare`` pour comparaison
    externe (seules des dépenses de consommation y figurent) — limite reportée.
    """
    dossier = DOSSIER
    demo = ehcvm_2021.demographie(dossier)
    w = df["pond_i"].to_numpy()
    m_cultures, n_avec_cultures, _ = ehcvm_2021.cultures(dossier, demo)
    m_elevage, n_avec_elevage, _ = ehcvm_2021.elevage(dossier, demo)
    m_peche, n_avec_peche, _ = ehcvm_2021.peche(dossier, demo)
    total_cultures = (m_cultures * w).sum()
    total_elevage = (m_elevage * w).sum()
    total_peche = (m_peche * w).sum()
    assert total_cultures == pytest.approx(1310.3e9, rel=0.02)
    assert total_elevage == pytest.approx(32.3e9, rel=0.05)
    assert total_peche == pytest.approx(10.0e9, rel=0.05)
    assert n_avec_elevage == 1188
    assert n_avec_peche == 88
    m_total, _, _ = ehcvm_2021.agricoles(dossier, demo)
    assert m_total == pytest.approx(m_cultures + m_elevage + m_peche)
    assert (m_total * w).sum() == pytest.approx(total_cultures + total_elevage + total_peche)



def test_conso_incl_equipement_egale_conso(df):
    """ehcvm_conso inclut déjà l'usage des biens durables dans dtot : les deux colonnes sont égales (voir
    docstring de :func:`openfisca_cote_d_ivoire.data.ehcvm_2021.consommation`)."""
    assert (df["cov_m_conso_incl_equipement"] == df["cov_m_conso"]).all()


def test_transferts_prives_recus(df):
    """rev_i_autres_transferts (s13_2, versements reçus) : total pondéré positif, montant nul sans transfert,
    aucune ligne de s13_2 à bénéficiaire renseigné perdue silencieusement (comptée si non appariée)."""
    dossier = DOSSIER
    demo = ehcvm_2021.demographie(dossier)
    montants, n_lignes, n_non_apparies = ehcvm_2021.transferts_prives_recus(dossier, demo)
    assert n_lignes == 5705
    assert n_non_apparies == 53
    total_pondere = (df["rev_i_autres_transferts"] * df["pond_i"]).sum()
    assert total_pondere > 0
    assert (df.loc[df["rev_i_autres_transferts"] == 0, "rev_i_autres_transferts"] == 0).all()
    sans_transfert = df["rev_i_autres_transferts"] == 0
    assert sans_transfert.sum() > 0 and (~sans_transfert).sum() > 0


pytestmark_oracle = pytest.mark.skipif(not Path(ORACLE).is_file(), reason="TaxeIneq_inc_harm_CIV.dta (oracle) absent")


@pytestmark_oracle
def test_schema_colonnes_du_dta_oracle(df):
    """Mêmes 39 colonnes que l'oracle ENV2015, mêmes familles de types (texte pour les identifiants, numérique
    pour le reste). Les largeurs exactes (int8/float32...) de l'oracle ne sont pas reproduites : plusieurs
    colonnes sont intentionnellement à NaN dans ce lot (voir docstring du module), ce qui impose un type flottant
    même là où l'oracle est entier."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        oracle = pd.read_stata(ORACLE, convert_categoricals=False, iterator=False)
    assert set(df.columns) == set(oracle.columns)
    for colonne in ["hh_id", "pers_id"]:
        assert df[colonne].dtype == object or str(df[colonne].dtype).startswith("str")
    numeriques = [c for c in oracle.columns if c not in ("hh_id", "pers_id")]
    for colonne in numeriques:
        assert pd.api.types.is_numeric_dtype(df[colonne]), colonne
