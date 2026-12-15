"""Revenus individuels : réplique de ``1b-gen-inc-data.do`` (TaxIneq, 01-prepare-data-civ).

Chaque variable, intermédiaire ou produite, est une fonction marquée ``@variable`` dont les paramètres nomment les
variables qu'elle lit ; le graphe (``GRAPHE``) en est dérivé. Entrées : les colonnes de ``baseindividu.vf.dta`` (AFD)
par leur nom (``hh1``, ``a0``, ``i4a``…), la table des ménages (``menages``, étape 1a) et les tables des activités du
ménage (``table_elevage``, ``table_elevages_suite``, ``table_culture_suite``, ``table_aliment``).

Construction, dans l'ordre du do-file :

1. Revenus d'activité du ménage (élevage, miel et autres produits, marge agricole), sommés par ménage, portés sur
   chaque individu puis corrigés des valeurs aberrantes SUR LES LIGNES INDIVIDUELLES (non pondéré) : au-delà de
   3 écarts-types du logarithme et d'1 000 000 FCFA, la valeur prend la médiane… du logarithme (sic).
2. Individus retenus (:func:`retenu`) : ceux dont aucun montant déclaré (i1a à i12a) ne porte un code de valeur
   manquante (999 999, 99 999 999, 999 999 999). Les étapes suivantes ne portent que sur eux.
3. Douze postes de revenus individuels (montant ``i<k>a`` × fréquence ``i<k>b``, :func:`revenu_annuel`), puis
   correction des aberrants (:func:`corriger_revenu`, pondérée) sauf pour les intérêts.
4. Totaux par ménage (``rev_*_hh``), covariables, parts individuelles des revenus du ménage (/ ``hhsize``).

Code du do-file sans effet sur les sorties, non porté : les niveaux d'écart-type d'``inc_act1`` (avant correction)
et d'``inc_interest`` (calculés, jamais lus) ; la correction des dons alimentaires reçus (``inc_cons_otherFood``,
corrigés mais non retenus) ; le bloc REV ASSURANCE MALADIE (non gardé par le ``keep`` final).

L'autoconsommation (:func:`autoconsommation_menage`, fichier ``aliment_apureT.dta``) est portée du do-file sans avoir
pu être comparée au fichier livré (fichier absent lors du portage).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from openfisca_cote_d_ivoire.data._lignage import Graphe, variable
from openfisca_cote_d_ivoire.data._stata import (
    f32,
    lire,
    log_positif,
    mediane_aw,
    moyenne_ecart_type_aw,
    niveaux,
    recode,
    rowtotal,
    total_par,
)
from openfisca_cote_d_ivoire.data.env_2015 import ALIMENTATION_AFD, CORRECT_NBRDAY
from openfisca_cote_d_ivoire.data.env_2015 import hhid as identifiant_menage

FICHIER_INDIVIDUS = "baseindividu.vf.dta"
COLONNES_INDIVIDUS = ["hh1", "hh2", "a0", "pond", "hhsize", "a1", "a2", "a4aimput", "a5", "ed1a"] + [
    f"i{k}{s}" for k in range(1, 13) for s in "ab"
]
CODES_MANQUANTS = [99999999, 999999999, 999999]  # montants i<k>a
FACTEURS_ANNUELS = {1: 253, 2: 52.28, 3: 12, 4: 3, 5: 2, 6: 1}  # unité i<k>b : jour, semaine, mois, trimestre, semestre, an
SEUIL_ABERRANT = 2_000_000  # revenus individuels
SEUIL_ABERRANT_MENAGE = 1_000_000  # revenus d'activité du ménage
SEUIL_AUTOCONSOMMATION = 100_000

COLONNES = [
    "hhid", "pid", "cov_i_sexe", "cov_i_age", "cov_i_lien_cm",
    "rev_i_act1", "rev_act1_hh", "rev_i_interest", "rev_interest_hh", "rev_i_act2", "rev_act2_hh",
    "rev_i_pension", "rev_pension_hh", "rev_i_rent", "rev_rent_hh", "rev_i_grant", "rev_grant_hh",
    "rev_i_help_monney", "rev_help_monney_hh", "rev_i_food_help_nature", "rev_food_help_nature_hh",
    "rev_i_Nfood_help_nature", "rev_Nfood_help_nature_hh", "rev_i_other", "rev_other_hh",
    "rev_i_savings", "rev_savings_hh",
    "cov_i_statut_matrimonial", "cov_i_chomage", "cov_i_inactif",
    "rev_vente_miel_etc_hh", "rev_i_vente_miel_etc", "rev_vente_elevage_hh", "rev_i_vente_elevage",
    "rev_marge_agri_hh", "rev_i_marge_agri",
]  # fmt: skip
"""Colonnes de ``indinc2015`` (sans alimentation), dans l'ordre du fichier du run."""
COLONNES_ALIMENTATION = ["rev_autocons_hh", "rev_i_autocons"]


