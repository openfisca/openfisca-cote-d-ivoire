"""Ménages et individus : réplique de ``1a-gen-hh-data.do`` (TaxIneq, 01-prepare-data-civ).

Portage limité aux variables qui alimentent les produits finaux (via les étapes revenus, consommation et ceq). Non
portés (sans usage aval) : cultures, ``work_*``, expérience, ethnie, nationalité, anthropométrie, variables
d'éducation autres que la classe fréquentée et le type d'école.
"""

from importlib.resources import files
from pathlib import Path

import numpy as np
import pandas as pd

from openfisca_cote_d_ivoire.data._stata import etiquettes, f32, lire, recode
from openfisca_cote_d_ivoire.data.env_2015 import hhid

SECTEURS = pd.read_csv(
    files("openfisca_cote_d_ivoire.data.parametres") / "secteurs_calage_eb2a.csv", dtype=str, keep_default_na=False
)
"""Règles de ``99-assignation-to-sector.do`` (secteur de calage d'après le libellé de la branche d'activité)."""


def menages(wb, afd):
    s0 = lire(Path(wb) / "Section 0.dta")
    m = pd.DataFrame({"hhid": hhid(s0)})
    m["strata"] = s0["strate"].astype("float64")
    m["region"] = s0["b05_region"].astype("float64")
    m["depart"] = s0["b06_departemen"].astype("float64")
    souspref = s0["b07_souspref"].astype("float64")
    m["strate"] = m["region"].where(~souspref.isin([202, 203, 205]), 0)
    m["district"] = recode(m["region"], [([1], 1), ([25, 31, 9], 2), ([5, 13], 3), ([24, 10], 4), ([17, 15], 5),
                                         ([21, 29, 33, 11], 6), ([16, 26, 30], 7), ([18, 27, 6], 8), ([2, 12], 9),
                                         ([20, 3, 32], 10), ([4, 28], 11), ([22, 19, 14], 12), ([7], 13),
                                         ([23, 8], 14)])
    _s = recode(m["strata"], [([7, 11, 21, 33], 1), ([5], 2), ([4, 28], 3), ([2, 12, 17], 4), ([3, 20, 32], 5),
                              ([8, 23], 6), ([10, 14, 19, 22, 24], 7), ([6, 18, 27], 8),
                              ([13, 15, 16, 26, 30], 9), ([9, 31], 10), ([1], 11)])
    _s[m["depart"].isin([19, 33, 64])] = 1
    _s[m["depart"].isin([77, 38])] = 10
    m["stratan"] = recode(_s, [([1], 8), ([2], 9), ([3], 1), ([4], 2), ([5], 4), ([6], 3), ([7], 10), ([8], 5),
                               ([9], 6), ([10], 7), ([11], 11)])
    m["urban"] = recode(s0["milieu"], [([1], 1), ([2], 0)])

    # Poids : moyenne de pond dans le ménage (egen mean, float), arrondie ; pond du chef (a0 == 1)
    sa = lire(Path(wb) / "Section A.dta", ["hh1", "hh2", "a0", "pond"])
    sa["hhid"] = hhid(sa)
    poids = f32(sa.groupby("hhid")["pond"].transform("mean"))
    sa["weight"] = f32(np.floor(poids + 0.5))  # round() de Stata : demi vers le haut
    chef = sa[sa["a0"] == 1][["hhid", "weight", "pond"]]
    m = m.merge(chef, on="hhid", how="left", validate="1:1")

    m["nregion"] = recode(m["stratan"], [([1, 3, 4, 10], 1), ([6, 8, 9], 2), ([2, 5, 7], 3), ([11], 4)])
    m.loc[m["depart"].isin([21, 30]), "nregion"] = 3

    bi = lire(Path(afd) / "baseindividu.vf.dta", ["hh1", "hh2", "a0", "a03mm", "a03jj", "a03aa"])
    bi = bi[bi["a0"] == 1].copy()
    bi["hhid"] = hhid(bi)
    bi["survdate"] = pd.to_datetime(dict(year=bi["a03aa"], month=bi["a03mm"], day=bi["a03jj"]), errors="coerce")
    m = m.merge(bi[["hhid", "survdate"]], on="hhid", how="left", validate="1:1")
    return m


def individus(wb):
    sa = lire(Path(wb) / "Section A.dta", ["hh1", "hh2", "a0", "a1", "a2", "a4aimput", "a16", "a19", "pond"])
    i = pd.DataFrame({"hhid": hhid(sa), "pid": sa["a0"].astype("float64")})
    i["hhsize"] = i.groupby("hhid")["pid"].transform("size").astype("float64")
    i["sexe"] = recode(sa["a1"], [([1], 1), ([2], 2), ("nonmiss", np.nan)])
    i["age"] = sa["a4aimput"].astype("float64")
    i["linkhead"] = recode(sa["a2"], [([1], 1), ([2], 2), ([3], 3), ([4], 4), ([5], 5), ([6], 6), ([7], 7),
                                      ([8], 8), ([9], 9), ([10], 10), ([11, 12], 12), ([13], 11),
                                      ([14, 15, 16, 17], 13), ("nonmiss", np.nan)])
    i["pond"] = sa["pond"].astype("float64")  # pond individuel : la fusion m:1 avec hhdata ne l'écrase pas
    i["cov_i_no_mere"] = sa["a16"].where(sa["a16"] != 98)
    i["cov_i_no_pere"] = sa["a19"].where(sa["a19"] != 98)
    return i


