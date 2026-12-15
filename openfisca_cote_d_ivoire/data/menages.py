"""Ménages et individus : réplique de ``1a-gen-hh-data.do`` (TaxIneq, 01-prepare-data-civ).

Portage limité aux variables qui alimentent les produits finaux (via les étapes revenus, consommation et ceq). Non
portés (sans usage aval, A-12) : cultures, ``work_*``, expérience, ethnie, nationalité, anthropométrie, variables
d'éducation autres que la classe fréquentée et le type d'école.

Deux temps, comme ``ceq.py`` : les opérations sur les LIGNES (lectures, fusions, filtre et agrégation des activités
d'``actgenrevenu``) font deux bases, une par grain (:func:`base_menages` : une ligne par ménage de Section 0 ;
:func:`base_individus` : une ligne par membre de Section A) ; puis chaque colonne produite est une fonction marquée
``@variable`` sur les colonnes de sa base (``GRAPHE``, calculé une fois par grain). Les colonnes brutes gardent leur
nom de l'enquête, sauf ``strate`` de Section 0, qui entre sous le nom ``strate_enquete`` (1a appelle ``strate`` une
autre variable). Bizarreries du do-file (A-1 à A-13) : ``BIZARRERIES.md``.
"""

import sys
from importlib.resources import files
from pathlib import Path

import numpy as np
import pandas as pd

from openfisca_cote_d_ivoire.data._lignage import Graphe, variable
from openfisca_cote_d_ivoire.data._stata import etiquettes, f32, lire, recode
from openfisca_cote_d_ivoire.data.env_2015 import hhid

SECTEURS = pd.read_csv(
    files("openfisca_cote_d_ivoire.data.parametres") / "secteurs_calage_eb2a.csv", dtype=str, keep_default_na=False
)
"""Règles de ``99-assignation-to-sector.do`` (secteur de calage d'après le libellé de la branche d'activité)."""

COLONNES_MENAGES = ["hhid", "strata", "region", "depart", "strate", "district", "stratan", "urban", "weight", "pond",
                    "nregion", "survdate"]
"""Colonnes de la table des ménages avant l'ajout des caractéristiques du chef (``hhdata2015``, dans l'ordre)."""
COLONNES_EMPLOI = ["occup98", "cov_i_cadre", "cov_i_secteur_publique_prive", "cov_i_secteur_formel_informel",
                   "cov_i_secteur_calage", "chiffre_affaire", "benefice", "cov_i_categorie_CGU", "independants_taxe"]
COLONNES_INDIVIDUS = ["hhsize", "sexe", "age", "linkhead", "pond", "cov_i_no_mere", "cov_i_no_pere"]
COLONNES_EDUCATION = ["cov_i_classe_frequente", "cov_i_type_ecole"]


# --- opérations sur les lignes ---


def base_menages(wb, afd):
    """Une ligne par ménage de Section 0, avec les poids de Section A (moyenne du ménage, ``pond`` du chef) et la
    date d'enquête du chef (``baseindividu.vf``). Fusions ``left`` (A-10)."""
    s0 = lire(Path(wb) / "Section 0.dta")
    m = pd.DataFrame({"hhid": hhid(s0)})
    for c in ["b05_region", "b06_departemen", "b07_souspref", "milieu"]:
        m[c] = s0[c]
    m["strate_enquete"] = s0["strate"]

    sa = lire(Path(wb) / "Section A.dta", ["hh1", "hh2", "a0", "pond"])
    sa["hhid"] = hhid(sa)
    sa["pond_moyen"] = sa.groupby("hhid")["pond"].transform("mean")  # egen mean, avant l'arrondi (A-8)
    chef = sa[sa["a0"] == 1][["hhid", "pond_moyen", "pond"]]
    m = m.merge(chef, on="hhid", how="left", validate="1:1")

    bi = lire(Path(afd) / "baseindividu.vf.dta", ["hh1", "hh2", "a0", "a03mm", "a03jj", "a03aa"])
    bi = bi[bi["a0"] == 1].copy()
    bi["hhid"] = hhid(bi)
    return m.merge(bi[["hhid", "a03aa", "a03mm", "a03jj"]], on="hhid", how="left", validate="1:1")


