"""Consommation des ménages : réplique de ``1c-gen-cons-data.do`` (TaxIneq, 01-prepare-data-civ).

Les dépenses alimentaires (:func:`depenses_alimentaires`, ``Section M.dta`` ou ``aliment_apureT.dta``) et les deux totaux qui les incluent
(:func:`totaliser`) sont portés du do-file sans avoir pu être comparés au fichier livré pour l'alimentation (fichier
absent lors du portage). :func:`totaliser` est vérifiée en lui donnant les dépenses alimentaires du fichier
intermédiaire du run (test de reproduction).

Chaque étape est une fonction marquée ``@variable`` dont les paramètres nomment ce qu'elle lit ; le graphe
(``GRAPHE``) en est dérivé. Grain : une table par section de l'enquête (logement, scolarité, santé, habillement,
transferts versés, communication, transport, hygiène et loisirs, petits articles, équipement, alimentation), puis
les dépenses brutes (fusion), annualisées, corrigées des aberrants, et la consommation (totaux). Les dépenses par
produit restent des colonnes de ces tables (151 colonnes ``exp_*`` sans l'alimentation, 532 avec).
Entrées : les sections de l'ENV (``section_o``, ``section_la``…, ``section_ko``, ``table_alimentation``) et les
tables ``menages`` et ``individus`` de l'étape 1a. Bizarreries du do-file : ``BIZARRERIES.md``.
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
from openfisca_cote_d_ivoire.data.env_2015 import fichier_alimentation, hhid

DAYINW = 7
DAYINHW = DAYINW / 2
DAYINY = 365
DAYINM = DAYINY / 12
DAYINQ = DAYINY / 4
DAYIN2M = 2 * DAYINM
DAYIN3M = 3 * DAYINM
DAYIN6M = 6 * DAYINM
WEEKINM = DAYINM / 7
MANQUANTS = [999999, 9999999, 99999999, 999999999]


def total_menage(t, colonne):
    return total_par(t, "hhid", colonne)


@variable
def logement_menage(section_o):
    """Section O : statut d'occupation, type de logement, eau, éclairage, combustible, déchets (dépenses
    quotidiennes par source, réparties selon la source déclarée)."""
    o = section_o.astype("float64")
    o["hhid"] = hhid(o)
    r = pd.DataFrame({"hhid": o["hhid"]})
    r["hosownship"] = recode(o["o2"], [([1], 1), ([2], 2), ([3, 4], 3), ([6, 7], 4), ([5, 8], 5)])
    r["exp_rent"] = f32(o["o3"].where(o["o3"] != 99999999))
    r["housetyp"] = recode(o["o4"], [([1, 3], 1), ([2], 2), ([4], 3), ([5], 4), ([6], 5), ([7, 8], 6)])
    r["nbrooms"] = o["o8"]
    r["housetyp_house"] = recode(r["housetyp"], [([1], 1), ("else", 0)])
    r["housetyp_flat"] = recode(r["housetyp"], [([2, 4], 1), ("else", 0)])

    def depense(montant, code_manquant, unite):
        unite = f32(unite)  # recode ..., gen() : variable float (30,4166... arrondi en simple précision)
        x = f32(o[montant] / unite)
        x[o[montant] == code_manquant] = np.nan
        o["_x"] = x
        return total_menage(o, "_x")

    u_water = recode(o["o14b"], [([1], 1), ([2], 2), ([3], 3), ([4], DAYINW), ([5], DAYINHW), ([6], DAYINM),
                                 ([7], DAYINQ)])
    exp_water = depense("o14a", 99999999, u_water)
    u_light = recode(o["o16b"], [([1], 7), ([2], DAYINM), ([3], DAYIN2M)])
    exp_light = depense("o16a", 9999999, u_light)
    u_comb = recode(o["o18b"], [([1], 1), ([2], 2), ([3], 3), ([4], DAYINW), ([5], DAYINHW), ([6], DAYINM)])
    exp_comb = depense("o18a", 99999999, u_comb)
    r["exp_waste"] = depense("o22a", 99999999, u_comb)  # sic : divisé par l'unité du combustible
    o15, o12, o17a = o["o15"], o["o12"], o["o17a"]
    r["electricbox"] = (o15 == 1).astype(float)
    r["lightelec"] = o15.isin([1, 2, 3]).astype(float)
    r["lightcie"] = (o15 == 1).astype(float)
    r["exp_light_electricite"] = exp_light.where(r["lightcie"] == 1, 0)
    r["lightgenrtor"] = (o15 == 2).astype(float)
    r["exp_light_petrole"] = exp_light.where(r["lightgenrtor"] == 1, 0)
    r["lightsolarpnl"] = (o15 == 3).astype(float)
    r["lightlamp"] = (o15 == 4).astype(float)
    r["lightother"] = o15.isin([5, 6, 7]).astype(float)
    r["exp_light_huile"] = exp_light.where(o15.isin([4, 6]), 0)
    r["exp_light_autre"] = exp_light.where(~o15.isin([1, 2, 4, 6]), 0)
    r["watertap"] = (o12 == 1).astype(float)
    r["exp_water_publique"] = exp_water.where(o12.isin([1, 2]), 0)
    r["exp_water_autre"] = exp_water.where(~o12.isin([1, 2]), 0)
    r["waterclos"] = recode(o["o23"], [([1], 1), ("nonmiss", 0)])
    for code, nom in [(1, "charbon"), (2, "bois"), (4, "gaz"), (5, "electricite"), (6, "petrole")]:
        r[f"exp_comb_{nom}"] = exp_comb.where(o17a == code)
    r["exp_comb_autre"] = exp_comb.where(~o17a.isin([1, 2, 4, 5, 6]), 0)
    r["combwood"] = recode(o17a, [([1, 2, 3], 1), ("nonmiss", 0)])

    return r


@variable
def logement(logement_menage, menages):
    """Ménages (1a) et logement, loyer imputé aux propriétaires sans loyer déclaré par un modèle hédonique (moindres
    carrés sur le logarithme du loyer des locataires)."""
    m = menages.merge(logement_menage, on="hhid", how="outer", validate="1:1")
    # Loyer hédonique : reg lrent nbrooms electricbox watertap waterclos combwood housetyp_flat urban ib1.nregion
    lrent = log_positif(m["exp_rent"])
    x = m[["nbrooms", "electricbox", "watertap", "waterclos", "combwood", "housetyp_flat", "urban"]].copy()
    for k in (2, 3, 4):
        x[f"nregion_{k}"] = (m["nregion"] == k).astype(float).where(m["nregion"].notna())
    x["_cons"] = 1.0
    complet = x.notna().all(axis=1)
    echantillon = complet & lrent.notna()
    beta, *_ = np.linalg.lstsq(x[echantillon].to_numpy(), lrent[echantillon].to_numpy(), rcond=None)
    lrent_es = pd.Series(np.nan, index=m.index)
    lrent_es[complet] = f32(x[complet].to_numpy() @ beta)
    impute = (m["exp_rent"].isna() | (m["exp_rent"] == 0)) & lrent_es.notna() & (m["hosownship"] == 1)
    m.loc[impute, "exp_rent"] = f32(np.exp(lrent_es[impute]))
    return m


@variable
def scolarite(section_la, individus):
    """Section La : dépenses d'éducation, par individu puis totalisées par ménage."""
    la = section_la.astype("float64")
    la["hhid"] = hhid(la)
    la["pid"] = la["laid"]
    for v in [f"la{k}" for k in range(1, 12)]:
        la.loc[la[v].isin(MANQUANTS), v] = np.nan
    t = individus[["hhid", "pid"]].merge(la, on=["hhid", "pid"], how="outer", validate="1:1")
    t["exp_droit_inscription"] = f32(t["la1"].fillna(0) + t["la2"].fillna(0))
    noms = {"la3": "fournitures", "la4": "uniformes", "la5": "transports", "la6": "nourritures",
            "la7": "soutients", "la8": "activite_peri", "la9": "contributions", "la10": "administrations",
            "la11": "autre"}
    for v, n in noms.items():
        t[f"exp_{n}_scolaires"] = t[v]
    for v in [f"exp_{n}_scolaires" for n in noms.values()] + ["exp_droit_inscription", "exp_droit_inscription"]:
        t[v] = total_menage(t, v)  # exp_droit_inscription deux fois dans la boucle : total du total (sic)
    s = t.groupby("hhid").first()[[f"exp_{n}_scolaires" for n in noms.values()] + ["exp_droit_inscription"]]
    return s.reset_index()


