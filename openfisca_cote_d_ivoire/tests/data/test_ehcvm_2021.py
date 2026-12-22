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


def test_plafonds_par_conso(df):
    """Règle du 22/12/2026 (k = 10 écrit avant calcul) : lignes bornées à [−2, 10] × dtot, toutes comptées."""
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2021"]["planchees"] == 122
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2021"]["plafonnees"] == 11
    assert ehcvm_2021.JOURNAL_PLAFONDS["transferts_prives_2021"] == {
        "plafonnees": 1, "planchees": 0, "retire": pytest.approx(25_489_835.0)}
    assert 455e9 < (df["rev_i_independants_taxe"] * df["pond_i"]).sum() < 456e9
    assert 483e9 < (df["rev_i_autres_transferts"] * df["pond_i"]).sum() < 485e9


def test_transferts_publics(df):
    """rev_i_transferts_publics (s15 × barèmes 2021) : seuls les programmes 06, 07, 10 imputés ; conservation
    lignes s15 → individus (au flottant près) ; couverture de l'enquête sous les effectifs administratifs."""
    demo = ehcvm_2021.demographie(DOSSIER)
    montants, lignes = ehcvm_2021.transferts_publics(DOSSIER, demo)
    assert lignes.groupby("code").size().to_dict() == {6: 2, 7: 62, 10: 160}
    assert (lignes["montant"] > 0).all() and (montants >= 0).all()
    assert abs(montants.sum() - lignes["montant"].sum()) < 1e-3
    assert (df["rev_i_transferts_publics"].to_numpy() == montants).all()
    couverture, total = ehcvm_2021.couverture_transferts_publics(DOSSIER, demo)
    assert abs(total - (df["rev_i_transferts_publics"] * df["pond_i"]).sum()) < 1.0
    assert abs(couverture["montant_impute_pondere"].sum() - total) < 1.0
    assert (couverture.loc[[6, 7, 10], "couverture_effectif"] < 1).all()
    assert 7.6e9 < total < 7.8e9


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


# --- Fichier produits (TaxeIneq_prdt_CIV) ------------------------------------------------------------------------

ORACLE_PRDT = os.environ.get(
    "OPENFISCA_COTE_D_IVOIRE_TAXINEQ_ORACLE_PRDT",
    str(Path.home() / "Dropbox/Projet_Micro_Sim/resultats/TaxeIneq_prdt_CIV.dta"),
)


@pytest.fixture(scope="module")
def demo_dossier():
    dossier = ehcvm_2021.verifier()
    return dossier, ehcvm_2021.demographie(dossier)


@pytest.fixture(scope="module")
def prdt(demo_dossier):
    dossier, demo = demo_dossier
    return ehcvm_2021.produits(dossier, demo)


def test_correspondance_couvre_ehcvm_conso_et_s12(demo_dossier):
    """Chaque couple (codpr, modep) de ehcvm_conso et chaque article de s12 a une ligne, une seule."""
    dossier, _ = demo_dossier
    corr = ehcvm_2021.correspondance()
    assert not corr.duplicated(["source", "codpr", "modep"]).any()
    conso = ehcvm_2021.table(dossier, "ehcvm_conso_civ2021", ["codpr", "modep"]).astype("string").drop_duplicates()
    cc = corr[corr["source"] == "ehcvm_conso"]
    m = conso.merge(cc, on=["codpr", "modep"], how="left", indicator=True)
    assert (m["_merge"] == "both").all(), m.loc[m["_merge"] != "both", ["codpr", "modep"]].head()
    s12 = ehcvm_2021.table(dossier, "s12_me_civ2021", ["s12q01"])["s12q01"].astype("string").dropna().unique()
    assert set(s12) <= set(corr.loc[corr["source"] == "s12", "codpr"])
    assert set(corr["methode"]) <= {"exact", "proche", "agrege", "coicop", "sans_equivalent"}
    assert (corr["prod_id"].isna() == (corr["methode"] == "sans_equivalent")).all()


def test_correspondance_prod_id_et_blocs_alimentaires():
    """prod_id existants ; un aliment garde le même numéro M dans les trois blocs (achat, don, autoconsommation) ;
    une justification qui cite « M<i> » pointe bien vers une variable en M<i> (garde contre la confusion entre
    numéro M et prod_id, trouvée à la relecture : repas hors ménage rattachés à 119 « Pilon et mortier »)."""
    corr = ehcvm_2021.correspondance()
    variable = PRODUITS_ENV.set_index("prod_id")["variable"]
    avec = corr.dropna(subset=["prod_id"])
    assert avec["prod_id"].isin(variable.index).all()
    var = avec["prod_id"].astype(int).map(variable)
    blocs = {"Achat": "exp_food_M", "Don": "exp_food_gift_M", "Autoconso": "exp_autoconso_M"}
    aliment = var.str.match(r"exp_(food|food_gift|autoconso)_M\d+$")
    for modep, prefixe in blocs.items():
        sel = aliment & (avec["modep"] == modep)
        assert var[sel].str.startswith(prefixe).all(), modep
    numero = var[aliment].str.extract(r"M(\d+)$")[0]
    par_codpr = numero.groupby(avec.loc[aliment, "codpr"]).nunique()
    assert (par_codpr == 1).all(), par_codpr[par_codpr > 1]
    cite = avec["justification"].str.extract(r"\bM(\d+)\b")[0]
    sel = cite.notna() & avec["source"].eq("ehcvm_conso")
    assert (var[sel].str.extract(r"M(\d+)$")[0] == cite[sel]).all()