def independants(afd):
    """Activités d'``actgenrevenu`` (AFD) ramenées à une ligne par personne : régime fiscal, chiffre d'affaires et
    bénéfice annuels (sommés sur les activités), code d'entreprise. Filtre ``f17 < 5`` (A-5), correction d'une valeur
    (A-6), personnes à deux activités supprimées (A-4)."""
    a = lire(Path(afd) / "actgenrevenu.dta", ["hh1", "hh2", "f4a", "f17", "f14", "f5", "f15", "f3b_codentreprise"])
    a = a.astype("float64")
    a["hhid"] = hhid(a)
    a["pid"] = a["f4a"]
    a = a[a["f17"].notna() & (a["f17"] < 5)].copy()
    a.loc[a["f14"] == 120000000, "f14"] = a["f14"] / 10
    a["chiffre_affaire"] = f32(a["f14"] * a["f5"])
    a["benefice"] = f32(a["f15"] * a["f5"])
    a = a.rename(columns={"f17": "indep_regime_fiscal"})
    # egen sum : manquants comptés 0, résultat float
    a["tot_chiffre_affaire"] = f32(a.groupby(["hhid", "pid"])["chiffre_affaire"].transform(lambda s: s.fillna(0).sum()))
    a["tot_benefice"] = f32(a.groupby(["hhid", "pid"])["benefice"].transform(lambda s: s.fillna(0).sum()))
    a = a[["indep_regime_fiscal", "hhid", "pid", "f3b_codentreprise", "tot_chiffre_affaire", "tot_benefice"]].rename(
        columns={"tot_chiffre_affaire": "chiffre_affaire", "tot_benefice": "benefice"})
    a["dup"] = a.groupby(["hhid", "pid"])["pid"].transform("size")
    a = a[a["dup"] != 2].drop(columns="dup").drop_duplicates()
    return a


def base_individus(wb, afd):
    """Une ligne par membre de Section A ; Section EB (et les activités d'indépendant des personnes qui y figurent),
    Section D en fusions ``left``. ``ligne_eb`` : la personne figure dans Section EB."""
    sa = lire(Path(wb) / "Section A.dta", ["hh1", "hh2", "a0", "a1", "a2", "a4aimput", "a16", "a19", "pond"])
    i = pd.DataFrame({"hhid": hhid(sa), "pid": sa["a0"].astype("float64")})
    for c in ["a1", "a2", "a4aimput", "a16", "a19"]:
        i[c] = sa[c]
    i["pond"] = sa["pond"].astype("float64")  # pond individuel : la fusion m:1 avec les ménages ne l'écrase pas

    eb = lire(Path(wb) / "Section EB.dta", ["hh1", "hh2", "ebqid", "eb3b", "eb4", "eb12c", "eb2a_nombranchactiv"])
    e = pd.DataFrame({"hhid": hhid(eb), "pid": eb["ebqid"].astype("float64")})
    for c in ["eb3b", "eb4", "eb12c", "eb2a_nombranchactiv"]:
        e[c] = eb[c]
    e["ligne_eb"] = True
    ind = independants(afd)
    e = e.merge(ind, on=["hhid", "pid"], how="left", validate="1:1")
    i = i.merge(e, on=["hhid", "pid"], how="left", validate="1:1")
    i["ligne_eb"] = i["ligne_eb"].eq(True)

    d = lire(Path(wb) / "Section D.dta", ["hh1", "hh2", "dqid", "dq14", "dq15"])
    d = pd.DataFrame({"hhid": hhid(d), "pid": d["dqid"].astype("float64"), "dq14": d["dq14"], "dq15": d["dq15"]})
    return i.merge(d, on=["hhid", "pid"], how="left", validate="1:1")


# --- ménages (grain : ménage de Section 0) ---


@variable
def strata(strate_enquete):
    return strate_enquete.astype("float64")


@variable
def region(b05_region):
    return b05_region.astype("float64")


@variable
def depart(b06_departemen):
    return b06_departemen.astype("float64")


@variable
def strate(region, b07_souspref):
    """La région, sauf trois sous-préfectures (202, 203, 205) mises à 0."""
    return region.where(~b07_souspref.astype("float64").isin([202, 203, 205]), 0)


@variable
def district(region):
    return recode(region, [([1], 1), ([25, 31, 9], 2), ([5, 13], 3), ([24, 10], 4), ([17, 15], 5),
                           ([21, 29, 33, 11], 6), ([16, 26, 30], 7), ([18, 27, 6], 8), ([2, 12], 9),
                           ([20, 3, 32], 10), ([4, 28], 11), ([22, 19, 14], 12), ([7], 13), ([23, 8], 14)])