# --- outils ---


def vers_individus(hhid, table, colonne):
    """Valeur du ménage portée sur chaque individu (``merge m:1 hhid``, manquante si le ménage est absent)."""
    return pd.DataFrame({"hhid": hhid}).merge(table, on="hhid", how="left", validate="m:1")[colonne].set_axis(hhid.index)


def total_menage(x, hhid):
    """``bysort hhid: egen total(x)`` sur les individus de ``x``."""
    return total_par(pd.DataFrame({"hhid": hhid.loc[x.index], "x": x}), "hhid", "x")


def somme_par_menage(table, colonnes, nettoyer=None):
    """Table d'un fichier de l'AFD avec ``hhid`` et les ``egen sum`` par ménage de ``colonnes``."""
    t = table.astype("float64")
    t["hhid"] = identifiant_menage(t)
    if nettoyer:
        nettoyer(t)
    return t, {c: total_par(t, "hhid", c) for c in colonnes}


def une_ligne_par_menage(t, colonne):
    """``keep hhid colonne ; duplicates drop ; drop if colonne == 0``."""
    r = t[["hhid", colonne]].drop_duplicates()
    return r[r[colonne] != 0]


def corriger_activite_menage(x):
    """Aberrants d'un revenu d'activité du ménage, sur les lignes individuelles et sans pondération : au-delà de
    3 écarts-types du logarithme ET de 1 000 000 FCFA, la valeur prend la médiane du LOGARITHME (sic). Le test
    ``sd_ln >= 3`` de Stata est vrai aussi quand le niveau manque (valeur à moins d'un écart-type, ou nulle)."""
    ln = log_positif(x)
    niv = niveaux(ln, ln.mean(), ln.std(ddof=1))
    x = x.copy()
    x[(niv.isna() | (niv >= 3)) & (x > SEUIL_ABERRANT_MENAGE) & x.notna()] = f32(ln.median())
    return x


def revenu_annuel(montant, unite, retenu):
    """Montant déclaré × nombre de périodes dans l'année selon l'unité ; manquant si l'unité est hors 1 à 6."""
    montant, unite = montant[retenu], unite[retenu]
    v = pd.Series(np.nan, index=montant.index)
    for code, facteur in FACTEURS_ANNUELS.items():
        m = unite == code
        v[m] = f32(montant[m] * facteur)
    return v


def corriger_revenu(montant, unite, retenu, weight, pond, journalier=True):
    """Revenu annuel corrigé des aberrants : au-delà de 3 écarts-types (pondérés par ``weight``) du logarithme et de
    2 000 000 FCFA, médiane pondérée (par ``pond``) ; puis, si ``journalier``, les revenus déclarés par jour à 2 ou
    3 écarts-types et au-delà de 2 000 000 FCFA sont recalculés sur ``CORRECT_NBRDAY`` jours au lieu de 253."""
    v = revenu_annuel(montant, unite, retenu)
    ln = log_positif(v)
    niv = niveaux(ln, *moyenne_ecart_type_aw(ln, weight[retenu]))
    p50 = mediane_aw(v, pond[retenu])
    v = v.copy()
    v[(niv > 3) & niv.notna() & (v > SEUIL_ABERRANT) & v.notna() & (v != 0)] = f32(p50)
    if journalier:
        jour = (unite[retenu] == 1) & niv.isin([2, 3]) & (v > SEUIL_ABERRANT)
        v[jour] = f32(montant[retenu][jour] * CORRECT_NBRDAY)
    return v


# --- identifiants et covariables de base (tous les individus de baseindividu) ---


@variable
def hhid(hh1, hh2):
    return identifiant_menage(pd.DataFrame({"hh1": hh1, "hh2": hh2}))


@variable
def pid(a0):
    return a0


@variable
def weight(hhid, menages):
    """Poids du ménage (étape 1a)."""
    return vers_individus(hhid, menages[["hhid", "weight"]], "weight")


@variable
def cov_i_sexe(a1):
    return recode(a1, [([1], 1), ([2], 2)])


@variable
def cov_i_age(a4aimput):
    return a4aimput.astype("float64")