def section_menage(table, renommer, nettoyer, calcul=None):
    """Codes manquants mis à manquant (``nettoyer``), calculs préalables (``calcul``), renommage, total par ménage
    de chaque dépense renommée ; une ligne par ménage."""
    t = table.astype("float64")
    t["hhid"] = hhid(t)
    for v in nettoyer:
        t.loc[t[v].isin(MANQUANTS), v] = np.nan
    if calcul:
        calcul(t)
    t = t.rename(columns=renommer)
    sortie = pd.DataFrame({"hhid": t["hhid"]})
    for v in renommer.values():
        sortie[v] = total_menage(t, v)
    return sortie.groupby("hhid").first().reset_index()


@variable
def equipement(section_ko):
    """Section K : achats de biens durables des 12 derniers mois (k4 si k3 == 1), un poste par bien (``kid``)."""
    k = section_ko.astype("float64")
    k["hhid"] = hhid(k)
    k = k[k["k1"] != 2].copy()
    k["exp_equipement"] = f32((k["k4"] * 1).where(k["k3"] == 1)).fillna(0)
    s = f32(k.groupby(["hhid", "kid"])["exp_equipement"].sum())
    w = s.unstack("kid")
    w.columns = [f"exp_equip_K{int(c)}" for c in w.columns]
    return w.reset_index()


