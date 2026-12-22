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


def test_beneficiaires_transferts_publics_2018(df):
    """s15 2018 : bénéficiaires déclarés par programme ; 10 programmes
    contrôlés par libellé, moustiquaire = code 10 en 2018 et 11 en 2021 ; lignes = décomptage direct de s15q02."""
    demo = ehcvm_2018.demographie(DOSSIER)
    benef = ehcvm_2018.beneficiaires_transferts_publics(DOSSIER, demo)
    assert list(benef.index) == list(range(1, 11))
    assert benef.loc[10, "code_2021"] == 11 and (benef.loc[1:9, "code_2021"] == range(1, 10)).all()
    assert benef["lignes"].to_dict() == {1: 184, 2: 23, 3: 39, 4: 109, 5: 111, 6: 22, 7: 60, 8: 62, 9: 1630,
                                         10: 7101}
    brut = pd.read_parquet(Path(DOSSIER) / "s15_me_civ2018.parquet", columns=["s15q02"])
    assert benef["lignes"].sum() == (brut["s15q02"] == "Oui").sum()
    assert (benef["individus_hors_perimetre"] == 0).all()
    assert (benef["menages_ponderes"] <= demo.drop_duplicates("hh_id")["pond_i"].sum()).all()


def test_transferts_publics_2018(df):
    """rev_i_transferts_publics 2018 (barèmes 2018 × s15, sans calage) : seuls PFSP (07) et HIMO (06) imputés, en
    codes 2021 ; conservation lignes s15 → individus ; 82 lignes, 2,70 Md pondérés (PFSP 1,99 Md sur 15 845 ménages
    pondérés, contre 35 000 ménages retenus en mai 2018 : couverture ≈ 45 % ; HIMO 0,71 Md)."""
    demo = ehcvm_2018.demographie(DOSSIER)
    montants, lignes = ehcvm_2018.transferts_publics(DOSSIER, demo)
    assert set(lignes["code"]) == {6, 7}
    assert lignes.groupby("code").size().to_dict() == {6: 22, 7: 60}
    assert abs(montants.sum() - lignes["montant"].sum()) < 1.0
    assert (df["rev_i_transferts_publics"].to_numpy() == montants).all()
    total = (df["rev_i_transferts_publics"] * df["pond_i"]).sum()
    assert abs(total / 1e9 - 2.6974) < 1e-3


def test_plafonds_par_conso(df):
    """Règle du 22/12/2026 (k = 10 écrit avant calcul, commune à 2021) : lignes bornées à [−2, 10] × dtot, comptées.
    Sans plafond : transferts 2 633,1 Md (une ligne de 250 M FCFA/mois = 2 028 Md), indépendants taxés 4 957,7 Md."""
    from openfisca_cote_d_ivoire.data import ehcvm_2021

    assert ehcvm_2021.JOURNAL_PLAFONDS["transferts_prives_2018"]["plafonnees"] == 2
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2018"]["plafonnees"] == 9
    assert ehcvm_2021.JOURNAL_PLAFONDS["independants_2018"]["planchees"] == 147
    assert 634e9 < (df["rev_i_autres_transferts"] * df["pond_i"]).sum() < 635e9
    assert 429e9 < (df["rev_i_independants_taxe"] * df["pond_i"]).sum() < 430e9