@variable
def cov_i_lien_cm(a2):
    return recode(a2, [([1], 1), ([2], 2), ([3], 3), ([4], 4), ((5, 11), 5), ([12], 6), ((14, 17), 6), ([13], 7)])


@variable
def cov_i_statut_matrimonial(a5):
    return recode(a5, [((1, 5), 1), ([6, 10], 2), ([7, 8, 9], 3)])


# --- 1. revenus d'activité du ménage ---


@variable
def autoconsommation_menage(table_aliment, menages):
    """Autoconsommation alimentaire du ménage (``inc_autocons_hh``), NON VÉRIFIÉE (voir l'en-tête du module).

    Valeur de la production propre consommée (m10 jours par mois × m11 mois × m13 valeur par jour) ; les ménages
    dont la valeur par tête est à 2 écarts-types ou plus (logarithme, non pondéré) et dépasse 100 000 FCFA prennent
    la médiane non pondérée des ménages (zéros compris)."""
    t = table_aliment.astype("float64")
    t["hhid"] = identifiant_menage(t)
    t["inc_cons_ownFood"] = f32(t["m10"] * t["m11"] * t["m13"])
    t["total"] = total_par(t, "hhid", "inc_cons_ownFood")
    m = t[["hhid", "total"]].drop_duplicates()
    m = m.merge(menages[["hhid", "hhsize"]], on="hhid", how="left", validate="m:1")
    par_tete = f32(m["total"] / m["hhsize"])
    ln = log_positif(par_tete)
    base = ln[par_tete != 0]
    niveau = niveaux(ln, base.mean(), base.std(ddof=1), defaut=0)
    x = m["total"]
    m.loc[(niveau >= 2) & x.notna() & (x > SEUIL_AUTOCONSOMMATION), "total"] = f32(x.median())
    m["inc_autocons_hh"] = rowtotal(m["total"])
    m = m[m["inc_autocons_hh"].notna() & (m["inc_autocons_hh"] != 0)]
    return m[["hhid", "inc_autocons_hh"]]


@variable
def vente_elevage_menage(table_elevage):
    """Ventes d'animaux (g12) et d'animaux abattus (g10, code 96 000 000 manquant) du ménage."""

    def nettoyer(t):
        t.loc[t["g10"] == 96000000, "g10"] = np.nan

    t, s = somme_par_menage(table_elevage, ["g10", "g12"], nettoyer)
    t["inc_vente_elevage_hh"] = rowtotal(s["g12"], s["g10"])
    return une_ligne_par_menage(t, "inc_vente_elevage_hh")


@variable
def vente_miel_etc_menage(table_elevages_suite):
    """Ventes mensuelles de produits de l'élevage (g15, g18, g21, g24) × 12."""
    t, s = somme_par_menage(table_elevages_suite, ["g15", "g18", "g21", "g24"])
    t["inc_vente_miel_etc_hh"] = f32(rowtotal(s["g15"], s["g18"], s["g21"], s["g24"]) * 12)
    return une_ligne_par_menage(t, "inc_vente_miel_etc_hh")


@variable
def marge_agri_menage(table_culture_suite):
    """Ventes de récoltes (h26) moins coûts (h20a + h20b + h20b : h20b compté deux fois et h20c ignoré, sic) ;
    marges négatives écartées."""

    def nettoyer(t):
        t.loc[t["h20a"] == 999999, "h20a"] = np.nan
        t.loc[t["h20b"] == 999999, "h20b"] = np.nan
        t.loc[t["h20c"] == 9999999, "h20c"] = np.nan
        t.loc[t["h26"].notna() & (t["h26"] >= 85000000), "h26"] = np.nan

    t, s = somme_par_menage(table_culture_suite, ["h20a", "h20b", "h20c", "h26"], nettoyer)
    t["inc_marge_agri_hh"] = f32(s["h26"] - rowtotal(s["h20a"], s["h20b"], s["h20b"]))
    r = une_ligne_par_menage(t, "inc_marge_agri_hh")
    v = r["inc_marge_agri_hh"]
    return r[v.notna() & (v >= 0)]


@variable
def inc_autocons_hh(hhid, autoconsommation_menage):
    return vers_individus(hhid, autoconsommation_menage, "inc_autocons_hh")


@variable
def inc_vente_elevage_hh(hhid, vente_elevage_menage):
    return corriger_activite_menage(vers_individus(hhid, vente_elevage_menage, "inc_vente_elevage_hh").fillna(0))