def independants(afd):
    """actgenrevenu (AFD) : régime fiscal, chiffre d'affaires, bénéfice, catégorie CGU."""
    chemin = Path(afd) / "actgenrevenu.dta"
    a = lire(chemin, ["hh1", "hh2", "f4a", "f17", "f14", "f5", "f15", "f3b_codentreprise"])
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
    libelles = etiquettes(chemin, "f3b_codentreprise")
    label = a["f3b_codentreprise"].map(lambda c: libelles.get(int(c), "") if pd.notna(c) else "")
    code = a["f3b_codentreprise"]
    cgu = pd.Series(np.where(label.str.contains("service", regex=False), 3.0, np.nan), index=a.index)
    cgu[(code >= 1112) & (code <= 15922) & (cgu != 3)] = 1
    cgu[code.isin([2110, 2122, 10001, 13100, 13210, 14101]) & (cgu != 3)] = 2
    a["cov_i_categorie_CGU"] = cgu
    a = a[["indep_regime_fiscal", "hhid", "pid", "f3b_codentreprise", "tot_chiffre_affaire", "tot_benefice",
           "cov_i_categorie_CGU"]].rename(columns={"tot_chiffre_affaire": "chiffre_affaire",
                                                   "tot_benefice": "benefice"})
    a["dup"] = a.groupby(["hhid", "pid"])["pid"].transform("size")
    a = a[a["dup"] != 2].drop(columns="dup").drop_duplicates()
    return a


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


def emploi(wb, afd):
    eb = lire(Path(wb) / "Section EB.dta", ["hh1", "hh2", "ebqid", "eb3b", "eb4", "eb12c", "eb2a_nombranchactiv"])
    e = pd.DataFrame({"hhid": hhid(eb), "pid": eb["ebqid"].astype("float64")})
    eb3b = eb["eb3b"].astype("float64")
    e["occup98"] = recode(eb3b, [((1, 4), 1), ((5, 7), 3), ((8, 9), 4), ([10], 5), ([11], 6), ([12], 7), ([13], 8),
                                 ([14], 9), ([15], 10), ([16], 11), ([17, 18, 20], 12), ([19, 21], 13),
                                 ([22, 23, 24, 25, 26, 88], 14)])
    e["cov_i_cadre"] = (e["occup98"] == 3).astype("float64")
    caisse = eb["eb12c"].where(eb["eb12c"] == 1, 0)
    pub = pd.Series(np.where(e["occup98"] == 1, 1.0, np.nan), index=e.index)
    formel = pub.copy()
    formel[caisse == 1] = 1
    pub[caisse == 1] = 0
    formel = formel.fillna(0)
    e["cov_i_secteur_publique_prive"] = pub
    e["cov_i_secteur_formel_informel"] = formel
    # inlist(eb3b_original, 1/4, 14, 19, 21) : 1/4 est une division (0,25) dans une expression Stata
    cal = pd.Series(np.nan, index=e.index)
    cal[eb3b.isin([17, 18, 20])] = 1
    cal[eb3b.isin([0.25, 14, 19, 21])] = 3
    eb4 = eb["eb4"]
    cal[eb4.isin([6]) & cal.isna()] = 1
    cal[eb4.isin([5, 7, 8]) & cal.isna()] = 2
    cal[eb4.isin([9, 10, 11, 12]) & cal.isna()] = 3
    texte = eb["eb2a_nombranchactiv"].fillna("").astype(str)
    e["cov_i_secteur_calage"] = secteur_eb2a(texte, cal)
    e["eb3b"] = eb3b

    ind = independants(afd)
    e = e.merge(ind[["hhid", "pid", "indep_regime_fiscal", "chiffre_affaire", "benefice", "cov_i_categorie_CGU"]],
                on=["hhid", "pid"], how="left", validate="1:1")
    e.loc[e["cov_i_secteur_formel_informel"] == 1, "indep_regime_fiscal"] = np.nan
    it = recode(e["indep_regime_fiscal"], [((1, 4), 1)])
    it[(e["eb3b"] == 14) & (it != 1)] = 0
    e["independants_taxe"] = it
    return e.drop(columns=["eb3b", "indep_regime_fiscal"])


def education(wb):
    d = lire(Path(wb) / "Section D.dta", ["hh1", "hh2", "dqid", "dq14", "dq15"])
    e = pd.DataFrame({"hhid": hhid(d), "pid": d["dqid"].astype("float64")})
    e["cov_i_classe_frequente"] = recode(d["dq14"], [([1], 1), ((1, 7), 2), ((8, 18), 3), ((19, 22), 4)])
    te = pd.Series(np.where(d["dq15"] == 1, 1.0, np.nan), index=e.index)
    te[te.isna() & e["cov_i_classe_frequente"].notna()] = 0
    e["cov_i_type_ecole"] = te
    return e


def construire(wb, afd):
    """Rend ``(menages, individus)`` (``hhdata2015`` et ``indata2015`` du run Stata)."""
    m = menages(wb, afd)
    i = individus(wb)
    i = emploi(wb, afd).merge(i, on=["hhid", "pid"], how="right", validate="1:1")
    i = i.merge(education(wb), on=["hhid", "pid"], how="left", validate="1:1")
    i = i.merge(m.drop(columns="pond"), on="hhid", how="left", validate="m:1")
    i = i.sort_values(["hhid", "pid"]).reset_index(drop=True)
    chefs = i[i["linkhead"] == 1].rename(columns={"age": "agehead", "sexe": "sexhead"})
    hh = m.merge(chefs[["hhid", "hhsize", "agehead", "sexhead"]], on="hhid", how="inner", validate="1:1")
    hh["clid"] = (hh["hhid"] - hh["hhid"].astype("int64").astype(str).str[-3:].astype(float)) / 1000
    return hh, i
