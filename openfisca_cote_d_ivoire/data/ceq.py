"""Fichiers CEQ : réplique de ``1d-gen-ceq-data.do`` (TaxIneq, 01-prepare-data-civ).

Revenus harmonisés par individu (``TaxeIneq_inc_harm_CIV``) et dépenses par ménage et produit (``TaxeIneq_prdt_CIV``,
correspondance des 501 produits dans ``parametres/produits_env_2015.csv``, relevée dans le do-file).

Deux temps : :func:`base` fait les opérations sur les LIGNES (fusions ``inner`` des revenus 1b, des individus 1a et de
la consommation 1c ; suppression des ménages sans chef) ; puis chaque colonne produite est une fonction marquée
``@variable`` sur les colonnes de cette base (``GRAPHE``). Les colonnes de 1a que 1d réécrit entrent sous un nom
suffixé ``_1a`` (``secteur_formel_1a``…). Bizarreries du do-file (D-1 à D-10) : ``BIZARRERIES.md``.
"""

import sys
from importlib.resources import files

import numpy as np
import pandas as pd

from openfisca_cote_d_ivoire.data._lignage import Graphe, variable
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


RENOMMEES = {  # colonnes de la base réécrites par 1d : nom d'entrée du graphe
    "cov_i_secteur_formel_informel": "secteur_formel_1a",
    "cov_i_secteur_publique_prive": "secteur_public_1a",
    "cov_i_type_ecole": "type_ecole_1a",
    "cov_i_cadre": "cadre_1a",
    "cov_i_secteur_calage": "secteur_calage_1a",
}
PRINCIPAUX = ["rev_i_salaires_formels", "rev_i_salaires_informels", "rev_i_independants_Ntaxe",
              "rev_i_independants_taxe", "rev_i_agricoles"]


def base(revenus, individus, consommation):
    """Une ligne par individu présent en 1b ET en 1a, dont le ménage est en 1c et a un chef (D-1)."""
    inc = revenus.copy()
    if "rev_i_autocons" not in inc.columns:
        inc["rev_i_autocons"] = np.nan
    garder_ind = [c for c in individus.columns if c not in inc.columns or c in ("hhid", "pid")]
    d = inc.merge(individus[garder_ind], on=["hhid", "pid"], how="inner", validate="1:1")
    garder_c = [c for c in consommation.columns if c not in d.columns or c == "hhid"]
    d = d.merge(consommation[garder_c], on="hhid", how="inner", validate="m:1")
    if "cov_m_conso" not in d.columns:
        d["cov_m_conso"] = np.nan
        d["cov_m_conso_incl_equipement"] = np.nan
    chefs = d.groupby("hhid")["cov_i_lien_cm"].transform(lambda s: (s == 1).sum())
    return d[chefs != 0].copy()


# --- revenu de l'activité principale réparti en catégories (NON exclusives : D-2) ---


@variable
def secteur_formel(secteur_formel_1a, rev_i_act1):
    """Secteur formel (1a), manquant sans revenu d'activité principale."""
    return secteur_formel_1a.where(rev_i_act1.notna())


@variable
def act1_formel(rev_i_act1, secteur_formel):
    return rev_i_act1.where(secteur_formel == 1)


@variable
def act1_independant_taxe(rev_i_act1, independants_taxe):
    return rev_i_act1.where(independants_taxe == 1)


@variable
def act1_independant_Ntaxe(rev_i_act1, independants_taxe):
    return rev_i_act1.where(independants_taxe == 0)


@variable
def act1_agricole(rev_i_act1, occup98):
    return rowtotal(rev_i_act1.where(occup98 == 12), missing=True)


@variable
def act1_informel(rev_i_act1, occup98, independants_taxe, secteur_formel):
    """Ni agricole, ni indépendant (taxé ou non), ni formel ; les manquants passent les tests ``!=`` (D-3)."""
    return rev_i_act1.where((occup98 != 12) & independants_taxe.isna() & (secteur_formel != 1))


@variable
def rev_i_salaires_formels(act1_formel):
    return act1_formel.fillna(0)


@variable
def rev_i_independants_taxe(act1_independant_taxe):
    return act1_independant_taxe.fillna(0)


@variable
def rev_i_independants_Ntaxe(act1_independant_Ntaxe):
    return act1_independant_Ntaxe.fillna(0)


@variable
def rev_i_salaires_informels(act1_informel):
    return act1_informel.fillna(0)


@variable
def agricoles_avant(act1_agricole):
    """Revenu agricole avant le report de la marge agricole des ménages sans revenu."""
    return act1_agricole.fillna(0)


# --- autres revenus (1b) renommés ---


@variable
def rev_i_autres(rev_i_other, rev_i_act2, rev_i_vente_miel_etc, rev_i_vente_elevage):
    """Autres revenus, activité secondaire et ventes de l'élevage du ménage (par tête)."""
    return rowtotal(rev_i_other, rev_i_act2, rev_i_vente_miel_etc, rev_i_vente_elevage).fillna(0)


@variable
def autres_transferts_avant(rev_i_food_help_nature, rev_i_Nfood_help_nature, rev_i_help_monney):
    """Aides reçues (nature alimentaire et non alimentaire, argent), avant le report de la consommation."""
    return rowtotal(rev_i_food_help_nature, rev_i_Nfood_help_nature, rev_i_help_monney).fillna(0)


@variable
def rev_i_pensions(rev_i_pension):
    return rev_i_pension.fillna(0)


@variable
def rev_i_locatifs(rev_i_rent):
    return rev_i_rent.fillna(0)


@variable
def rev_i_autres_revenus_capital(rev_i_interest):
    return rev_i_interest.fillna(0)


@variable
def rev_i_transferts_publics(rev_i_grant):
    return rev_i_grant.fillna(0)