@variable
def stratan(strata, depart):
    """Strate regroupée en 11 (codes 25 et 29 oubliés : A-9), corrigée par département."""
    s = recode(strata, [([7, 11, 21, 33], 1), ([5], 2), ([4, 28], 3), ([2, 12, 17], 4), ([3, 20, 32], 5),
                        ([8, 23], 6), ([10, 14, 19, 22, 24], 7), ([6, 18, 27], 8), ([13, 15, 16, 26, 30], 9),
                        ([9, 31], 10), ([1], 11)])
    s[depart.isin([19, 33, 64])] = 1
    s[depart.isin([77, 38])] = 10
    return recode(s, [([1], 8), ([2], 9), ([3], 1), ([4], 2), ([5], 4), ([6], 3), ([7], 10), ([8], 5), ([9], 6),
                      ([10], 7), ([11], 11)])


@variable
def urban(milieu):
    return recode(milieu, [([1], 1), ([2], 0)])


@variable
def weight(pond_moyen):
    """Moyenne des ``pond`` du ménage arrondie (A-8) ; ``round()`` de Stata : demi vers le haut."""
    return f32(np.floor(f32(pond_moyen) + 0.5))


@variable
def nregion(stratan, depart):
    n = recode(stratan, [([1, 3, 4, 10], 1), ([6, 8, 9], 2), ([2, 5, 7], 3), ([11], 4)])
    n[depart.isin([21, 30])] = 3
    return n


@variable
def survdate(a03aa, a03mm, a03jj):
    """Date d'enquête du chef (manquante si le ménage n'a pas de chef dans ``baseindividu.vf``)."""
    return pd.to_datetime(dict(year=a03aa, month=a03mm, day=a03jj), errors="coerce")


@variable
def clid(hhid):
    """Grappe : identifiant du ménage sans ses trois derniers chiffres."""
    return (hhid - hhid.astype("int64").astype(str).str[-3:].astype(float)) / 1000


# --- individus (grain : membre de Section A) ---


@variable
def hhsize(hhid):
    return hhid.groupby(hhid).transform("size").astype("float64")


@variable
def sexe(a1):
    return recode(a1, [([1], 1), ([2], 2), ("nonmiss", np.nan)])


@variable
def age(a4aimput):
    return a4aimput.astype("float64")


@variable
def linkhead(a2):
    return recode(a2, [([1], 1), ([2], 2), ([3], 3), ([4], 4), ([5], 5), ([6], 6), ([7], 7), ([8], 8), ([9], 9),
                       ([10], 10), ([11, 12], 12), ([13], 11), ([14, 15, 16, 17], 13), ("nonmiss", np.nan)])


@variable
def cov_i_no_mere(a16):
    return a16.where(a16 != 98)


@variable
def cov_i_no_pere(a19):
    return a19.where(a19 != 98)


@variable
def occup98(eb3b):
    return recode(eb3b, [((1, 4), 1), ((5, 7), 3), ((8, 9), 4), ([10], 5), ([11], 6), ([12], 7), ([13], 8),
                         ([14], 9), ([15], 10), ([16], 11), ([17, 18, 20], 12), ([19, 21], 13),
                         ([22, 23, 24, 25, 26, 88], 14)])


@variable
def cov_i_cadre(occup98, ligne_eb):
    """Cadre = catégorie 5-7 de eb3b (A-3) ; manquant hors de Section EB."""
    return (occup98 == 3).astype("float64").where(ligne_eb)


@variable
def caisse_retraite(eb12c):
    return eb12c.where(eb12c == 1, 0)


@variable
def cov_i_secteur_publique_prive(occup98, caisse_retraite):
    """1 fonctionnaire sans caisse de retraite, 0 avec caisse (même fonctionnaire : A-2), manquant sinon."""
    pub = pd.Series(np.where(occup98 == 1, 1.0, np.nan), index=occup98.index)
    pub[caisse_retraite == 1] = 0
    return pub


@variable
def cov_i_secteur_formel_informel(occup98, caisse_retraite, ligne_eb):
    """Formel = fonctionnaire ou caisse de retraite ; manquant hors de Section EB."""
    formel = pd.Series(np.where(occup98 == 1, 1.0, np.nan), index=occup98.index)
    formel[caisse_retraite == 1] = 1
    return formel.fillna(0).where(ligne_eb)


@variable
def secteur_calage_statut(eb3b, eb4):
    """Secteur de calage d'après la catégorie (eb3b) puis l'employeur (eb4). ``inlist(eb3b_original, 1/4, …)`` : 1/4
    est une division (0,25) dans une expression Stata (A-1)."""
    cal = pd.Series(np.nan, index=eb3b.index)
    cal[eb3b.isin([17, 18, 20])] = 1
    cal[eb3b.isin([0.25, 14, 19, 21])] = 3
    cal[eb4.isin([6]) & cal.isna()] = 1
    cal[eb4.isin([5, 7, 8]) & cal.isna()] = 2
    cal[eb4.isin([9, 10, 11, 12]) & cal.isna()] = 3
    return cal


