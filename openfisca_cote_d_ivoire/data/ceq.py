"""Fichiers CEQ : réplique de ``1d-gen-ceq-data.do`` (TaxIneq, 01-prepare-data-civ).

Revenus harmonisés par individu (``TaxeIneq_inc_harm_CIV``) et dépenses par ménage et produit (``TaxeIneq_prdt_CIV``,
correspondance des 501 produits dans ``parametres/produits_env_2015.csv``, relevée dans le do-file).
"""

from importlib.resources import files

import numpy as np
import pandas as pd

from openfisca_cote_d_ivoire.data._stata import f32, rowtotal

COLONNES_REVENUS = [
    "hh_id", "pers_id", "pond_i", "rev_i_pensions", "rev_i_locatifs", "rev_i_autres_revenus_capital",
    "rev_i_transferts_publics", "rev_i_autoconsommation", "rev_i_salaires_formels", "rev_i_independants_taxe",
    "rev_i_independants_Ntaxe", "rev_i_agricoles", "rev_i_salaires_informels", "rev_i_autres",
    "rev_i_autres_transferts", "rev_i_loyers_imputes", "cov_i_age", "cov_i_sexe", "cov_i_lien_cm",
    "cov_i_statut_matrimonial", "cov_i_chomage", "cov_i_inactif", "cov_i_secteur_formel_informel",
    "cov_i_secteur_publique_prive", "cov_i_secteur_calage", "cov_i_cadre", "cov_i_categorie_CGU", "cov_i_no_mere",
    "cov_i_no_pere", "cov_i_classe_frequente", "cov_i_type_ecole", "cov_i_secteur_activite", "cov_m_taille",
    "cov_m_region", "cov_m_urbain_rural", "cov_m_proprietaire", "cov_m_conso_incl_equipement", "cov_m_conso",
    "cov_i_conso",
]
"""Colonnes de ``TaxeIneq_inc_harm_CIV``, dans l'ordre du fichier livré."""

PRODUITS = pd.read_csv(files("openfisca_cote_d_ivoire.data.parametres") / "produits_env_2015.csv")