@variable
def inc_vente_miel_etc_hh(hhid, vente_miel_etc_menage):
    return corriger_activite_menage(vers_individus(hhid, vente_miel_etc_menage, "inc_vente_miel_etc_hh").fillna(0))


@variable
def inc_marge_agri_hh(hhid, marge_agri_menage):
    return corriger_activite_menage(vers_individus(hhid, marge_agri_menage, "inc_marge_agri_hh").fillna(0))


# --- 2. individus retenus ---


@variable
def retenu(i1a, i2a, i3a, i4a, i5a, i6a, i7a, i8a, i9a, i10a, i11a, i12a):
    """Individus sans code de valeur manquante dans les montants déclarés (``drop if inlist(...)``)."""
    garde = pd.Series(True, index=i1a.index)
    for montant in (i1a, i2a, i3a, i4a, i5a, i6a, i7a, i8a, i9a, i10a, i11a, i12a):
        garde &= ~montant.isin(CODES_MANQUANTS)
    return garde


# --- 3. revenus individuels annuels, corrigés ---


@variable
def inc_act1_salary(i1a, i1b, retenu, weight, pond):
    """Salaire de l'activité principale."""
    return corriger_revenu(i1a, i1b, retenu, weight, pond)


@variable
def inc_act1_other(i2a, i2b, retenu, weight, pond):
    """Autres revenus de l'activité principale."""
    return corriger_revenu(i2a, i2b, retenu, weight, pond)


@variable
def rev_i_act1(inc_act1_salary, inc_act1_other):
    """Activité principale (manquant si ses deux composantes manquent)."""
    return rowtotal(inc_act1_salary, inc_act1_other, missing=True)


@variable
def rev_i_act2(i3a, i3b, retenu, weight, pond):
    """Activité secondaire (``inc_act2``)."""
    return corriger_revenu(i3a, i3b, retenu, weight, pond)


@variable
def rev_i_pension(i4a, i4b, retenu, weight, pond):
    return corriger_revenu(i4a, i4b, retenu, weight, pond)


@variable
def rev_i_rent(i5a, i5b, retenu, weight, pond):
    return corriger_revenu(i5a, i5b, retenu, weight, pond)


@variable
def rev_i_interest(i6a, i6b, retenu):
    """Intérêts : annualisés, NON corrigés (absents de la liste de correction du do-file)."""
    return revenu_annuel(i6a, i6b, retenu)


@variable
def rev_i_grant(i7a, i7b, retenu, weight, pond):
    return corriger_revenu(i7a, i7b, retenu, weight, pond)


@variable
def rev_i_help_monney(i8a, i8b, retenu, weight, pond):
    return corriger_revenu(i8a, i8b, retenu, weight, pond)


@variable
def rev_i_food_help_nature(i9a, i9b, retenu, weight, pond):
    return corriger_revenu(i9a, i9b, retenu, weight, pond)


@variable
def rev_i_Nfood_help_nature(i10a, i10b, retenu, weight, pond):
    return corriger_revenu(i10a, i10b, retenu, weight, pond)


@variable
def rev_i_other(i11a, i11b, retenu, weight, pond):
    return corriger_revenu(i11a, i11b, retenu, weight, pond)


@variable
def rev_i_savings(i12a, i12b, retenu, weight, pond):
    """Épargne (``savings`` renommé ``inc_savings``) : sans la correction des revenus journaliers."""
    return corriger_revenu(i12a, i12b, retenu, weight, pond, journalier=False)


# --- 4. totaux par ménage, covariables, parts individuelles ---


@variable
def rev_act1_hh(rev_i_act1, hhid):
    return total_menage(rev_i_act1, hhid)


@variable
def rev_interest_hh(rev_i_interest, hhid):
    return total_menage(rev_i_interest, hhid)


@variable
def rev_act2_hh(rev_i_act2, hhid):
    return total_menage(rev_i_act2, hhid)


@variable
def rev_pension_hh(rev_i_pension, hhid):
    return total_menage(rev_i_pension, hhid)


@variable
def rev_rent_hh(rev_i_rent, hhid):
    return total_menage(rev_i_rent, hhid)


@variable
def rev_grant_hh(rev_i_grant, hhid):
    return total_menage(rev_i_grant, hhid)


@variable
def rev_help_monney_hh(rev_i_help_monney, hhid):
    return total_menage(rev_i_help_monney, hhid)


@variable
def rev_food_help_nature_hh(rev_i_food_help_nature, hhid):
    return total_menage(rev_i_food_help_nature, hhid)


@variable
def rev_Nfood_help_nature_hh(rev_i_Nfood_help_nature, hhid):
    return total_menage(rev_i_Nfood_help_nature, hhid)


