"""Revenus individuels : réplique de ``1b-gen-inc-data.do`` (TaxIneq, 01-prepare-data-civ).

Non porté : le bloc REV ASSURANCE MALADIE (variables créées mais non gardées par le ``keep`` final).
L'autoconsommation (:func:`autoconsommation`, fichier ``aliment_apureT.dta``) est portée du do-file sans avoir pu
être comparée au fichier livré (fichier absent lors du portage).
"""

from pathlib import Path

import numpy as np
import pandas as pd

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
from openfisca_cote_d_ivoire.data.env_2015 import ALIMENTATION_AFD, CORRECT_NBRDAY, hhid


def autoconsommation(afd, menages):
    """Autoconsommation alimentaire du ménage (``inc_autocons_hh``), NON VÉRIFIÉE (voir l'en-tête du module).

    Valeur de la production propre consommée (m10 jours par mois × m11 mois × m13 valeur par jour) ; les ménages
    dont la valeur par tête est à 2 écarts-types ou plus (logarithme, non pondéré) et dépasse 100 000 FCFA prennent
    la médiane non pondérée des ménages. Les dons reçus (m15, m16, m18) sont corrigés de même mais non retenus.
    """
    t = lire(Path(afd) / ALIMENTATION_AFD, ["hh1", "hh2", "m10", "m11", "m13", "m15", "m16", "m18"]).astype("float64")
    t["hhid"] = hhid(t)
    t["inc_cons_ownFood"] = f32(t["m10"] * t["m11"] * t["m13"])
    t["inc_cons_otherFood"] = f32(t["m15"] * t["m16"] * t["m18"])
    t["inc_cons_ownFood_hh"] = total_par(t, "hhid", "inc_cons_ownFood")
    t["inc_cons_otherFood_hh"] = total_par(t, "hhid", "inc_cons_otherFood")
    m = t[["hhid", "inc_cons_ownFood_hh", "inc_cons_otherFood_hh"]].drop_duplicates()
    m = m.merge(menages[["hhid", "hhsize"]], on="hhid", how="left", validate="m:1")
    for v in ["inc_cons_ownFood", "inc_cons_otherFood"]:
        par_tete = f32(m[f"{v}_hh"] / m["hhsize"])
        ln = log_positif(par_tete)
        base = ln[par_tete != 0]
        niveau = niveaux(ln, base.mean(), base.std(ddof=1), defaut=0)
        mediane = m[f"{v}_hh"].median()  # sum `var'_hh, d (non pondéré, zéros compris)
        x = m[f"{v}_hh"]
        m.loc[(niveau >= 2) & x.notna() & (x > 100000), f"{v}_hh"] = f32(mediane)
    m["inc_autocons_hh"] = rowtotal(m["inc_cons_ownFood_hh"])
    m = m[m["inc_autocons_hh"].notna() & (m["inc_autocons_hh"] != 0)]
    return m[["hhid", "inc_autocons_hh"]]


def agrege_menage(chemin, colonnes, nettoyer=None):
    """Lit un fichier de l'AFD et rend la table et les ``egen sum`` par ménage de ``colonnes``."""
    t = lire(chemin, ["hh1", "hh2"] + colonnes).astype("float64")
    t["hhid"] = hhid(t)
    if nettoyer:
        nettoyer(t)
    sommes = {c: total_par(t, "hhid", c) for c in colonnes}
    return t, sommes


def elevage(afd):
    def net(t):
        t.loc[t["g10"] == 96000000, "g10"] = np.nan
    t, s = agrege_menage(Path(afd) / "elevage.dta", ["g10", "g12"], net)
    t["inc_vente_elevage_hh"] = rowtotal(s["g12"], s["g10"])
    r = t[["hhid", "inc_vente_elevage_hh"]].drop_duplicates()
    return r[r["inc_vente_elevage_hh"] != 0]