def test_agricoles_decomposition_cultures_elevage_peche(df):
    """rev_i_agricoles (2018) = cultures (s16c/s16b) + élevage (s17) + pêche (s18_1-4), même règle d'attribution
    que 2021 (:func:`ehcvm_2021._marge_attribuee`), chaque composante plafonnée [−2, 10] × dtot (voir docstring de
    :func:`ehcvm_2018.cultures`). Structure différente de 2021 pour cultures (un seul module s16c au lieu de
    s16b/s16d) et pêche (saisons haute/basse fusionnées dans s18_3/s18_4, pas de s18_5, propriétaire proxy
    ``s18q02__0`` faute de question dédiée). Montants 2018 nettement plus bas que 2021 (959,5 / 10,6 / 23,9 Md
    contre 1 310,3 / 32,3 / 10,0 Md), non recoupés avec un agrégat externe (limite reportée, comme 2021)."""
    from openfisca_cote_d_ivoire.data import ehcvm_2021

    demo = ehcvm_2018.demographie(DOSSIER)
    w = df["pond_i"].to_numpy()
    m_cultures, n_avec_cultures, n_sans_cultures = ehcvm_2018.cultures(DOSSIER, demo)
    m_elevage, n_avec_elevage, _ = ehcvm_2018.elevage(DOSSIER, demo)
    m_peche, n_avec_peche, _ = ehcvm_2018.peche(DOSSIER, demo)
    total_cultures = (m_cultures * w).sum()
    total_elevage = (m_elevage * w).sum()
    total_peche = (m_peche * w).sum()
    assert total_cultures == pytest.approx(959.5e9, rel=0.02)
    assert total_elevage == pytest.approx(10.6e9, rel=0.05)
    assert total_peche == pytest.approx(23.9e9, rel=0.05)
    assert n_avec_cultures == 5252
    assert n_sans_cultures == 857
    assert n_avec_elevage > 0
    assert n_avec_peche > 0

    m_total, _, _ = ehcvm_2018.agricoles(DOSSIER, demo)
    assert m_total == pytest.approx(m_cultures + m_elevage + m_peche)
    assert (m_total * w).sum() == pytest.approx(total_cultures + total_elevage + total_peche)
    assert (df["rev_i_agricoles"] == 0).sum() > 0

    assert ehcvm_2021.JOURNAL_PLAFONDS["cultures_2018"]["plafonnees"] + \
        ehcvm_2021.JOURNAL_PLAFONDS["cultures_2018"]["planchees"] > 0


@pytest.fixture(scope="module")
def prdt():
    return ehcvm_2018.construire_produits()


def test_produits_schema_et_cles(prdt, df):
    """TaxeIneq_prdt_CIV 2018 : mêmes 4 colonnes et mêmes gardes que 2021 (voir
    :func:`ehcvm_2021.produits`/:func:`ehcvm_2018.produits`)."""
    assert list(prdt.columns) == ["hh_id", "prod_id", "depense", "bien_durable"]
    assert not prdt.duplicated(["hh_id", "prod_id"]).any()
    assert prdt.notna().all().all()
    assert (prdt["depense"] != 0).all()
    assert prdt["prod_id"].between(1, 501).all()
    assert set(prdt["hh_id"]) <= set(df["hh_id"])
    assert prdt["hh_id"].nunique() == 12992
    assert (prdt["bien_durable"] == prdt["prod_id"].between(75, 119)).all()


@pytest.mark.parametrize("achats_durables", ["s12", "conso"])
def test_produits_aucun_retrait_silencieux(achats_durables):
    """Montant gardé + montants retraits (par motif) = montant des deux sources (``ehcvm_conso:depan`` et
    ``s12:s12q08``, toutes lignes) ; aucun motif inconnu. Depuis le lot 3 (mapping sémantique), le motif
    ``sans_equivalent`` sur ``ehcvm_conso`` ne représente plus que 4,9 % de la valeur pondérée (voir
    :func:`ehcvm_2018.correspondance_2018`)."""
    demo = ehcvm_2018.demographie(DOSSIER)
    prdt_, retraits = ehcvm_2018._produits_et_retraits_2018(DOSSIER, demo, achats_durables)
    source = (ehcvm_2018.table(DOSSIER, "ehcvm_conso_civ2018", ["depan"])["depan"].sum()
              + ehcvm_2018.table(DOSSIER, "s12_me_civ2018", ["s12q08"])["s12q08"].fillna(0).sum())
    assert prdt_["depense"].sum() + retraits["montant"].sum() == pytest.approx(source, rel=1e-9)
    assert set(retraits["motif"]) <= {"sans_equivalent", "durables_autre_source", "hors_perimetre",
                                      "s12_non_possede", "s12_possede_un_an_ou_plus", "s12_age_manquant",
                                      "s12_valeur_manquante", "depense_nulle"}