@variable
def cov_i_secteur_calage(secteur_calage_statut, eb2a_nombranchactiv, ligne_eb):
    """Complété d'après le libellé de la branche (:func:`secteur_eb2a`, A-13) ; manquant hors de Section EB."""
    texte = eb2a_nombranchactiv.where(ligne_eb).fillna("").astype(str)
    return secteur_eb2a(texte, secteur_calage_statut).where(ligne_eb)


def secteur_eb2a(texte, secteur):
    """99-assignation-to-sector.do : règles appliquées dans l'ordre, seulement aux lignes encore manquantes."""
    secteur = secteur.copy()
    for r in SECTEURS.itertuples():
        libre = secteur.isna()
        if r.regle == "egal":
            masque = texte == r.motif_1
        else:
            masque = texte.str.contains(r.motif_1, regex=False)
            if r.motif_2:
                masque &= texte.str.contains(r.motif_2, regex=False)
        secteur[libre & masque] = float(r.secteur)
    return secteur


@variable
def cov_i_categorie_CGU(f3b_codentreprise, libelles_f3b):
    """Catégorie de la contribution globale unique : 3 services (d'après le libellé), 1 ou 2 d'après le code."""
    code = f3b_codentreprise
    label = code.map(lambda c: libelles_f3b.get(int(c), "") if pd.notna(c) else "")
    cgu = pd.Series(np.where(label.str.contains("service", regex=False), 3.0, np.nan), index=code.index)
    cgu[(code >= 1112) & (code <= 15922) & (cgu != 3)] = 1
    cgu[code.isin([2110, 2122, 10001, 13100, 13210, 14101]) & (cgu != 3)] = 2
    return cgu


@variable
def independants_taxe(indep_regime_fiscal, cov_i_secteur_formel_informel, eb3b):
    """1 si régime fiscal 1-4 (formels exclus), 0 pour les autres indépendants de eb3b = 14 (A-5)."""
    regime = indep_regime_fiscal.where(cov_i_secteur_formel_informel != 1)
    it = recode(regime, [((1, 4), 1)])
    it[(eb3b == 14) & (it != 1)] = 0
    return it


@variable
def cov_i_classe_frequente(dq14):
    return recode(dq14, [([1], 1), ((1, 7), 2), ((8, 18), 3), ((19, 22), 4)])


@variable
def cov_i_type_ecole(dq15, cov_i_classe_frequente):
    te = pd.Series(np.where(dq15 == 1, 1.0, np.nan), index=dq15.index)
    te[te.isna() & cov_i_classe_frequente.notna()] = 0
    return te


GRAPHE = Graphe(sys.modules[__name__])


def _calculer(colonnes, entrees):
    """Table des ``colonnes`` : variables du graphe, les autres reprises telles quelles de la base."""
    v = GRAPHE.calculer([c for c in colonnes if c in GRAPHE.noeuds], entrees)
    return pd.DataFrame({c: v[c] if c in v else entrees[c] for c in colonnes})


def menages(wb, afd):
    """``hhdata2015`` avant l'ajout des caractéristiques du chef."""
    b = base_menages(wb, afd)
    return _calculer(COLONNES_MENAGES, {c: b[c] for c in b.columns})


def individus(wb, afd):
    """Une ligne par membre de Section A : emploi, démographie, éducation (sans les colonnes du ménage)."""
    b = base_individus(wb, afd)
    entrees = {c: b[c] for c in b.columns}
    entrees["libelles_f3b"] = etiquettes(Path(afd) / "actgenrevenu.dta", "f3b_codentreprise")
    colonnes = ["hhid", "pid"] + COLONNES_EMPLOI + COLONNES_INDIVIDUS + COLONNES_EDUCATION
    return _calculer(colonnes, entrees)


def construire(wb, afd):
    """Rend ``(menages, individus)`` (``hhdata2015`` et ``indata2015`` du run Stata)."""
    m = menages(wb, afd)
    i = individus(wb, afd)
    i = i.merge(m.drop(columns="pond"), on="hhid", how="left", validate="m:1")
    i = i.sort_values(["hhid", "pid"]).reset_index(drop=True)
    chefs = i[i["linkhead"] == 1].rename(columns={"age": "agehead", "sexe": "sexhead"})
    hh = m.merge(chefs[["hhid", "hhsize", "agehead", "sexhead"]], on="hhid", how="inner", validate="1:1")
    hh["clid"] = GRAPHE.calculer(["clid"], {"hhid": hh["hhid"]})["clid"]
    return hh, i