def miel(afd):
    t, s = agrege_menage(Path(afd) / "elevages_suite.dta", ["g15", "g18", "g21", "g24"])
    t["inc_vente_miel_etc_hh"] = f32(rowtotal(s["g15"], s["g18"], s["g21"], s["g24"]) * 12)
    r = t[["hhid", "inc_vente_miel_etc_hh"]].drop_duplicates()
    return r[r["inc_vente_miel_etc_hh"] != 0]


def marge_agricole(afd):
    def net(t):
        t.loc[t["h20a"] == 999999, "h20a"] = np.nan
        t.loc[t["h20b"] == 999999, "h20b"] = np.nan
        t.loc[t["h20c"] == 9999999, "h20c"] = np.nan
        t.loc[t["h26"].notna() & (t["h26"] >= 85000000), "h26"] = np.nan
    t, s = agrege_menage(Path(afd) / "culture_suite.dta", ["h20a", "h20b", "h20c", "h26"], net)
    cout = rowtotal(s["h20a"], s["h20b"], s["h20b"])  # sic : h20b deux fois, h20c ignoré
    t["inc_marge_agri_hh"] = f32(s["h26"] - cout)
    r = t[["hhid", "inc_marge_agri_hh"]].drop_duplicates()
    v = r["inc_marge_agri_hh"]
    return r[v.notna() & (v != 0) & (v >= 0)]


POSTES = [("inc_act1_salary", "i1"), ("inc_act1_other", "i2"), ("inc_act2", "i3"), ("inc_pension", "i4"),
          ("inc_rent", "i5"), ("inc_interest", "i6"), ("inc_grant", "i7"), ("inc_help_monney", "i8"),
          ("inc_food_help_nature", "i9"), ("inc_Nfood_help_nature", "i10"), ("inc_other", "i11"),
          ("savings", "i12")]
CORRIGES = ["inc_savings", "inc_act1_salary", "inc_act1_other", "inc_act2", "inc_pension", "inc_rent",
            "inc_help_monney", "inc_food_help_nature", "inc_Nfood_help_nature", "inc_other", "inc_grant"]