@variable
def sante(section_lb):
    """Section Lb : santé (trimestrielle). Nettoie lb12 mais lit lb13 (sic, voir BIZARRERIES.md)."""
    noms = [(3, "produits_pharma"), (4, "medic_trad"), (5, "consult"), (6, "hopital"), (7, "accompagnant"),
            (8, "trad_practicien"), (9, "autre"), (13, "assurance_mal")]
    return section_menage(section_lb, {f"lb{k}": f"exp_health_{n}" for k, n in noms},
                          ["lb3", "lb4", "lb5", "lb6", "lb7", "lb8", "lb9", "lb12"])


@variable
def habillement(section_lc):
    """Section Lc : habillement (annuel)."""
    noms = ["enfants", "femmes", "hommes", "coutures", "chaussures", "montre", "coiffure", "autre"]
    return section_menage(section_lc, {f"lc{k}": f"exp_cloth_{n}" for k, n in zip(range(2, 10), noms)},
                          [f"lc{k}" for k in range(2, 10)])


@variable
def transferts_verses(section_ld):
    """Section Ld : transferts versés à d'autres ménages (annuel)."""
    renommer = {"ld1": "exp_transf_parents", "ld2": "exp_transf_epouses", "ld3": "exp_transf_alim_parents",
                "ld4": "exp_transf_parents_sante", "ld4b": "exp_transf_parents_education",
                "ld4c": "exp_transf_parents_autre", "ld5": "exp_transf_autre_aide", "ld6": "exp_transf_marriage",
                "ld7": "exp_transf_funerails", "ld8": "exp_transf_association"}
    return section_menage(section_ld, renommer, ["ld1", "ld2", "ld3", "ld4", "ld4b", "ld4c", "ld5", "ld6", "ld7",
                                                 "ld8"])


@variable
def communication(section_le):
    """Section Le : communication (mensuelle ; courrier et autre, trimestriels) ; cartes et abonnements = le2 + le3."""

    def calcul(t):
        t["_le23"] = f32(t["le2"].fillna(0) + t["le3"].fillna(0))

    renommer = {"le1": "exp_comm_cabine", "_le23": "exp_comm_carte_abonnements_tel", "le4": "exp_comm_internet",
                "le5": "exp_comm_tel_autre", "le6": "exp_comm_chaines_tele", "le7": "exp_journaux",
                "le8": "exp_courriers", "le9": "exp_communication_autre"}
    return section_menage(section_le, renommer, [f"le{k}" for k in range(1, 10)], calcul)