@variable
def rev_other_hh(rev_i_other, hhid):
    return total_menage(rev_i_other, hhid)


@variable
def rev_savings_hh(rev_i_savings, hhid):
    return total_menage(rev_i_savings, hhid)


@variable
def cov_i_chomage(ed1a, rev_i_act1):
    """1 si l'individu a cherché un emploi (ed1a renseigné), 0 s'il a un revenu d'activité principale."""
    ed1a = ed1a.loc[rev_i_act1.index]
    chom = pd.Series(np.where(ed1a.notna(), 1.0, np.nan), index=ed1a.index)
    chom[rev_i_act1.notna()] = 0
    return chom


@variable
def cov_i_inactif(cov_i_chomage, cov_i_age):
    """1 pour les 15 ans ou plus (âge manquant compris) ni chômeurs ni actifs, 0 pour les chômeurs et actifs."""
    age = cov_i_age.loc[cov_i_chomage.index]
    inact = pd.Series(np.where(cov_i_chomage.isna() & (age.isna() | (age >= 15)), 1.0, np.nan), index=age.index)
    inact[cov_i_chomage.notna()] = 0
    return inact


@variable
def rev_vente_miel_etc_hh(inc_vente_miel_etc_hh, retenu):
    return inc_vente_miel_etc_hh[retenu]


@variable
def rev_i_vente_miel_etc(inc_vente_miel_etc_hh, hhsize, retenu):
    return f32(inc_vente_miel_etc_hh[retenu] / hhsize[retenu])


@variable
def rev_vente_elevage_hh(inc_vente_elevage_hh, retenu):
    return inc_vente_elevage_hh[retenu]


@variable
def rev_i_vente_elevage(inc_vente_elevage_hh, hhsize, retenu):
    return f32(inc_vente_elevage_hh[retenu] / hhsize[retenu])


@variable
def rev_marge_agri_hh(inc_marge_agri_hh, retenu):
    return inc_marge_agri_hh[retenu]


@variable
def rev_i_marge_agri(inc_marge_agri_hh, hhsize, retenu):
    return f32(inc_marge_agri_hh[retenu] / hhsize[retenu])


@variable
def rev_autocons_hh(inc_autocons_hh, retenu):
    return inc_autocons_hh[retenu]


@variable
def rev_i_autocons(inc_autocons_hh, hhsize, retenu):
    return f32(inc_autocons_hh[retenu] / hhsize[retenu])


GRAPHE = Graphe(sys.modules[__name__])


def entrees(afd, menages, alimentation=True):
    """Entrées du graphe : colonnes de ``baseindividu.vf.dta`` (en double, sauf l'âge), table ``menages`` (étape
    1a), tables des activités du ménage (AFD) ; ``table_aliment`` seulement avec ``alimentation``."""
    afd = Path(afd)
    b = lire(afd / FICHIER_INDIVIDUS, COLONNES_INDIVIDUS)
    b = b.astype({c: "float64" for c in b.columns if c != "a4aimput"})
    donnees = dict(b.items())
    donnees["menages"] = menages
    donnees["table_elevage"] = lire(afd / "elevage.dta", ["hh1", "hh2", "g10", "g12"])
    donnees["table_elevages_suite"] = lire(afd / "elevages_suite.dta", ["hh1", "hh2", "g15", "g18", "g21", "g24"])
    donnees["table_culture_suite"] = lire(afd / "culture_suite.dta", ["hh1", "hh2", "h20a", "h20b", "h20c", "h26"])
    if alimentation:
        donnees["table_aliment"] = lire(afd / ALIMENTATION_AFD, ["hh1", "hh2", "m10", "m11", "m13"])
    return donnees


def cibles(alimentation=True):
    return COLONNES + (COLONNES_ALIMENTATION if alimentation else [])


def calculer(afd, menages, alimentation=True, cibles_=None, cache=None):
    """Toutes les variables nécessaires aux cibles (``{nom: valeur}``, intermédiaires comprises)."""
    return GRAPHE.calculer(cibles_ or cibles(alimentation), entrees(afd, menages, alimentation), cache)


def construire(afd, menages, alimentation=True):
    """``indinc2015`` du run : une ligne par individu retenu. Sans ``alimentation`` (réservé aux tests), sans
    l'autoconsommation."""
    v = calculer(afd, menages, alimentation)
    index = v["rev_i_act1"].index
    return pd.DataFrame({c: v[c].loc[index] for c in cibles(alimentation)})