def construire(afd, menages, alimentation=True):
    colonnes = ["hh1", "hh2", "a0", "pond", "hhsize", "a1", "a2", "a4aimput", "a5", "ed1a"]
    colonnes += [f"{p}{s}" for _, p in POSTES for s in "ab"]
    b = lire(Path(afd) / "baseindividu.vf.dta", colonnes)
    b = b.astype({c: "float64" for c in b.columns if c != "a4aimput"})
    b["hhid"] = hhid(b)
    b["pid"] = b["a0"]
    b = b.merge(menages[["hhid", "weight"]], on="hhid", how="left", validate="m:1")
    b["cov_i_sexe"] = recode(b["a1"], [([1], 1), ([2], 2)])
    b["cov_i_age"] = b["a4aimput"].astype("float64")
    b["cov_i_lien_cm"] = recode(b["a2"], [([1], 1), ([2], 2), ([3], 3), ([4], 4), ((5, 11), 5),
                                          ([12], 6), ((14, 17), 6), ([13], 7)])

    if alimentation:
        b = b.merge(autoconsommation(afd, menages), on="hhid", how="left", validate="m:1")
    for f in (elevage, miel, marge_agricole):
        b = b.merge(f(afd), on="hhid", how="left", validate="m:1")
    for v in ["inc_vente_miel_etc_hh", "inc_vente_elevage_hh", "inc_marge_agri_hh"]:
        b[v] = b[v].fillna(0)
    for v in ["inc_vente_miel_etc_hh", "inc_vente_elevage_hh", "inc_marge_agri_hh"]:
        ln = log_positif(b[v])
        moyenne, sd = ln.mean(), ln.std(ddof=1)
        p50 = ln.median()  # su ln_`var', d : la médiane du LOGARITHME remplace la valeur (sic)
        niv = niveaux(ln, moyenne, sd)
        # sd_ln_`var'>=3 : vrai aussi quand sd_ln_ manque (valeur à moins d'un écart-type, ou nulle) -- règle de Stata
        b.loc[(niv.isna() | (niv >= 3)) & (b[v] > 1000000) & b[v].notna(), v] = f32(p50)

    for nom, p in POSTES:
        b[f"{nom}_fcfa"] = b[f"{p}a"]
        b[f"{nom}_TU"] = b[f"{p}b"]
    garde = pd.Series(True, index=b.index)
    for nom, _ in POSTES:
        garde &= ~b[f"{nom}_fcfa"].isin([99999999, 999999999, 999999])
    b = b[garde].copy()
    facteurs = {1: 253, 2: 52.28, 3: 12, 4: 3, 5: 2, 6: 1}
    for nom, _ in POSTES:
        v = pd.Series(np.nan, index=b.index)
        for tu, k in facteurs.items():
            m = b[f"{nom}_TU"] == tu
            v[m] = f32(b.loc[m, f"{nom}_fcfa"] * k)
        b[nom] = v
    b = b.rename(columns={"savings": "inc_savings", "savings_fcfa": "inc_savings_fcfa",
                          "savings_TU": "inc_savings_TU"})
    b["inc_act1"] = rowtotal(b["inc_act1_salary"], b["inc_act1_other"])

    niv = {}
    for v in ["inc_act1_salary", "inc_act1_other", "inc_act1", "inc_interest", "inc_act2", "inc_pension",
              "inc_rent", "inc_grant", "inc_help_monney", "inc_food_help_nature", "inc_Nfood_help_nature",
              "inc_other", "inc_savings"]:
        ln = log_positif(b[v])
        moyenne, sd = moyenne_ecart_type_aw(ln, b["weight"])
        niv[v] = niveaux(ln, moyenne, sd)
    for v in CORRIGES:
        p50 = mediane_aw(b[v], b["pond"])
        x = b[v]
        hors = (niv[v] > 3) & niv[v].notna() & (x > 2000000) & x.notna() & (x != 0)
        b.loc[hors, v] = f32(p50)
        if v != "inc_savings":
            x = b[v]
            jour = (b[f"{v}_TU"] == 1) & niv[v].isin([2, 3]) & (x > 2000000)
            b.loc[jour, v] = f32(b.loc[jour, f"{v}_fcfa"] * CORRECT_NBRDAY)
    b["inc_act1"] = rowtotal(b["inc_act1_salary"], b["inc_act1_other"], missing=True)

    sortie = b[["hhid", "pid", "cov_i_sexe", "cov_i_age", "cov_i_lien_cm"]].copy()
    for v in ["inc_act1", "inc_interest", "inc_act2", "inc_pension", "inc_rent", "inc_grant", "inc_help_monney",
              "inc_food_help_nature", "inc_Nfood_help_nature", "inc_other", "inc_savings"]:
        court = v[4:]
        sortie[f"rev_i_{court}"] = b[v]
        sortie[f"rev_{court}_hh"] = total_par(b, "hhid", v)
    sortie["cov_i_statut_matrimonial"] = recode(b["a5"], [((1, 5), 1), ([6, 10], 2), ([7, 8, 9], 3)])
    chom = pd.Series(np.where(b["ed1a"].notna(), 1.0, np.nan), index=b.index)
    chom[b["inc_act1"].notna()] = 0
    sortie["cov_i_chomage"] = chom
    inact = pd.Series(np.where(chom.isna() & (b["cov_i_age"].isna() | (b["cov_i_age"] >= 15)), 1.0, np.nan),
                      index=b.index)
    inact[chom.notna()] = 0
    sortie["cov_i_inactif"] = inact
    for v in ["inc_vente_miel_etc_hh", "inc_vente_elevage_hh", "inc_marge_agri_hh"]:
        court = v[4:-3]
        sortie[f"rev_{court}_hh"] = b[v]
        sortie[f"rev_i_{court}"] = f32(b[v] / b["hhsize"])
    if alimentation:
        sortie["rev_autocons_hh"] = b["inc_autocons_hh"]
        sortie["rev_i_autocons"] = f32(b["inc_autocons_hh"] / b["hhsize"])
    return sortie