@variable
def transport(section_lf):
    """Section Lf : transport (mensuel ; voyages trimestriels ; exceptionnel et assurance annuels)."""
    renommer = {"lf1": "exp_bus_taxi", "lf2": "exp_carburant", "lf3": "exp_entretient_reparation",
                "lf4": "exp_voyage", "lf5": "exp_transport_exceptionnel", "lf6": "exp_assurance_vignette"}
    return section_menage(section_lf, renommer, [f"lf{k}" for k in range(1, 7)])


@variable
def hygiene_loisirs(section_lg):
    """Section Lg (1) : hygiène, loisirs, tabac (hebdomadaire × 30/7), domestique."""

    def calcul(t):
        t["_hygn"] = f32(t["lg1"])
        t["_loisirs"] = f32(t["lg2a"])
        t["_tabac"] = f32(t["lg2b"] * (30 / 7))
        t["_maid"] = f32(t["lg3"])

    renommer = {"_hygn": "exp_hygn", "_loisirs": "exp_loisirs", "_tabac": "exp_tabac", "_maid": "exp_maid"}
    return section_menage(section_lg, renommer, ["lg1", "lg2a", "lg2b", "lg3"], calcul)


@variable
def petits_articles(section_lg):
    """Section Lg (2) : ampoules, piles, torches, machettes, allumettes, parapluies, rasoirs."""
    noms = ["ampoule", "piles", "torche", "machette", "allumette", "parapluie", "rasoire"]

    def calcul(t):
        for k, n in zip(range(4, 11), noms):
            t[f"_{n}"] = f32(t[f"lg{k}"])

    return section_menage(section_lg, {f"_{n}": f"exp_{n}" for n in noms}, [f"lg{k}" for k in range(4, 11)],
                          calcul)


TRIMESTRIELS = ["exp_health_produits_pharma", "exp_health_consult", "exp_health_hopital", "exp_health_accompagnant",
                "exp_health_trad_practicien", "exp_health_autre", "exp_health_assurance_mal",
                "exp_health_medic_trad", "exp_courriers", "exp_communication_autre", "exp_voyage", "exp_maid",
                "exp_ampoule", "exp_piles", "exp_rasoire"]
MENSUELS = ["exp_rent", "exp_comm_cabine", "exp_comm_carte_abonnements_tel", "exp_comm_internet",
            "exp_comm_tel_autre", "exp_comm_chaines_tele", "exp_journaux", "exp_bus_taxi", "exp_carburant",
            "exp_entretient_reparation", "exp_hygn", "exp_loisirs", "exp_tabac"]
QUOTIDIENS = ["exp_light_autre", "exp_water_publique", "exp_water_autre", "exp_comb_charbon", "exp_comb_bois",
              "exp_comb_gaz", "exp_comb_electricite", "exp_comb_petrole", "exp_comb_autre",
              "exp_light_electricite", "exp_light_petrole", "exp_waste", "exp_light_huile"]
PREFIXES_ALIMENTATION = ("exp_food_M", "exp_food_gift_M", "exp_autoconso_M")