@variable
def rev_i_autoconsommation(rev_i_autocons):
    return rev_i_autocons.fillna(0)


@variable
def rev_i_loyers_imputes(exp_rent, hhsize, hosownship):
    """Loyer (imputé en 1c) par tête, pour les propriétaires ; ``hhsize`` de la Section A (D-5)."""
    return f32(exp_rent / hhsize).where(hosownship == 1).fillna(0)


# --- totaux et report pour les ménages sans revenu (D-4) ---


@variable
def rev_i_tot(rev_i_salaires_formels, rev_i_salaires_informels, rev_i_independants_Ntaxe, rev_i_independants_taxe,
              agricoles_avant, rev_i_autoconsommation, rev_i_locatifs, rev_i_autres_revenus_capital, rev_i_pensions,
              autres_transferts_avant, rev_i_transferts_publics, rev_i_loyers_imputes, rev_i_autres):
    """Somme dans l'ordre du do-file (l'arrondi en ``float`` à chaque pas en dépend)."""
    return rowtotal(rev_i_salaires_formels, rev_i_salaires_informels, rev_i_independants_Ntaxe,
                    rev_i_independants_taxe, agricoles_avant, rev_i_autoconsommation, rev_i_locatifs,
                    rev_i_autres_revenus_capital, rev_i_pensions, autres_transferts_avant, rev_i_transferts_publics,
                    rev_i_loyers_imputes, rev_i_autres)


@variable
def rev_m_tot(rev_i_tot, hhid):
    return f32(rev_i_tot.groupby(hhid).transform("sum"))


@variable
def cov_m_taille(hhsize):
    return hhsize


@variable
def cov_i_conso(cov_m_conso, cov_m_taille):
    return f32(cov_m_conso / cov_m_taille)


@variable
def rev_i_agricoles(agricoles_avant, rev_i_marge_agri, rev_m_tot):
    """Ménages sans aucun revenu : la marge agricole (par tête) s'ajoute au revenu agricole (D-4)."""
    v = agricoles_avant.copy()
    zero = rev_m_tot == 0
    v[zero] = rowtotal(agricoles_avant, rev_i_marge_agri)[zero]
    return v


@variable
def rev_i_autres_transferts(autres_transferts_avant, cov_i_conso, rev_m_tot):
    """Ménages sans aucun revenu (``rev_m_tot`` non recalculé après la marge agricole) : la consommation par tête."""
    v = autres_transferts_avant.copy()
    zero = rev_m_tot == 0
    v[zero] = cov_i_conso[zero]
    return v


# --- covariables recodées (0 -> 2, base 1) ---


@variable
def cov_i_secteur_formel_informel(secteur_formel):
    return secteur_formel.where(secteur_formel != 0, 2)


@variable
def cov_i_secteur_publique_prive(secteur_public_1a):
    return secteur_public_1a.where(secteur_public_1a != 0, 2)


@variable
def cov_i_type_ecole(type_ecole_1a):
    return type_ecole_1a.where(type_ecole_1a != 0, 2)


@variable
def cov_i_cadre(cadre_1a):
    return cadre_1a + 1


@variable
def cov_i_secteur_calage(secteur_calage_1a, rev_i_act1):
    return secteur_calage_1a.where(rev_i_act1.notna())


@variable
def cov_i_secteur_activite(occup98, independants_taxe, secteur_formel, act1_formel, act1_independant_taxe,
                           act1_independant_Ntaxe, act1_agricole, act1_informel):
    """1 agricole, 4 indépendant, 2 formel, 3 informel (dans cet ordre de priorité inverse), manquant sans revenu."""
    sa = pd.Series(np.nan, index=occup98.index)
    sa[occup98 == 12] = 0
    sa[independants_taxe.notna()] = 3
    sa[secteur_formel == 1] = 1
    sa[(occup98 != 12) & independants_taxe.isna() & (secteur_formel != 1)] = 2
    aucun = pd.concat([act1_formel, act1_independant_taxe, act1_independant_Ntaxe, act1_agricole, act1_informel],
                      axis=1).isna().all(axis=1)
    sa[aucun] = np.nan
    return sa + 1


@variable
def cov_m_region(district):
    return district


@variable
def cov_m_urbain_rural(urban):
    return urban.where(urban != 0, 2)


@variable
def cov_m_proprietaire(hosownship):
    return hosownship


@variable
def hh_id(hhid):
    return hhid.astype("int64").astype(str)


@variable
def pers_id(hh_id, pid):
    return hh_id + pid.astype("int64").astype(str).str.zfill(2)


@variable
def pond_i(weight):
    """Poids du ménage (D-6, A-8)."""
    return weight


GRAPHE = Graphe(sys.modules[__name__])


def construire(revenus, individus, consommation):
    """Rend ``(revenus harmonisés, consommation par produit)`` (``TaxeIneq_inc_harm_CIV``, ``TaxeIneq_prdt_CIV``).

    Sans l'alimentation (préparation partielle des tests), l'autoconsommation et les totaux de consommation sont
    manquants et les produits alimentaires absents.
    """
    d = base(revenus, individus, consommation)
    entrees = {RENOMMEES.get(c, c): d[c] for c in d.columns}
    v = GRAPHE.calculer([c for c in COLONNES_REVENUS if c in GRAPHE.noeuds], entrees)
    v.update({c: entrees[c] for c in COLONNES_REVENUS if c not in v})  # colonnes reprises telles quelles
    ordre = d.sort_values(["hhid", "pid"]).index
    inc_harm = pd.DataFrame({c: v[c].loc[ordre] for c in COLONNES_REVENUS}).reset_index(drop=True)

    menages = d.loc[ordre].assign(hh_id=v["hh_id"].loc[ordre]).drop_duplicates("hh_id")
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