def construire(revenus, individus, consommation):
    """Rend ``(revenus harmonisés, consommation par produit)`` (``TaxeIneq_inc_harm_CIV``, ``TaxeIneq_prdt_CIV``).

    Sans l'alimentation (préparation partielle des tests), l'autoconsommation et les totaux de consommation sont
    manquants et les produits alimentaires absents.
    """
    inc, ind, conso = revenus.copy(), individus, consommation
    if "rev_i_autocons" not in inc.columns:
        inc["rev_i_autocons"] = np.nan
    garder_ind = [c for c in ind.columns if c not in inc.columns or c in ("hhid", "pid")]
    d = inc.merge(ind[garder_ind], on=["hhid", "pid"], how="inner", validate="1:1")

    act1 = d["rev_i_act1"]
    d.loc[act1.isna(), "cov_i_secteur_formel_informel"] = np.nan
    formel = d["cov_i_secteur_formel_informel"]
    it = d["independants_taxe"]
    occup = d["occup98"]
    d["rev_i_salaires_formels"] = act1.where(formel == 1)
    d["rev_i_independants_taxe"] = act1.where(it == 1)
    d["rev_i_independants_Ntaxe"] = act1.where(it == 0)
    d["rev_i_agricoles"] = rowtotal(act1.where(occup == 12), missing=True)
    d["rev_i_salaires_informels"] = act1.where((occup != 12) & it.isna() & (formel != 1))
    d["rev_i_autres"] = rowtotal(d["rev_i_other"], d["rev_i_act2"], d["rev_i_vente_miel_etc"],
                                 d["rev_i_vente_elevage"])
    d = d.rename(columns={"rev_i_pension": "rev_i_pensions", "rev_i_rent": "rev_i_loyers",
                          "rev_i_interest": "rev_i_autres_revenus_capital", "rev_i_grant": "rev_i_transferts_publics",
                          "rev_i_autocons": "rev_i_autoconsommation"})
    d["rev_i_autres_transferts"] = rowtotal(d["rev_i_food_help_nature"], d["rev_i_Nfood_help_nature"],
                                            d["rev_i_help_monney"])

    garder_c = [c for c in conso.columns if c not in d.columns or c == "hhid"]
    d = d.merge(conso[garder_c], on="hhid", how="inner", validate="m:1")
    if "cov_m_conso" not in d.columns:
        d["cov_m_conso"] = np.nan
        d["cov_m_conso_incl_equipement"] = np.nan
    chefs = d.groupby("hhid")["cov_i_lien_cm"].transform(lambda s: (s == 1).sum())
    d = d[chefs != 0].copy()
    d["rev_i_loyers_imputes"] = f32(d["exp_rent"] / d["hhsize"]).where(d["hosownship"] == 1)

    sa = pd.Series(np.nan, index=d.index)
    sa[d["occup98"] == 12] = 0
    sa[d["independants_taxe"].notna()] = 3
    sa[d["cov_i_secteur_formel_informel"] == 1] = 1
    sa[(d["occup98"] != 12) & d["independants_taxe"].isna() & (d["cov_i_secteur_formel_informel"] != 1)] = 2
    aucun = d[["rev_i_salaires_formels", "rev_i_independants_taxe", "rev_i_independants_Ntaxe", "rev_i_agricoles",
               "rev_i_salaires_informels"]].isna().all(axis=1)
    sa[aucun] = np.nan
    d["cov_i_secteur_activite"] = sa
    d.loc[d["rev_i_act1"].isna(), "cov_i_secteur_calage"] = np.nan

    d = d.rename(columns={"hhsize": "cov_m_taille", "district": "cov_m_region", "urban": "cov_m_urbain_rural",
                          "hosownship": "cov_m_proprietaire", "rev_i_loyers": "rev_i_locatifs", "age": "_age"})
    d.loc[d["cov_m_urbain_rural"] == 0, "cov_m_urbain_rural"] = 2
    for v in ["cov_i_secteur_formel_informel", "cov_i_secteur_publique_prive", "cov_i_type_ecole"]:
        d.loc[d[v] == 0, v] = 2
    d["cov_i_secteur_activite"] = d["cov_i_secteur_activite"] + 1
    d["cov_i_cadre"] = d["cov_i_cadre"] + 1

    d["hh_id"] = d["hhid"].astype("int64").astype(str)
    d["pers_id"] = d["hh_id"] + d["pid"].astype("int64").astype(str).str.zfill(2)
    d["pond_i"] = d["weight"]

    for v in ["rev_i_agricoles", "rev_i_autoconsommation", "rev_i_autres", "rev_i_autres_revenus_capital",
              "rev_i_autres_transferts", "rev_i_independants_Ntaxe", "rev_i_independants_taxe", "rev_i_locatifs",
              "rev_i_loyers_imputes", "rev_i_pensions", "rev_i_salaires_formels", "rev_i_salaires_informels",
              "rev_i_transferts_publics"]:
        d[v] = d[v].fillna(0)
    principaux = ["rev_i_salaires_formels", "rev_i_salaires_informels", "rev_i_independants_Ntaxe",
                  "rev_i_independants_taxe", "rev_i_agricoles"]
    complementaires = ["rev_i_autoconsommation", "rev_i_locatifs", "rev_i_autres_revenus_capital"]
    transferts = ["rev_i_pensions", "rev_i_autres_transferts", "rev_i_transferts_publics"]
    reste = ["rev_i_loyers_imputes", "rev_i_autres"]
    d["rev_i_tot"] = rowtotal(*[d[v] for v in principaux + complementaires + transferts + reste])
    d["rev_m_tot"] = f32(d.groupby("hhid")["rev_i_tot"].transform("sum"))
    agri2 = rowtotal(d["rev_i_agricoles"], d["rev_i_marge_agri"])
    zero = d["rev_m_tot"] == 0
    d.loc[zero, "rev_i_agricoles"] = agri2[zero]
    d["cov_i_conso"] = f32(d["cov_m_conso"] / d["cov_m_taille"])
    d.loc[zero, "rev_i_autres_transferts"] = d.loc[zero, "cov_i_conso"]

    d = d.sort_values(["hhid", "pid"])
    inc_harm = d[COLONNES_REVENUS].reset_index(drop=True)

    menages = d.drop_duplicates("hh_id")
    longs = []
    for p in PRODUITS.itertuples():
        if p.variable in menages.columns:
            longs.append(pd.DataFrame({"hh_id": menages["hh_id"].to_numpy(), "prod_id": p.prod_id,
                                       "depense": menages[p.variable].to_numpy()}))
    prdt = pd.concat(longs, ignore_index=True)
    prdt = prdt[prdt["depense"] != 0].copy()
    prdt["bien_durable"] = ((prdt["prod_id"] >= 75) & (prdt["prod_id"] <= 119)).astype(float)
    prdt = prdt.sort_values(["hh_id", "prod_id"]).reset_index(drop=True)
    return inc_harm, prdt