# Dépenses non alimentaires de cov_m_conso, dans l'ordre du do-file (les dépenses alimentaires suivent, produit par
# produit) ; l'équipement n'y est pas.
CONSO_HORS_ALIMENTATION = [
    "exp_rent", "exp_water_autre", "exp_light_autre", "exp_comb_autre", "exp_waste", "exp_light_electricite",
    "exp_light_petrole", "exp_light_huile", "exp_water_publique", "exp_comb_charbon", "exp_comb_bois", "exp_comb_gaz",
    "exp_comb_electricite", "exp_comb_petrole", "exp_fournitures_scolaires", "exp_uniformes_scolaires",
    "exp_transports_scolaires", "exp_nourritures_scolaires", "exp_soutients_scolaires", "exp_activite_peri_scolaires",
    "exp_contributions_scolaires", "exp_administrations_scolaires", "exp_autre_scolaires", "exp_droit_inscription",
    "exp_health_assurance_mal", "exp_health_produits_pharma", "exp_health_medic_trad", "exp_health_consult",
    "exp_health_hopital", "exp_health_accompagnant", "exp_health_trad_practicien", "exp_health_autre",
    "exp_cloth_enfants", "exp_cloth_femmes", "exp_cloth_hommes", "exp_cloth_coutures", "exp_cloth_chaussures",
    "exp_cloth_montre", "exp_cloth_coiffure", "exp_cloth_autre", "exp_transf_parents", "exp_transf_epouses",
    "exp_transf_alim_parents", "exp_transf_parents_sante", "exp_transf_parents_education", "exp_transf_parents_autre",
    "exp_transf_autre_aide", "exp_transf_marriage", "exp_transf_funerails", "exp_transf_association",
    "exp_comm_cabine", "exp_comm_carte_abonnements_tel", "exp_comm_internet", "exp_comm_tel_autre",
    "exp_comm_chaines_tele", "exp_journaux", "exp_courriers", "exp_communication_autre", "exp_bus_taxi",
    "exp_carburant", "exp_entretient_reparation", "exp_voyage", "exp_transport_exceptionnel",
    "exp_assurance_vignette", "exp_hygn", "exp_loisirs", "exp_tabac", "exp_maid", "exp_ampoule", "exp_piles",
    "exp_torche", "exp_machette", "exp_allumette", "exp_parapluie", "exp_rasoire",
]
PRODUITS_ALIMENTAIRES_CONSO = range(1, 128)  # exp_food_M1 ... exp_autoconso_M127 dans la liste du do-file

# Le do-file du dossier (15/06/2020) corrige à 4 écarts-types ; le fichier intermédiaire livré (07/05/2020), lu pour
# les produits finaux, l'a été à 3 (constaté : seuil de z pondéré entre 2,87 et 3,15 sur plusieurs postes). On
# reproduit le fichier livré.
SEUIL = 3


def corriger(v, poids, seuil=SEUIL):
    """Bloc final de correction des aberrants : sur le logarithme des valeurs non nulles, les valeurs à ``seuil``
    écarts-types (pondérés) ou plus prennent la médiane pondérée des autres ; zéros et manquants sortent à 0."""
    v = v.where(v != 0)
    ln = log_positif(v)
    if ln.notna().sum() == 0:
        return v.fillna(0)
    moyenne, ecart_type = moyenne_ecart_type_aw(ln, poids)
    niveau = niveaux(ln, moyenne, ecart_type, defaut=0.0)
    base = v.notna() & (niveau < seuil)
    if base.any():
        v = v.copy()
        v[niveau >= seuil] = f32(mediane_aw(v[base], poids[base]))
    return v.fillna(0)