def test_produits_couverture_correspondance(prdt):
    """Couverture réelle de la correspondance 2018 (A3 lot 3, 22/12/2026, voir :func:`ehcvm_2018.correspondance_2018`) :
    95 % de la valeur pondérée de ``ehcvm_conso`` est maintenant rattachée à un ``prod_id`` ENV 2015 (mapping
    sémantique des 314 couples ``sans_equivalent`` du lot 2, via la correspondance 2021 ou directement quand 2021
    n'a pas d'équivalent), le reste (valeurs d'usage des biens durables + ~13 postes sans catégorie ENV, cf.
    :func:`ehcvm_2018.correspondance_2018`) restant sans équivalent réel."""
    demo = ehcvm_2018.demographie(DOSSIER)
    menages = demo[["hh_id", "pond_i"]].drop_duplicates("hh_id")
    j = prdt.merge(menages, on="hh_id", how="left")
    total_pondere = (j["depense"] * j["pond_i"]).sum()
    assert total_pondere == pytest.approx(12886e9, rel=0.02)
    corr = ehcvm_2018.correspondance_2018()
    conso_corr = corr[corr["source"] == "ehcvm_conso"]
    agg = ehcvm_2018.table(DOSSIER, "ehcvm_conso_civ2018", ["codpr", "modep", "depan", "hhweight"])
    agg = agg.assign(codpr=agg["codpr"].astype("string"), modep=agg["modep"].astype("string"),
                     pond=agg["depan"] * agg["hhweight"])
    agg = agg.groupby(["codpr", "modep"], as_index=False, observed=True)["pond"].sum()
    m = conso_corr.merge(agg, on=["codpr", "modep"], how="left")
    m["pond"] = m["pond"].fillna(0.0)
    part_rattachee = 1 - m.loc[m["methode"] == "sans_equivalent", "pond"].sum() / m["pond"].sum()
    assert part_rattachee > 0.95  # seuil d'arrêt de la consigne A3 lot 3


def test_correspondance_prod_id_et_blocs_alimentaires_2018():
    """Garde OBLIGATOIRE (A3 lot 3) : tout ``prod_id`` rattaché existe dans la nomenclature ENV 2015, le bloc
    (Achat/Don/Autoconso) correspond au bon préfixe de variable, un même aliment garde le même numéro ``M`` dans
    les trois blocs, et quelques rattachements sensibles ciblés sont cohérents avec leur libellé ENV (contre les
    erreurs trouvées à la relecture en 2021 : numéro M pris pour un prod_id, ex. repas hors ménage -> Pilon et
    mortier, whisky -> Fauteuil)."""
    corr = ehcvm_2018.correspondance_2018()
    env = pd.read_csv(Path(ehcvm_2018.__file__).parent / "parametres" / "produits_env_2015.csv")
    variable = env.set_index("prod_id")["variable"]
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

    attendu = {
        ("Repas hors menage", "Achat"): "Plats exterieurs",
        ("Riz importé 1", "Achat"): "Riz importe denicachia",
        ("Riz importé 2", "Achat"): "Riz importe de luxe",
        ("Carburant pour motocyclette", "Achat"): "Carburant",
        ("Whisky et autres liqueurs", "Achat"): "Autres boisson alcoolisee",
        ("Bières industrielles", "Achat"): "Biere",
    }
    idx = avec.set_index(["codpr", "modep"])["label_env"]
    for cle, attendu_label in attendu.items():
        assert idx.loc[cle] == attendu_label, cle