PRODUITS_ENV = pd.read_csv(Path(ehcvm_2021.__file__).parent / "parametres" / "produits_env_2015.csv")


def test_produits_schema_et_cles(prdt, df):
    assert list(prdt.columns) == ["hh_id", "prod_id", "depense", "bien_durable"]
    assert not prdt.duplicated(["hh_id", "prod_id"]).any()
    assert prdt.notna().all().all()
    assert (prdt["depense"] != 0).all()
    assert prdt["prod_id"].between(1, 501).all()
    assert set(prdt["hh_id"]) <= set(df["hh_id"])
    assert prdt["hh_id"].nunique() == 12965
    assert (prdt["bien_durable"] == prdt["prod_id"].between(75, 119)).all()


def test_produits_conservation(prdt, demo_dossier):
    """Le total pondéré est celui des lignes rattachées de ehcvm_conso (hors achats de durables) plus les achats
    de moins d'un an de s12 : aucun montant perdu ni compté deux fois par la jointure."""
    dossier, demo = demo_dossier
    corr = ehcvm_2021.correspondance()
    cc = corr[(corr["source"] == "ehcvm_conso") & corr["prod_id"].notna() & ~corr["prod_id"].between(75, 119)]
    c = ehcvm_2021.table(dossier, "ehcvm_conso_civ2021", ["hhid", "codpr", "modep", "depan"])
    c = c.assign(codpr=c["codpr"].astype("string"), modep=c["modep"].astype("string"))
    attendu_conso = c.merge(cc[["codpr", "modep"]], on=["codpr", "modep"])["depan"].sum()
    s12 = ehcvm_2021.table(dossier, "s12_me_civ2021", ["grappe", "menage", "vague", "s12q01", "s12q02", "s12q07",
                                                        "s12q08"])
    wel = ehcvm_2021.table(dossier, "ehcvm_welfare_civ2021", ["grappe", "menage", "vague"])
    s12 = s12.merge(wel, on=["grappe", "menage", "vague"])
    s12 = s12[(s12["s12q02"].astype("string") == "oui") & (s12["s12q07"] == 0)]
    rattaches = set(corr.loc[(corr["source"] == "s12") & corr["prod_id"].notna(), "codpr"])
    attendu_s12 = s12.loc[s12["s12q01"].astype("string").isin(rattaches), "s12q08"].sum()
    assert prdt["depense"].sum() == pytest.approx(attendu_conso + attendu_s12, rel=1e-9)
    assert prdt.loc[prdt["bien_durable"] == 1, "depense"].sum() == pytest.approx(attendu_s12, rel=1e-9)


def test_produits_achats_durables_conso(demo_dossier, prdt):
    dossier, demo = demo_dossier
    autre = ehcvm_2021.produits(dossier, demo, achats_durables="conso")
    hors = ~autre["prod_id"].between(75, 119)
    assert autre.loc[hors, "depense"].sum() == pytest.approx(
        prdt.loc[prdt["bien_durable"] == 0, "depense"].sum(), rel=1e-9)
    with pytest.raises(ValueError):
        ehcvm_2021.produits(dossier, demo, achats_durables="les_deux")


@pytest.mark.skipif(not Path(ORACLE_PRDT).is_file(), reason="oracle TaxeIneq_prdt_CIV.dta absent")
def test_produits_schema_du_dta_oracle(prdt):
    """Mêmes 4 colonnes que l'oracle ENV 2015 (métadonnées seules)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lecteur = pd.read_stata(ORACLE_PRDT, iterator=True)
        colonnes = list(lecteur.variable_labels())
    assert set(prdt.columns) == set(colonnes)


@pytest.mark.parametrize("achats_durables", ["s12", "conso"])
def test_produits_aucun_retrait_silencieux(demo_dossier, achats_durables):
    """Montant gardé + montants retraits (par motif) = montant des deux sources (ehcvm_conso:depan et
    s12:s12q08, toutes lignes) ; chaque motif est connu."""
    dossier, demo = demo_dossier
    prdt, retraits = ehcvm_2021._produits_et_retraits(dossier, demo, achats_durables)
    source = (ehcvm_2021.table(dossier, "ehcvm_conso_civ2021", ["depan"])["depan"].sum()
              + ehcvm_2021.table(dossier, "s12_me_civ2021", ["s12q08"])["s12q08"].fillna(0).sum())
    assert prdt["depense"].sum() + retraits["montant"].sum() == pytest.approx(source, rel=1e-9)
    assert set(retraits["motif"]) <= {"sans_equivalent", "durables_autre_source", "hors_perimetre",
                                      "s12_non_possede", "s12_possede_un_an_ou_plus", "s12_age_manquant",
                                      "s12_valeur_manquante", "depense_nulle"}
    assert (retraits["lignes"] > 0).all()