@variable
def depenses_alimentaires(table_alimentation):
    """Dépenses alimentaires quotidiennes par produit (achats, dons reçus, autoconsommation), NON VÉRIFIÉES.

    Une ligne par ménage, colonnes ``exp_food_M<j>``, ``exp_food_gift_M<j>``, ``exp_autoconso_M<j>`` dans l'ordre
    de ``reshape wide`` (produit par produit). Achats : moyenne des estimations annuelles tirées du dernier mois (m5)
    et de la dernière semaine (m4) ; autoconsommation et dons : jours par mois × mois par an × valeur par jour / 365.
    """
    if table_alimentation is None:  # préparation sans alimentation (tests)
        return None
    t = table_alimentation.astype("float64")
    t["hhid"] = hhid(t)
    t = t[t["mid"].notna()].copy()
    t["fooditem"] = t["mid"]
    for v in ["m4", "m5", "m13", "m18"]:
        t.loc[t[v].isin([999999, 9999999, 99999999, 999999999]), v] = np.nan

    def plafonner(x, plafond):
        return f32(x.where(~(x.notna() & (x > plafond)), plafond))

    freqbuy = plafonner(t["m6"], 12)
    gfnbdaypm = plafonner(t["m15"], DAYINM)
    gfnbmonpy = plafonner(t["m16"], 12)
    acnbdaypm = plafonner(t["m10"], DAYINM)
    acnbmonpy = plafonner(t["m11"], 12)
    b3 = f32(t["m5"] * freqbuy / DAYINY)
    b4 = f32(t["m4"] * WEEKINM * freqbuy / DAYINY)
    t["_b5"] = f32(pd.concat([b3, b4], axis=1).mean(axis=1))  # egen rowmean : manquant si les deux manquent
    t["_a3"] = acnbdaypm * acnbmonpy * t["m13"] / DAYINY
    t["_g3"] = gfnbdaypm * gfnbmonpy * t["m18"] / DAYINY
    cles = ["hhid", "fooditem"]
    t["exp_food_M"] = total_par(t, cles, "_b5")
    t["exp_food_gift_M"] = total_par(t, cles, "_g3")
    t["exp_autoconso_M"] = total_par(t, cles, "_a3")
    t = t[cles + ["exp_food_M", "exp_food_gift_M", "exp_autoconso_M"]]
    if t.duplicated(cles).any():  # reshape wide refuse les doublons (ménage, produit)
        raise ValueError("Section M : plusieurs lignes pour un même ménage et un même produit")
    large = t.set_index(cles).unstack("fooditem")
    produits = sorted(large.columns.get_level_values("fooditem").unique())
    colonnes = [(prefixe, j) for j in produits for prefixe in ("exp_food_M", "exp_food_gift_M", "exp_autoconso_M")]
    large = large[colonnes]
    large.columns = [f"{prefixe}{int(j)}" for prefixe, j in colonnes]
    return large.reset_index()


@variable
def depenses_brutes(logement, scolarite, sante, habillement, transferts_verses, communication, transport,
                    hygiene_loisirs, petits_articles, depenses_alimentaires, equipement):
    """Fusion des sections, dans l'ordre du do-file (logement, scolarité, sections L, alimentation, équipement) ;
    montants par la période de chaque question."""
    m = logement.merge(scolarite, on="hhid", how="left", validate="1:1")
    for section in (sante, habillement, transferts_verses, communication, transport, hygiene_loisirs,
                    petits_articles):
        m = m.merge(section, on="hhid", how="outer", validate="1:1")
    if depenses_alimentaires is not None:
        m = m.merge(depenses_alimentaires, on="hhid", how="outer", validate="1:1")
    return m.merge(equipement, on="hhid", how="outer", validate="1:1")


@variable
def depenses_annuelles(depenses_brutes):
    """Dépenses annuelles (× 4, 12 ou 365 selon la période), manquants à 0, rangées dans l'ordre du run."""
    m = depenses_brutes.copy()
    for v in TRIMESTRIELS:
        m[v] = f32(m[v] * 4)
    for v in MENSUELS:
        m[v] = f32(m[v] * 12)
    for v in QUOTIDIENS:
        m[v] = f32(m[v] * 365)
    for v in [c for c in m.columns if c.startswith(PREFIXES_ALIMENTATION)]:
        m[v] = f32(m[v] * 365)
    for v in [c for c in m.columns if c.startswith("exp_")]:
        m[v] = m[v].fillna(0)
    return ordonner(m)


def ordonner(m):
    """Range les dépenses dans l'ordre des variables du run (constaté sur le fichier intermédiaire livré) : celui de
    la liste de ``cov_m_conso``, puis l'alimentation produit par produit, puis l'équipement. ``egen rowtotal(exp_*)``
    somme dans cet ordre, et l'arrondi en ``float`` à chaque pas en dépend."""
    depenses = [c for c in m.columns if c.startswith("exp_")]
    alimentaires = [c for c in depenses if c.startswith(PREFIXES_ALIMENTATION)]
    equipement = sorted((c for c in depenses if c.startswith("exp_equip_K")), key=lambda c: int(c[len("exp_equip_K"):]))
    autres = [c for c in depenses if c not in alimentaires and c not in equipement]
    if sorted(autres) != sorted(CONSO_HORS_ALIMENTATION):
        raise ValueError("Dépenses non alimentaires inattendues : " + str(sorted(set(autres) ^ set(CONSO_HORS_ALIMENTATION))))
    numero = {p: i for i, p in enumerate(PREFIXES_ALIMENTATION)}

    def cle(c):
        prefixe = max((p for p in PREFIXES_ALIMENTATION if c.startswith(p)), key=len)
        return int(c[len(prefixe):]), numero[prefixe]

    alimentaires = sorted(alimentaires, key=cle)
    reste = [c for c in m.columns if not c.startswith("exp_")]
    return m[reste + CONSO_HORS_ALIMENTATION + alimentaires + equipement]


def totaliser(m, seuil=SEUIL):
    """``cov_m_conso_incl_equipement`` (toutes les dépenses, équipement compris) et ``cov_m_conso`` (liste du
    do-file), sommés après la correction des postes puis corrigés à leur tour."""
    m = ordonner(m)
    toutes = [c for c in m.columns if c.startswith("exp_")]
    m["cov_m_conso_incl_equipement"] = rowtotal(*[m[c] for c in toutes])
    alimentaires = [f"{p}{j}" for j in PRODUITS_ALIMENTAIRES_CONSO for p in PREFIXES_ALIMENTATION]
    m["cov_m_conso"] = rowtotal(*[m[c] for c in CONSO_HORS_ALIMENTATION + alimentaires if c in m.columns])
    poids = m["weight"].astype(float)
    for v in ["cov_m_conso", "cov_m_conso_incl_equipement"]:
        m[v] = corriger(m[v], poids, seuil)
    return m


@variable
def depenses_corrigees(depenses_annuelles):
    """Chaque dépense corrigée des aberrants (:func:`corriger`, pondéré par ``weight``)."""
    m = depenses_annuelles.copy()
    poids = m["weight"].astype(float)
    for v in [c for c in m.columns if c.startswith("exp_")]:
        m[v] = corriger(m[v], poids)
    return m


@variable
def consommation(depenses_corrigees):
    """Dépenses corrigées et les deux totaux (``all_consowide_hhdata`` du run) ; exige l'alimentation."""
    return totaliser(depenses_corrigees)


GRAPHE = Graphe(sys.modules[__name__])


def entrees(wb, afd, menages, individus, alimentation=True):
    """Entrées du graphe : sections de l'ENV (WB), alimentation (``None`` sans ``alimentation``), tables
    ``menages`` et ``individus`` de l'étape 1a."""
    wb = Path(wb)
    donnees = {
        "section_o": lire(wb / "Section O.dta"),
        "section_la": lire(wb / "Section La.dta"),
        "section_lb": lire(wb / "Section Lb.dta"),
        "section_lc": lire(wb / "Section Lc.dta"),
        "section_ld": lire(wb / "Section Ld.dta"),
        "section_le": lire(wb / "Section Le.dta"),
        "section_lf": lire(wb / "Section Lf.dta"),
        "section_lg": lire(wb / "Section Lg.dta"),
        "section_ko": lire(wb / "Section K&O.dta", ["hh1", "hh2", "kid", "k1", "k3", "k4"]),
        "table_alimentation": None,
        "menages": menages,
        "individus": individus,
    }
    if alimentation:
        colonnes = ["hh1", "hh2", "mid", "m4", "m5", "m6", "m10", "m11", "m13", "m15", "m16", "m18"]
        donnees["table_alimentation"] = lire(fichier_alimentation(wb, afd), colonnes)
    return donnees


def calculer(wb, afd, menages, individus, alimentation=True, cibles=None, cache=None):
    """Toutes les variables nécessaires aux ``cibles`` (``{nom: valeur}``, intermédiaires comprises)."""
    cibles = cibles or ["consommation" if alimentation else "depenses_corrigees"]
    return GRAPHE.calculer(cibles, entrees(wb, afd, menages, individus, alimentation), cache)


def construire(wb, afd, menages, individus, alimentation=True):
    """Rend la table large des dépenses par ménage (``all_consowide_hhdata`` du run Stata). Sans ``alimentation``
    (réservé aux tests), ni dépenses alimentaires ni totaux (``depenses_corrigees``)."""
    cible = "consommation" if alimentation else "depenses_corrigees"
    return calculer(wb, afd, menages, individus, alimentation, [cible])[cible]
