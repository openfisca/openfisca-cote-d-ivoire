"""Production (lot 1) du fichier ``TaxeIneq_inc_harm_CIV`` depuis l'EHCVM 2018 Côte d'Ivoire.

Tâche A3 du plan ``~/projets/openfisca-ceq-afrique-ouest/docs/notes/plan-ehcvm-taxineq.md``. Reprend la méthode de
:mod:`.ehcvm_2021` (mêmes 39 colonnes, même interprétation des variables) mais lit les tables 2018, dont le
questionnaire diffère par les noms : ``s04_me`` unique (pas ``s04a/b/c``), ``s10_1``/``s10_2`` (pas ``s10a/b``),
``s13a_1``/``s13a_2``/``s13b_1``/``s13b_2`` (pas ``s13_1``/``s13_2``), ``s14_me`` (pas ``s14a/b``), pas de ``s16d``
(``s16a/b/c``), ``s20_me`` unique, ``s07a1``/``s07a2``, ``s08b1``/``s08b2``, pas d'``ehcvm_prix``/``ehcvm_nsu``/
``calorie_conversion``. **Chaque variable a été vérifiée par son libellé** (DDI ``CIV_2018_EHCVM_v03_M.json``,
``labl``/``var_qstn_qstnlit``), pas par analogie de nom avec 2021 — voir le détail par fonction.

Entrée : la collection ``openfisca-data-manager`` ``ehcvm_cote_d_ivoire``, enquête ``ehcvm_cote_d_ivoire_2018``
(parquets). Chemin retrouvé via ``OPENFISCA_COTE_D_IVOIRE_EHCVM_2018`` (surcharge explicite) ou la configuration
standard ``openfisca-survey-manager`` (aucun chemin absolu d'utilisateur en dur, voir
:func:`ehcvm_2021._repertoire_collection`, réutilisée telle quelle).

Unité d'analyse (test démographique, vérifié sur la collection) : contrairement à 2021, ``ehcvm_menage`` et
``ehcvm_welfare`` ont EXACTEMENT le même nombre de ménages (12 992), aucun écart à documenter. ``ehcvm_individu``
(61 116 lignes) est déjà restreint à ces 12 992 ``hhid`` (``hhid = grappe*100 + menage``, vérifié colonne par
colonne). Panel à deux vagues (6 490 ménages vague 1, 6 502 vague 2) comme en 2021, mais sans doublon ni gap :
``(hhid, numind)`` est une clé unique dans ``ehcvm_individu`` (vérifié, 0 doublon). Poids : ``hhweight``
d'``ehcvm_individu`` (même choix que 2021, non tranché contre un oracle 2018).

Consommation (``cov_m_conso``/``cov_i_conso``) : ``ehcvm_welfare:dtot`` (dépense totale annuelle, ``dali + dnal``),
même convention nominale et annuelle que 2021 et l'ENV2015. ``cov_i_conso`` = ``dtot / hhsize``.
``cov_m_conso_incl_equipement`` = ``cov_m_conso`` : ``ehcvm_conso`` 2018 porte aussi des lignes ``modep`` =
``"Valeur usage BD"`` (biens durables) déjà incluses dans ``dtot`` (mêmes 5 modalités de ``modep`` que 2021 :
Achat, Autoconso, Don, Valeur usage BD, Loyer imputee ; vérifié sur la collection), donc même choix que 2021.

Différence notable avec 2021 : ``ehcvm_conso_civ2018`` n'a PAS de colonne ``coicop`` (seulement ``codpr``/
``modep``/``depan``). Les lignes ``modep`` = ``"Autoconso"`` sont toutes des produits alimentaires nommés
explicitement (``codpr`` catégoriel avec des libellés produits comme ``"Riz local type 1"``, ``"Œufs"`` — vérifié :
aucun bien non alimentaire parmi les 42 876 lignes d'autoconsommation), donc pas besoin d'un filtre ``coicop`` pour
restreindre à l'alimentaire comme en 2021 : on prend toutes les lignes ``Autoconso`` sans filtre supplémentaire.

Salaires (``s04_me_civ2018``, module unique, pas de split ``s04a/b/c`` comme 2021) : ``s04q43`` (libellé vérifié :
« Salaire de [NOM] pour cet emploi pour la période de temps considérée »), ``s04q45`` (primes non incluses dans le
salaire) et ``s04q47`` (avantages en nature valorisés) + leurs unités (``s04q43_unite`` etc., catégories
``semaine``/``mois``/``trimestre``/``an``, identiques à 2021), annualisés avec :func:`ehcvm_2021._annualiser` puis
sommés, EMPLOI PRINCIPAL SEULEMENT (même périmètre que 2021 ; l'emploi secondaire ``s04q58``/``60``/``62`` existe
mais n'est pas inclus, comme 2021 qui ignore le second emploi). ``ehcvm_individu`` porte une colonne ``salaire``
précalculée par l'enquête (« Salaire annuel emploi principal ») : VÉRIFIÉ contre notre calcul
(``s04q43+s04q45+s04q47`` annualisés) — corrélation 0,998, 60 458/61 116 valeurs exactement égales (658 écarts non
expliqués, probablement des cas particuliers d'unité ou de second emploi mal classé côté enquête) ; on calcule
nous-mêmes (comme 2021) plutôt que de reprendre ``salaire`` telle quelle, pour garder la même méthode dans les deux
millésimes plutôt que de mélanger une colonne dérivée différemment selon l'année. ``s04q38`` (« cotise-t-il dans le
cadre de cet emploi à une caisse de retraite ») sert de proxy formel/informel, identique à 2021 (OR secteur public/
parapublique/organisme international). Hypothèse NET identique à 2021 (aucune variable brut/net dans le
questionnaire 2018 non plus).

Pensions et revenus du capital (``s05_me_civ2018``) : MÊMES numéros de question que 2021 (``s05q01``-``s05q14``,
libellés vérifiés mot pour mot identiques : retraite, veuvage/orphelinat, invalidité, pension alimentaire, loyers,
mobiliers/financiers, autres), colonne clé individuelle ``s01q00a`` (pas ``membres__id`` comme 2021 — nom de colonne
différent, même rôle : numéro d'individu dans le ménage, vérifié = ``numind``).

Logement (``s11_me_civ2018``) : ``s11q04`` même libellé et mêmes 8 catégories que 2021 (propriétaire avec/sans
titre, copropriétaire avec/sans titre, locataire, logé par l'employeur, logé gratuitement, autre).
``rev_i_loyers_imputes`` : ``ehcvm_conso`` ``modep`` = ``"Loyer imputee"`` (``codpr`` = ``"Loyer maison"``, comme
2021), répartition par tête.

Autoconsommation (``rev_i_autoconsommation``) : ``ehcvm_conso`` ``modep`` = ``"Autoconso"``, SANS filtre coicop
(absent de la table 2018, voir plus haut) — toutes les lignes sont alimentaires de toute façon.

Transferts privés reçus (section 13, RENOMMÉE : ``s13a`` = reçus par le ménage, ``s13b`` = envoyés par le ménage —
vérifié par les libellés : ``s13aq01``-``03`` « 12 derniers mois, le ménage a-t-il REÇU de l'argent... », ``s13bq18``
-``20`` « ...a-t-il ENVOYÉ de l'argent... » ; attention, inversion de lettre par rapport à l'intuition du nom
``s13a``/``s13b`` 2021 qui distinguait filtre/montants, ici ``a``/``b`` distinguent reçu/envoyé). On ne construit
QUE les transferts reçus (``s13a_2_me_civ2018``, une ligne par versement) : ``s13aq06`` = bénéficiaire sélectionné
dans le ménage (numéro d'individu, vérifié : valeurs 1-20, cohérent avec un numéro de membre), ``s13aq17a`` =
montant versé à chaque fois, ``s13aq17b`` = fréquence des versements (catégories identiques à 2021 : Mois,
Trimestre, Semestre, Année, Irrégulier). Même table de conversion fréquence -> nombre de versements par an que 2021
(:data:`ehcvm_2021.FREQUENCE_PAR_AN`, ``Irrégulier`` -> 1, même convention documentée dans :mod:`.ehcvm_2021`).
``s13aq06`` est renseigné sur les 7 172/7 172 lignes de ``s13a_2`` (meilleur taux d'appariement qu'en 2021, où 53
lignes sur 5 758 étaient orphelines) : toutes les lignes sont retenues après appariement à ``ehcvm_individu``.

Indépendants (``s10_2_me_civ2018``, PAS de division ``s10b`` : une seule table « module entreprise », 6 664 lignes
pour 12 992 ménages — comparable à 2021) : MÊMES numéros de question que 2021 pour le chiffre d'affaires/charges du
dernier mois (``s10q46``-``s10q54``), la patente (``s10q55``), les autres impôts (``s10q56``), le statut d'activité
(``s10q58``), le nombre de mois d'activité (``s10q59``), le NIF/RC (``s10q30``/``s10q31``) et le propriétaire
(``s10q15__0``) — libellés vérifiés identiques mot pour mot à 2021. Même règle de plafond des déficits à
``-2 × dtot`` du ménage propriétaire que 2021 (:func:`ehcvm_2021.independants`, voir sa docstring pour la
justification), appliquée ici sans modification de la règle elle-même.

Agricoles (A3 lot 2, 22/12/2026) : ``rev_i_agricoles`` = cultures (``s16c`` récolte/vente 22 223 lignes +
``s16b`` intrants/charges 11 259 lignes, PAS de ``s16d`` comme 2021 : voir :func:`cultures`) + élevage (``s17``,
MEMES numéros de question que 2021, voir :func:`elevage`) + pêche (``s18_1``-``s18_4``, structure différente de
2021 — pas de ``s18_5``, propriétaire proxy faute de question dédiée, voir :func:`peche`). Même plafond [−2, 10]
× dtot que les indépendants et les transferts (:func:`ehcvm_2021.borner_par_conso`), appliqué ICI au montant déjà
attribué par individu plutôt qu'à la marge du ménage (:func:`ehcvm_2021._marge_attribuee` est PARTAGÉE avec 2021
et ne doit pas changer son résultat). Totaux pondérés 2018 : cultures 959,5 Md, élevage 10,6 Md, pêche 23,9 Md
(2021 : 1 310,3 / 32,3 / 10,0 Md) — pas d'agrégat externe de revenu agricole trouvé pour recoupement, comme 2021.

Transferts publics (23/12/2026) : ``rev_i_transferts_publics`` = barèmes 2018 × bénéficiaires déclarés de s15 (PFSP,
HIMO ; :func:`transferts_publics`), 2,70 Md pondérés, sans calage (barèmes de rang 3, voir
:func:`baremes_transferts_publics_2018`) ; bénéficiaires déclarés par programme : :func:`beneficiaires_transferts_
publics` (9 341 lignes « Oui » dont 7 101 moustiquaires).

Colonnes volontairement à NaN : ``cov_i_categorie_CGU``, ``cov_i_secteur_calage``, ``cov_i_secteur_activite`` (mêmes raisons que 2021).

Nomenclatures catégorielles (``cov_m_region``, ``cov_i_sexe``...) : codes par rang d'apparition dans la collection
2018, PAS harmonisés avec 2021 ni avec l'ENV2015 (même limite que 2021, non traitée dans ce lot). ``region`` a une
casse mixte dans la collection 2018 (ex. ``"AUTONOME D'ABIDJAN"`` vs ``"poro"``, vérifié : résidu de l'encodage
source, pas corrigé ici, n'affecte que le code numérique attribué, pas la validité du rattachement).
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .ehcvm_2021 import (
    CollectionAbsente,
    COLONNES_INC,
    DURABLES,
    FREQUENCE_PAR_AN,
    SOURCES_ACHATS_DURABLES,
    UNITES_PAR_AN,  # noqa: F401 (réexporté pour compatibilité éventuelle)
    _annualiser,
    _code_categorie,
    _compter,
    _marge_attribuee,
    _repertoire_collection,
    borner_par_conso,
    imputer_transferts_publics,
    table,
)

LOG = logging.getLogger(__name__)

FICHIER_CORRESPONDANCE_2018 = "correspondance_ehcvm2018_env2015.csv"

NOM_ENQUETE = "ehcvm_cote_d_ivoire_2018"
VARIABLE_ENVIRONNEMENT = "OPENFISCA_COTE_D_IVOIRE_EHCVM_2018"


def repertoire_collection():
    """Dossier des parquets de l'enquête 2018, ou ``None`` si introuvable (voir docstring du module)."""
    return _repertoire_collection(NOM_ENQUETE, VARIABLE_ENVIRONNEMENT)


def verifier():
    """Arrête avec un message explicite si la collection 2018 est introuvable."""
    dossier = repertoire_collection()
    if dossier is None:
        raise CollectionAbsente(
            "Collection EHCVM Côte d'Ivoire 2018 introuvable : définissez "
            f"{VARIABLE_ENVIRONNEMENT} (dossier des parquets) ou configurez "
            "~/.config/openfisca-survey-manager/config.ini ([collections] ehcvm_cote_d_ivoire = ...)."
        )
    return dossier


def demographie(dossier):
    """Identifiants, poids, démographie, école, secteur (voir docstring du module).

    Pas d'écart ``ehcvm_menage``/``ehcvm_welfare`` en 2018 (12 992 des deux côtés) : simple merge ``inner`` par
    sécurité (équivalent à un ``left`` ici), même structure de sortie que :func:`ehcvm_2021.demographie`.
    """
    ind = table(dossier, "ehcvm_individu_civ2018",
                ["hhid", "grappe", "menage", "vague", "numind", "hhweight", "age", "sexe", "lien", "mstat",
                 "region", "milieu", "csp", "sectins", "activ7j"])
    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "hhsize", "dtot"])
    base = ind.merge(wel, on="hhid", how="inner", validate="m:1")

    s01 = table(dossier, "s01_me_civ2018", ["grappe", "menage", "vague", "s01q00a", "s01q22", "s01q23",
                                             "s01q29", "s01q30"]).rename(columns={"s01q00a": "numind"})
    s02 = table(dossier, "s02_me_civ2018", ["grappe", "menage", "vague", "s01q00a", "s02q09", "s02q16"]) \
        .rename(columns={"s01q00a": "numind"})
    s04 = table(dossier, "s04_me_civ2018",
                ["grappe", "menage", "vague", "s01q00a", "s04q38", "s04q43", "s04q43_unite", "s04q45",
                 "s04q45_unite", "s04q47", "s04q47_unite"]).rename(columns={"s01q00a": "numind"})
    modules = s01.merge(s02, on=["grappe", "menage", "vague", "numind"], how="outer", validate="1:1")
    modules = modules.merge(s04, on=["grappe", "menage", "vague", "numind"], how="outer", validate="1:1")
    base = base.merge(modules, on=["grappe", "menage", "vague", "numind"], how="left", validate="1:1")

    out = pd.DataFrame(index=base.index)
    out["hhid"] = base["hhid"]
    out["grappe"] = base["grappe"]
    out["menage"] = base["menage"]
    out["vague"] = base["vague"]
    out["numind"] = base["numind"]
    out["hh_id"] = base["hhid"].astype("int64").astype(str)
    out["pers_id"] = out["hh_id"] + base["numind"].astype("int64").astype(str).str.zfill(2)
    out["pond_i"] = base["hhweight"].astype("float64")
    out["cov_m_taille"] = base["hhsize"].astype("float64")
    out["cov_m_region"] = _code_categorie(base["region"])
    out["cov_m_urbain_rural"] = _code_categorie(base["milieu"])
    out["cov_i_age"] = base["age"].astype("float64")
    out["cov_i_sexe"] = _code_categorie(base["sexe"])
    out["cov_i_lien_cm"] = _code_categorie(base["lien"])
    out["cov_i_statut_matrimonial"] = _code_categorie(base["mstat"])
    out["cov_i_cadre"] = _code_categorie(base["csp"])

    pere_present = base["s01q22"] == "Oui"
    mere_present = base["s01q29"] == "Oui"
    out["cov_i_no_pere"] = base["s01q23"].where(pere_present)
    out["cov_i_no_mere"] = base["s01q30"].where(mere_present)
    out["cov_i_classe_frequente"] = _code_categorie(base["s02q16"])
    out["cov_i_type_ecole"] = np.where(
        base["s02q09"].isna(), np.nan, np.where(base["s02q09"] == "Gouvernement", 1.0, 0.0)
    )

    public = base["sectins"].isin(
        ["Etat/Collectivités locales", "Entreprise publique/ parapublique", "Organisme international /Ambassade"]
    )
    out["cov_i_secteur_publique_prive"] = np.where(base["sectins"].isna(), np.nan, np.where(public, 1.0, 0.0))
    cotise = base["s04q38"] == "Oui"
    formel = public | cotise.fillna(False)
    a_un_emploi = base["sectins"].notna()
    out["cov_i_secteur_formel_informel"] = np.where(a_un_emploi, np.where(formel, 1.0, 0.0), np.nan)

    activ7j = base["activ7j"]
    hors_champ = activ7j.isna() | (activ7j == "Moins de 5 ans")
    out["cov_i_chomage"] = np.where(hors_champ, np.nan,
                                     np.where(activ7j.isin(["Chomeur", "TF cherchant emploi"]), 1.0, 0.0))
    out["cov_i_inactif"] = np.where(hors_champ, np.nan,
                                     np.where(activ7j.isin(["Inactif", "TF ne cherchant pas"]), 1.0, 0.0))
    # Libellé 2018 « TF ne cherchant pas » (2021 : « TF cherchant pas ») ; corrigé le 23/12/2026 (5 383 individus
    # auparavant classés 0).

    for colonne in ["cov_i_categorie_CGU", "cov_i_secteur_calage", "cov_i_secteur_activite"]:
        out[colonne] = np.nan

    out["_salaire_total"] = _annualiser(base["s04q43"], base["s04q43_unite"]) \
        + _annualiser(base["s04q45"], base["s04q45_unite"]) \
        + _annualiser(base["s04q47"], base["s04q47_unite"])
    out["_salaire_formel"] = formel
    out["_a_un_salaire"] = base["s04q43"].notna()
    return out


def consommation(dossier, demo):
    """``cov_m_conso``/``cov_i_conso`` depuis ``ehcvm_welfare:dtot`` 2018 (voir docstring du module)."""
    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "hhsize", "dtot"])
    m = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    cov_m_conso = m["dtot"].astype("float64")
    cov_i_conso = cov_m_conso / m["hhsize"].astype("float64")
    return cov_m_conso, cov_i_conso


def _agreger_conso_par_menage(dossier, modep):
    """Comme :func:`ehcvm_2021._agreger_conso_par_menage`, sans filtre ``coicop`` (colonne absente de la table
    2018 ; voir docstring du module — les lignes ``Autoconso`` sont déjà toutes alimentaires)."""
    c = table(dossier, "ehcvm_conso_civ2018", ["hhid", "modep", "depan"])
    c = c[c["modep"].astype("string") == modep]
    return c.groupby("hhid")["depan"].sum()


def logement(dossier, demo):
    """``cov_m_proprietaire`` et ``rev_i_loyers_imputes`` depuis s11 (voir docstring du module ; même logique que
    :func:`ehcvm_2021.logement`, table 2018)."""
    s11 = table(dossier, "s11_me_civ2018", ["grappe", "menage", "vague", "s11q04"])
    s11["hhid"] = s11["grappe"].astype("int64") * 100 + s11["menage"].astype("int64")
    proprietaire = s11["s11q04"].astype("string").isin(
        ["Propriétaire avec titre ou acte de propriété", "Propriétaire sans titre ou acte de propriété",
         "Copropriétaire avec titre ou acte", "Copropriétaire sans titre ni acte"]
    )
    occupation = s11[["hhid"]].copy()
    occupation["cov_m_proprietaire"] = np.where(s11["s11q04"].isna(), np.nan, np.where(proprietaire, 1.0, 0.0))

    loyer_impute_menage = _agreger_conso_par_menage(dossier, "Loyer imputee")

    m = demo[["hhid"]].merge(occupation, on="hhid", how="left", validate="m:1")
    cov_m_proprietaire = m["cov_m_proprietaire"].to_numpy()

    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "hhsize"])
    mw = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    loyer_total = mw["hhid"].map(loyer_impute_menage).fillna(0.0)
    rev_i_loyers_imputes = (loyer_total / mw["hhsize"].astype("float64")).to_numpy()
    return cov_m_proprietaire, rev_i_loyers_imputes


def autoconsommation(dossier, demo):
    """``rev_i_autoconsommation`` depuis ``ehcvm_conso`` (``modep`` = ``"Autoconso"``, voir docstring du module :
    sans filtre coicop, absent de la table 2018, toutes les lignes sont alimentaires)."""
    auto_menage = _agreger_conso_par_menage(dossier, "Autoconso")
    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "hhsize"])
    mw = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    total = mw["hhid"].map(auto_menage).fillna(0.0)
    return (total / mw["hhsize"].astype("float64")).to_numpy()


def transferts_prives_recus(dossier, demo):
    """``rev_i_autres_transferts`` depuis ``s13a_2`` (versements REÇUS, voir docstring du module).

    Rend ``(montants alignés sur demo, lignes à bénéficiaire renseigné, lignes non appariées à un individu du
    périmètre)``.
    """
    s13 = table(dossier, "s13a_2_me_civ2018", ["grappe", "menage", "vague", "s13aq06", "s13aq17a", "s13aq17b"])
    s13 = s13.dropna(subset=["s13aq06"]).copy()
    s13["numind"] = s13["s13aq06"].astype("int64")
    facteur = s13["s13aq17b"].astype("string").map(FREQUENCE_PAR_AN)
    s13["montant_annuel"] = s13["s13aq17a"].astype("float64").fillna(0.0) * facteur.fillna(1.0)
    wel = table(dossier, "ehcvm_welfare_civ2018", ["grappe", "menage", "vague", "dtot"])
    dtot = s13[["grappe", "menage", "vague"]].merge(wel, on=["grappe", "menage", "vague"], how="left")["dtot"]
    s13["montant_annuel"] = borner_par_conso(s13["montant_annuel"].to_numpy(), dtot.astype("float64").to_numpy(),
                                             "transferts_prives_2018", plancher=False)

    cles = demo[["grappe", "menage", "vague", "numind"]].drop_duplicates()
    apparies = s13.merge(cles.assign(_ok=1), on=["grappe", "menage", "vague", "numind"], how="left")
    non_apparies = int(apparies["_ok"].isna().sum())

    agg = (
        apparies[apparies["_ok"] == 1]
        .groupby(["grappe", "menage", "vague", "numind"])["montant_annuel"]
        .sum()
        .reset_index()
    )
    jointure = demo[["grappe", "menage", "vague", "numind"]].merge(
        agg, on=["grappe", "menage", "vague", "numind"], how="left", validate="1:1"
    )
    rev_i_autres_transferts = jointure["montant_annuel"].fillna(0.0).to_numpy()
    return rev_i_autres_transferts, len(s13), non_apparies


def independants(dossier, demo):
    """``rev_i_independants_taxe``/``rev_i_independants_Ntaxe`` depuis ``s10_2`` (voir docstring du module, mêmes
    numéros de question et mêmes bornes [−2, 10] × dtot que :func:`ehcvm_2021.independants`, :func:`ehcvm_2021.borner_par_conso`)."""
    b = table(dossier, "s10_2_me_civ2018",
              ["grappe", "menage", "vague", "s10q15__0", "s10q46", "s10q47", "s10q48", "s10q49", "s10q50",
               "s10q51", "s10q52", "s10q53", "s10q54", "s10q55", "s10q56", "s10q58", "s10q59", "s10q30", "s10q31"])
    wel = table(dossier, "ehcvm_welfare_civ2018", ["grappe", "menage", "vague", "dtot"])

    def z(colonne):
        return b[colonne].astype("float64").fillna(0.0)

    revenu_mensuel = z("s10q46") + z("s10q48") + z("s10q50") \
        - z("s10q47") - z("s10q49") - z("s10q51") - z("s10q52") - z("s10q53") - z("s10q54")
    actif = b["s10q58"] == "Oui"
    nb_mois = b["s10q59"].astype("float64")
    nb_mois = nb_mois.where(nb_mois.notna(), np.where(actif, 12.0, 0.0))
    net_annuel = revenu_mensuel * nb_mois - z("s10q55") - z("s10q56")

    dtot = b[["grappe", "menage", "vague"]].merge(wel, on=["grappe", "menage", "vague"], how="left")["dtot"]
    net_annuel = borner_par_conso(net_annuel.to_numpy(), dtot.astype("float64").to_numpy(), "independants_2018")

    taxe = (b["s10q30"] == "Oui") | (b["s10q31"] == "Oui") | (z("s10q55") > 0)

    b = b.copy()
    b["numind"] = b["s10q15__0"]
    b["net_taxe"] = np.where(taxe, net_annuel, 0.0)
    b["net_ntaxe"] = np.where(taxe, 0.0, net_annuel)
    avec_proprietaire = b.dropna(subset=["numind"]).copy()
    avec_proprietaire["numind"] = avec_proprietaire["numind"].astype("int64")
    non_apparies = int(b["numind"].isna().sum())

    cles = demo[["grappe", "menage", "vague", "numind"]].drop_duplicates()
    jointes = avec_proprietaire.merge(cles.assign(_ok=1), on=["grappe", "menage", "vague", "numind"], how="left")
    non_apparies += int(jointes["_ok"].isna().sum())

    agg = (
        jointes[jointes["_ok"] == 1]
        .groupby(["grappe", "menage", "vague", "numind"])[["net_taxe", "net_ntaxe"]]
        .sum()
        .reset_index()
    )
    jointure = demo[["grappe", "menage", "vague", "numind"]].merge(
        agg, on=["grappe", "menage", "vague", "numind"], how="left", validate="1:1"
    )
    rev_i_independants_taxe = jointure["net_taxe"].fillna(0.0).to_numpy()
    rev_i_independants_Ntaxe = jointure["net_ntaxe"].fillna(0.0).to_numpy()
    return rev_i_independants_taxe, rev_i_independants_Ntaxe, len(b), non_apparies


def _dtot_par_individu(dossier, demo):
    """``dtot`` du ménage aligné sur l'ordre des lignes de ``demo`` (un dtot répété par membre)."""
    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "dtot"])
    return demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")["dtot"].astype("float64").to_numpy()


def cultures(dossier, demo):
    """``rev_i_agricoles`` (volet cultures, 2018) : ventes moins charges, voir :func:`ehcvm_2021._marge_attribuee`.

    Plafond [−2, 10] × dtot (22/12/2026, même règle que les indépendants, voir :func:`ehcvm_2021.borner_par_conso`) :
    appliqué ICI au montant déjà ATTRIBUÉ par individu (pas à la marge du ménage avant répartition, car
    :func:`ehcvm_2021._marge_attribuee` est PARTAGÉE avec 2021 et ne doit pas changer son résultat — consigne du
    22/12/2026 : les chiffres 2021 ne bougent pas). Interprétation : « ligne » = la part individuelle reçue, pas la
    ligne brute du module source. Pas de s16d comme en 2021 : ventes et stock sont regroupes dans un seul module
    s16c (22223 lignes), vente realisee s16cq17 (montant tire de la vente, deja monetaire), proprietaire s16cq18
    (meme libelle que s16dq07 en 2021, renseigne sur 9379/9379 lignes a vente positive). Charges : s16b (11259
    lignes, meme table et memes numeros de question qu'en 2021), s16bq09c, agregee au menage."""
    ids = ["grappe", "menage", "vague"]
    c = table(dossier, "s16c_me_civ2018", ids + ["s16cq17", "s16cq18"])
    b = table(dossier, "s16b_me_civ2018", ids + ["s16bq09c"])
    vente = c["s16cq17"].astype("float64").fillna(0.0)
    vente.index = pd.MultiIndex.from_frame(c[ids])
    numind = c["s16cq18"].to_numpy()
    charges_menage = (
        b["s16bq09c"].astype("float64").fillna(0.0).groupby([b["grappe"], b["menage"], b["vague"]]).sum()
    )
    montants, n_avec_vente, n_sans_vente = _marge_attribuee(ids, [(vente, numind)], charges_menage, demo)
    montants = borner_par_conso(montants, _dtot_par_individu(dossier, demo), "cultures_2018")
    return montants, n_avec_vente, n_sans_vente


def elevage(dossier, demo):
    """``rev_i_agricoles`` (volet élevage, 2018) : même table ``s17`` et MEMES numéros de question que
    :func:`ehcvm_2021.elevage` (libellés DDI vérifiés identiques mot pour mot : ``s17q13``/``14``/``15__0``
    vente d'animaux sur pied, ``s17q21``/``22__0`` viande après abattage, ``s17q26``/``27__0`` peaux,
    ``s17q35``/``30``/``36__0`` lait, ``s17q46``/``43``/``47__0`` œufs ; charges ``s17q09`` achat d'animaux,
    ``s17q24a`` charges espèces viande (``s17q24b``, en nature, EXCLUE comme 2021), aliments ``s17q51``×``s17q50``,
    eau ``s17q55``×``s17q54``, vaccination ``s17q57``, déparasitage ``s17q59``, soins ``s17q61``). Même règle
    d'attribution (:func:`ehcvm_2021._marge_attribuee`), seul le nom de la table source change (``s17_me_civ2018``).
    """
    ids = ["grappe", "menage", "vague"]
    cols = ["s17q13", "s17q14", "s17q15__0", "s17q21", "s17q22__0", "s17q24a", "s17q26", "s17q27__0",
            "s17q30", "s17q35", "s17q36__0", "s17q43", "s17q46", "s17q47__0", "s17q09",
            "s17q50", "s17q51", "s17q54", "s17q55", "s17q57", "s17q59", "s17q61"]
    s17 = table(dossier, "s17_me_civ2018", ids + cols)
    idx = pd.MultiIndex.from_frame(s17[ids])

    def z(colonne):
        return s17[colonne].astype("float64").fillna(0.0)

    ventes_items = []
    for vente, owner in [
        (z("s17q13") - z("s17q14"), s17["s17q15__0"]),
        (z("s17q21"), s17["s17q22__0"]),
        (z("s17q26"), s17["s17q27__0"]),
        (z("s17q35") * z("s17q30") * 30.0, s17["s17q36__0"]),
        (z("s17q46") * z("s17q43"), s17["s17q47__0"]),
    ]:
        vente = vente.copy()
        vente.index = idx
        ventes_items.append((vente, owner.to_numpy()))

    charges_menage = (
        (z("s17q09") + z("s17q24a") + z("s17q51") * z("s17q50") + z("s17q55") * z("s17q54")
         + z("s17q57") + z("s17q59") + z("s17q61"))
        .groupby([s17["grappe"], s17["menage"], s17["vague"]]).sum()
    )
    montants, n_avec_vente, n_sans_vente = _marge_attribuee(ids, ventes_items, charges_menage, demo)
    montants = borner_par_conso(montants, _dtot_par_individu(dossier, demo), "elevage_2018")
    return montants, n_avec_vente, n_sans_vente


def peche(dossier, demo):
    """``rev_i_agricoles`` (volet pêche, 2018) : structure DIFFÉRENTE de 2021 (pas de ``s18_5``, charges et
    ventes regroupées par saison), libellés DDI vérifiés :

    - ``s18_1`` (roster, 12 992 lignes ménage, 241 avec une activité de pêche renseignée) : ``s18q09``/``s18q10``
      (« 12 derniers mois, ouvriers engagés » / « combien avez-vous payé ces ouvriers ? », déjà annuel) et
      ``s18q11`` (« combien avez-vous dépensé en glace ? », 12 derniers mois, déjà annuel) : charges monétaires
      SANS équivalent carburant/entretien (questions absentes du questionnaire 2018, contrairement à 2021).
      Flags mensuels ``s18q06_1__1``-``12`` (saison haute) / ``s18q06_2__1``-``12`` (saison basse) : comptage des
      mois par ménage, utilisé pour annualiser les ventes moyennes mensuelles ci-dessous. ``s18q02__0`` (« Qui
      sont les pêcheurs principaux du ménage ? », premier nom cité) sert de PROPRIÉTAIRE proxy pour toutes les
      ventes du ménage : AUCUNE question « qui contrôle le revenu » par vente n'existe dans ce module
      (contrairement à s16c/s17), donc attribution au premier pêcheur cité (limite documentée, non vérifiable
      autrement).
    - ``s18_2`` (licences, 31 lignes) : ``s18q08`` (« pour chaque licence, combien coûtent ces permis ? »), lu tel
      quel comme 2021 (même numéro de question), agrégé au ménage.
    - ``s18_3`` (saison haute, 383 lignes, une par espèce) : ``s18q17`` (« en moyenne, combien avez-vous reçu de
      la vente de [ESPÈCES] dans un mois ? ») × nombre de mois de saison haute du ménage (somme des flags
      ``s18q06_1``).
    - ``s18_4`` (saison basse, 250 lignes) : ``s18q23`` (même libellé, saison basse) × nombre de mois de saison
      basse (somme des flags ``s18q06_2``).

    Secteur marginal, comme 2021 (pêche 10,0 Md en 2021 pour 88 vendeurs).
    """
    ids = ["grappe", "menage", "vague"]
    mois_hautes = [f"s18q06_1__{i}" for i in range(1, 13)]
    mois_basses = [f"s18q06_2__{i}" for i in range(1, 13)]
    s18_1 = table(dossier, "s18_1_me_civ2018", ids + ["s18q09", "s18q10", "s18q11", "s18q02__0"] + mois_hautes + mois_basses)
    s18_2 = table(dossier, "s18_2_me_civ2018", ids + ["s18q08"])
    s18_3 = table(dossier, "s18_3_me_civ2018", ids + ["s18q17"])
    s18_4 = table(dossier, "s18_4_me_civ2018", ids + ["s18q23"])

    def z(t, colonne):
        return t[colonne].astype("float64").fillna(0.0)

    nb_mois_haute = s18_1[mois_hautes].apply(lambda col: (col == "Oui").astype("float64")).sum(axis=1)
    nb_mois_basse = s18_1[mois_basses].apply(lambda col: (col == "Oui").astype("float64")).sum(axis=1)
    charges1 = z(s18_1, "s18q10") + z(s18_1, "s18q11")
    charges1.index = pd.MultiIndex.from_frame(s18_1[ids])
    licences = z(s18_2, "s18q08").groupby([s18_2["grappe"], s18_2["menage"], s18_2["vague"]]).sum()
    charges_menage = charges1.groupby(level=[0, 1, 2]).sum().add(licences, fill_value=0.0)

    nb_mois_haute_idx = nb_mois_haute.copy()
    nb_mois_haute_idx.index = pd.MultiIndex.from_frame(s18_1[ids])
    nb_mois_basse_idx = nb_mois_basse.copy()
    nb_mois_basse_idx.index = pd.MultiIndex.from_frame(s18_1[ids])

    idx3 = pd.MultiIndex.from_frame(s18_3[ids])
    vente_haute = z(s18_3, "s18q17") * nb_mois_haute_idx.reindex(idx3).fillna(0.0).to_numpy()
    vente_haute.index = idx3
    owner_haute = s18_1.set_index(pd.MultiIndex.from_frame(s18_1[ids]))["s18q02__0"].reindex(idx3).to_numpy()

    idx4 = pd.MultiIndex.from_frame(s18_4[ids])
    vente_basse = z(s18_4, "s18q23") * nb_mois_basse_idx.reindex(idx4).fillna(0.0).to_numpy()
    vente_basse.index = idx4
    owner_basse = s18_1.set_index(pd.MultiIndex.from_frame(s18_1[ids]))["s18q02__0"].reindex(idx4).to_numpy()

    ventes_items = [(vente_haute, owner_haute), (vente_basse, owner_basse)]
    montants, n_avec_vente, n_sans_vente = _marge_attribuee(ids, ventes_items, charges_menage, demo)
    montants = borner_par_conso(montants, _dtot_par_individu(dossier, demo), "peche_2018")
    return montants, n_avec_vente, n_sans_vente


def agricoles(dossier, demo):
    """``rev_i_agricoles`` : somme cultures (``s16a/b/c``, voir :func:`cultures`) + élevage (``s17``, voir
    :func:`elevage`) + pêche (``s18``, voir :func:`peche`), même structure de retour que
    :func:`ehcvm_2021.agricoles`."""
    m_cultures, n_avec, n_sans = cultures(dossier, demo)
    m_elevage, _, _ = elevage(dossier, demo)
    m_peche, _, _ = peche(dossier, demo)
    return m_cultures + m_elevage + m_peche, n_avec, n_sans


# Section 15 (programmes de protection sociale), 2018. Questions RENUMÉROTÉES par rapport à 2021 (libellés DDI
# ``CIV_2018_EHCVM_v03_M.json`` vérifiés) : s15q02 bénéficié (2021 : s15q05), s15q03 ménage/individu (s15q07),
# s15q04__0-3 bénéficiaires listés (s15q08__0-3), s15q05 nombre de réceptions (s15q09), s15q06a/b durée et unité
# « Mois »/« Jours » (s15q10a/b, « Jour » en 2021). 10 programmes, sans code COVID : les codes 1-9 ont le même
# libellé qu'en 2021, le code 10 (moustiquaire) est le code 11 de 2021.
LIBELLES_S15_2018 = {  # code 2018 -> (début du libellé dans la collection, code 2021 de même libellé)
    1: ("Don de céréales", 1), 2: ("Don de farines", 2), 3: ("Don de nourriture pour les élèves", 3),
    4: ("Nourriture contre travail", 4), 5: ("Supplément alimentaire", 5),
    6: ("Travaux publics à haute intensité", 6), 7: ("Transferts en cash", 7),
    8: ("Programme de prise en charge des femmes", 8), 9: ("Soins gratuits pour les enfants", 9),
    10: ("Don de moustiquaire", 11),
}


def _s15_beneficiaires(dossier, demo):
    """Lignes s15 2018 « bénéficié au cours des 12 derniers mois » (``s15q02`` = Oui) du périmètre, avec le code
    2018 et le code 2021 de même libellé (:data:`LIBELLES_S15_2018`, contrôlé sur les modalités)."""
    colonnes_ind = [f"s15q04__{i}" for i in range(4)]
    s15 = table(dossier, "s15_me_civ2018",
                ["grappe", "menage", "vague", "s15q01", "s15q02", "s15q03", *colonnes_ind, "s15q05", "s15q06a",
                 "s15q06b"])
    categories = list(s15["s15q01"].cat.categories)
    if len(categories) != len(LIBELLES_S15_2018):
        raise ValueError(f"s15q01 : {len(categories)} modalités, {len(LIBELLES_S15_2018)} attendues")
    for code, (debut, _) in LIBELLES_S15_2018.items():
        if not str(categories[code - 1]).startswith(debut):
            raise ValueError(f"s15q01 : la modalité {code} est « {categories[code - 1]} », attendu « {debut}… »")
    s15["code"] = s15["s15q01"].cat.codes.astype("int64") + 1
    s15["code_2021"] = s15["code"].map({k: v[1] for k, v in LIBELLES_S15_2018.items()})
    s15 = s15[s15["s15q02"] == "Oui"]
    menages = demo[["grappe", "menage", "vague"]].drop_duplicates()
    return s15.merge(menages, on=["grappe", "menage", "vague"], how="inner")


def beneficiaires_transferts_publics(dossier, demo):
    """Bénéficiaires DÉCLARÉS par programme s15 en 2018 (décompte, sans montant ; montants imputés :
    :func:`transferts_publics`).

    Une ligne par code 2018 : ``code_2021`` (même libellé), ``programme`` (libellé de la collection), ``lignes``
    (ménages déclarants, non pondéré), ``menages_ponderes`` (``pond_i`` du ménage), ``niveau_individu`` (lignes
    déclarées au niveau individuel), ``individus_listes_ponderes`` (bénéficiaires listés dans ``s15q04__0-3``,
    présents dans le périmètre, pondérés), ``individus_hors_perimetre`` (numéros listés absents d'``ehcvm_individu``,
    non pondéré), ``receptions_mediane`` (``s15q05``) et ``duree_mois_mediane`` (``s15q06a``, jours / 30).
    """
    cle = ["grappe", "menage", "vague"]
    s15 = _s15_beneficiaires(dossier, demo)
    poids = demo[cle + ["pond_i"]].drop_duplicates(cle)
    s15 = s15.merge(poids, on=cle, how="left", validate="m:1")
    duree = s15["s15q06a"].astype("float64")
    s15["duree_mois"] = np.where(s15["s15q06b"].astype("string") == "Jours", duree / 30.0, duree)

    listes = s15.melt(id_vars=cle + ["code", "pond_i", "s15q03"], value_vars=[f"s15q04__{i}" for i in range(4)],
                      value_name="numind").dropna(subset=["numind"])
    listes = listes[listes["s15q03"] == "Individu"]
    individus = demo[cle + ["numind"]].assign(_ok=1)
    individus["numind"] = individus["numind"].astype("float64")
    listes = listes.merge(individus, on=cle + ["numind"], how="left", validate="m:1")
    dans = listes["_ok"].notna()

    out = s15.groupby("code").agg(
        code_2021=("code_2021", "first"), lignes=("pond_i", "size"), menages_ponderes=("pond_i", "sum"),
        niveau_individu=("s15q03", lambda s: int((s == "Individu").sum())),
        receptions_mediane=("s15q05", "median"), duree_mois_mediane=("duree_mois", "median"),
    )
    out["individus_listes_ponderes"] = listes[dans].groupby("code")["pond_i"].sum()
    out["individus_hors_perimetre"] = (~dans).groupby(listes["code"]).sum()
    programmes = pd.Series([LIBELLES_S15_2018[c][0] for c in LIBELLES_S15_2018], index=list(LIBELLES_S15_2018))
    out = out.reindex(programmes.index)
    out.insert(1, "programme", programmes)
    out["code_2021"] = [LIBELLES_S15_2018[c][1] for c in out.index]
    entiers = ["lignes", "niveau_individu", "individus_hors_perimetre"]
    out[entiers] = out[entiers].fillna(0).astype("int64")
    out[["menages_ponderes", "individus_listes_ponderes"]] = out[
        ["menages_ponderes", "individus_listes_ponderes"]].fillna(0.0)
    out.index.name = "code"
    return out


FICHIER_BAREMES_TRANSFERTS_2018 = "baremes_transferts_publics_civ_2018.csv"


def baremes_transferts_publics_2018():
    """Barèmes 2018 des programmes s15 (``code_s15_2018``, ``code_s15`` = code 2021 de même libellé, traitement,
    montant, source, preuve). Sources lues le 23/12/2026 : PFSP 36 000 FCFA/trimestre « jusqu'en 2020 » (presse,
    atelier de mi-parcours de mai 2018) ; HIMO 2 500 FCFA/jour sur 6 mois (PEJEDEC 2012-2015, même barème lu fin
    2020 et 2023 ; 2018 non lu). Aucun document primaire (PAD, ISR) ouvert : rang 3."""
    return pd.read_csv(Path(__file__).parent / "parametres" / FICHIER_BAREMES_TRANSFERTS_2018)


def transferts_publics(dossier, demo):
    """``rev_i_transferts_publics`` 2018 : barèmes 2018 × bénéficiaires DÉCLARÉS de s15, sans calage.

    Mêmes règles que 2021 (:func:`ehcvm_2021.imputer_transferts_publics`) : PFSP (07) 36 000 FCFA × réceptions
    plafonnées à 4 ; HIMO (06) 55 000 FCFA × durée en mois plafonnée à 6, montant plein à chaque participant
    listé. Pas de COVID en 2018. Nourriture contre travail (04, 109 ménages) : indécidable faute de barème, exclu.
    Les questions 2018 sont renommées aux noms 2021 (s15q03 → s15q07, s15q04__k → s15q08__k, s15q05 → s15q09,
    s15q06a/b → s15q10a/b, unité « Jours » → « Jour ») et les codes aux codes 2021.
    """
    s15 = _s15_beneficiaires(dossier, demo)
    renommage = {"s15q03": "s15q07", "s15q05": "s15q09", "s15q06a": "s15q10a", "s15q06b": "s15q10b",
                 **{f"s15q04__{i}": f"s15q08__{i}" for i in range(4)}}
    s15 = s15.drop(columns=["s15q07", "s15q09"], errors="ignore").rename(columns=renommage)
    s15["s15q10b"] = s15["s15q10b"].astype("string").replace("Jours", "Jour")
    s15["code"] = s15["code_2021"]
    baremes = baremes_transferts_publics_2018().drop(columns="code_s15_2018")
    return imputer_transferts_publics(s15, baremes, demo)


def construire():
    """Construit le tableau individuel (lot 1 : identifiants/démographie, consommation, salariés/pensions,
    transferts privés reçus, chômage/inactif, propriétaire/loyers imputés, autoconsommation, indépendants,
    agricoles).

    Transferts publics : barèmes 2018 × bénéficiaires déclarés (:func:`transferts_publics`).
    """
    dossier = verifier()
    demo = demographie(dossier)
    cov_m_conso, cov_i_conso = consommation(dossier, demo)

    s05 = table(dossier, "s05_me_civ2018",
                ["grappe", "menage", "vague", "s01q00a", "s05q01", "s05q02", "s05q03", "s05q04", "s05q05",
                 "s05q06", "s05q07", "s05q08", "s05q09", "s05q10", "s05q11", "s05q12", "s05q13", "s05q14"])
    s05 = s05.rename(columns={"s01q00a": "numind"})
    cle = demo[["grappe", "menage", "vague", "numind"]].merge(
        s05, on=["grappe", "menage", "vague", "numind"], how="left", validate="1:1"
    )

    def montant(oui_col, montant_col):
        return np.where(cle[oui_col] == "Oui", cle[montant_col].astype("float64").fillna(0.0), 0.0)

    rev_i_pensions = montant("s05q01", "s05q02") + montant("s05q03", "s05q04") \
        + montant("s05q05", "s05q06") + montant("s05q07", "s05q08")
    rev_i_locatifs = montant("s05q09", "s05q10")
    rev_i_autres_revenus_capital = montant("s05q11", "s05q12")
    rev_i_autres = montant("s05q13", "s05q14")

    salaire_total = demo["_salaire_total"]
    formel = demo["_salaire_formel"]
    a_un_salaire = demo["_a_un_salaire"]
    rev_i_salaires_formels = np.where(a_un_salaire, np.where(formel, salaire_total, 0.0), 0.0)
    rev_i_salaires_informels = np.where(a_un_salaire, np.where(~formel, salaire_total, 0.0), 0.0)

    rev_i_autres_transferts, _, _ = transferts_prives_recus(dossier, demo)
    cov_m_proprietaire, rev_i_loyers_imputes = logement(dossier, demo)
    rev_i_autoconsommation = autoconsommation(dossier, demo)
    rev_i_independants_taxe, rev_i_independants_Ntaxe, _, _ = independants(dossier, demo)
    rev_i_agricoles, _, _ = agricoles(dossier, demo)

    out = demo.drop(
        columns=["hhid", "grappe", "menage", "vague", "numind", "_salaire_total", "_salaire_formel", "_a_un_salaire"]
    ).copy()
    out["cov_m_conso"] = cov_m_conso.to_numpy()
    out["cov_i_conso"] = cov_i_conso.to_numpy()
    out["cov_m_conso_incl_equipement"] = cov_m_conso.to_numpy()
    out["cov_m_proprietaire"] = cov_m_proprietaire
    out["rev_i_salaires_formels"] = rev_i_salaires_formels
    out["rev_i_salaires_informels"] = rev_i_salaires_informels
    out["rev_i_pensions"] = rev_i_pensions
    out["rev_i_locatifs"] = rev_i_locatifs
    out["rev_i_autres_revenus_capital"] = rev_i_autres_revenus_capital
    out["rev_i_autres"] = rev_i_autres
    out["rev_i_autres_transferts"] = rev_i_autres_transferts
    out["rev_i_loyers_imputes"] = rev_i_loyers_imputes
    out["rev_i_autoconsommation"] = rev_i_autoconsommation
    out["rev_i_independants_taxe"] = rev_i_independants_taxe
    out["rev_i_independants_Ntaxe"] = rev_i_independants_Ntaxe
    out["rev_i_agricoles"] = rev_i_agricoles
    out["rev_i_transferts_publics"], _ = transferts_publics(dossier, demo)
    return out[COLONNES_INC]


def correspondance_2018():
    """Table ``(source, codpr, modep) -> prod_id`` ENV 2015 pour 2018 (``correspondance_ehcvm2018_env2015.csv``,
    597 lignes). Deux lots :

    - A3 lot 2 (22/12/2026) : ``s12`` (45 articles durables) repris à l'identique de 2021 (``identique_2021``) ;
      238/552 couples ``ehcvm_conso`` (41 % de la valeur pondérée) au libellé identique à 2021 après
      normalisation, le reste marqué ``sans_equivalent`` faute de mapping sémantique (budget de temps).
    - A3 lot 3 (22/12/2026) : mapping sémantique des 314 couples restants, PRODUIT PAR PRODUIT, vérifié par le
      libellé lu dans deux sources officielles : (1) le DDI ``CIV_2018_EHCVM_v03_M.json`` (catalogue de valeurs
      de la variable ``codpr``, 338 catégories) et (2) le questionnaire ``S7b_Conso_Al``/``S9a``-``S9f`` de
      ``civ_ehcvm1_qnr_household_excel_vague1.xlsx``, qui donne pour certains codes le libellé COMPLET quand le
      DDI l'a renommé en catégorie générique — ex. le DDI appelle ``Poisson frais type 1`` le code 35, dont le
      libellé réel du questionnaire est ``Tilapia frais (carpe grise importée)`` ; même mécanisme pour les 4
      catégories de riz (``Riz local type 1/2`` = petit/gros grain ; ``Riz importé 1/2`` = populaire/autre), les
      2 de poisson fumé et les 4 ``Feuilles locales 1-4`` (= oseille/dah, patate, épinards, kplala — codes
      85-88 du DDI). Méthode : rattacher d'abord le produit 2018 (par son sens, pas son nom) à un codpr 2021 de
      ``correspondance_ehcvm2021_env2015.csv`` et reprendre son ``prod_id`` (colonne ``justification`` commençant
      par ``via 2021 :``) ; à défaut (poste absent du codpr 2021, ex. l'assurance maladie) rattachement direct à
      un ``prod_id`` ENV justifié. PAS de rapprochement automatique par mots-clés (essai rejeté au lot 2 : faux
      positifs comme Sucre -> Lait concentré sucré). Résultat (poids de ``ehcvm_conso``, 13 391 Md) : 95,1 %
      rattaché (identique_2021 238, exact 83, proche 87, agrege 70, coicop 13 couples), 4,9 % ``sans_equivalent``
      (655,98 Md) dont 600,6 Md de valeurs d'usage des biens durables (règle 2021 : hors périmètre par
      construction, l'ENV ne reprend que les achats de s12) et ~55 Md de postes réellement sans catégorie ENV
      (assurance vie, photocopies, légalisation de documents, parking, déménagement, réparations diverses — la
      plupart déjà ``sans_equivalent`` dans le fichier 2021 lui-même, vérifié). Incertitudes documentées dans la
      ``justification`` de chaque ligne : poisson/riz générique rattaché au groupe le plus proche faute de mieux
      (ex. les 4 variétés de poisson frais 2018 rattachées à Appolo, seule catégorie ENV de poisson frais
      disponible hors carpe rouge/capitaine) ; plusieurs postes 2018 agrègent 2-3 postes distincts de 2021
      (repas hors ménage, repas de fêtes, habits de fêtes, jus de fruits, crabes/crevettes) : la catégorie
      majoritaire est retenue, signalé ligne par ligne. Garde testée (``test_correspondance_prod_id_et_blocs_
      alimentaires_2018``) : tout ``prod_id`` existe dans la nomenclature ENV, le numéro M d'un aliment est le
      même dans les 3 blocs achat/don/autoconsommation, et quelques rattachements sensibles (repas hors ménage,
      riz, carburant, alcool) sont vérifiés un par un contre leur libellé ENV.
    """
    from importlib.resources import files

    c = pd.read_csv(files("openfisca_cote_d_ivoire.data.parametres") / FICHIER_CORRESPONDANCE_2018,
                    dtype={"codpr": "string", "modep": "string"}, keep_default_na=False, na_values={"prod_id": [""]})
    c["modep"] = c["modep"].replace("", pd.NA)
    return c


def _produits_et_retraits_2018(dossier, demo, achats_durables):
    """Comme :func:`ehcvm_2021._produits_et_retraits`, tables et correspondance 2018 (voir
    :func:`correspondance_2018` pour la couverture et ses limites)."""
    if achats_durables not in SOURCES_ACHATS_DURABLES:
        raise ValueError(f"achats_durables doit valoir {SOURCES_ACHATS_DURABLES}, pas {achats_durables!r}")
    corr = correspondance_2018()
    menages = demo[["hhid", "hh_id"]].drop_duplicates("hhid")
    retraits = []

    conso = table(dossier, "ehcvm_conso_civ2018", ["hhid", "codpr", "modep", "depan", "hhweight"])
    conso = conso.assign(codpr=conso["codpr"].astype("string"), modep=conso["modep"].astype("string"))
    dedans = conso["hhid"].isin(menages["hhid"])
    retraits.append(_compter(conso[~dedans], "hors_perimetre", "depan", "ehcvm_conso"))
    conso = conso[dedans].merge(corr.loc[corr["source"] == "ehcvm_conso", ["codpr", "modep", "prod_id"]],
                                on=["codpr", "modep"], how="left", validate="m:1", indicator=True)
    if (conso["_merge"] != "both").any():
        raise ValueError("couples (codpr, modep) absents de la correspondance 2018 : "
                         f"{conso.loc[conso['_merge'] != 'both', ['codpr', 'modep']].drop_duplicates().head()}")
    sans = conso["prod_id"].isna()
    retraits.append(_compter(conso[sans], "sans_equivalent", "depan", "ehcvm_conso"))
    conso = conso[~sans]
    durable = conso["prod_id"].between(*DURABLES)
    if achats_durables == "s12":
        retraits.append(_compter(conso[durable], "durables_autre_source", "depan", "ehcvm_conso"))
        conso = conso[~durable]
    lignes = [conso[["hhid", "prod_id", "depan", "hhweight"]].rename(columns={"depan": "depense"})]

    s12 = table(dossier, "s12_me_civ2018", ["grappe", "menage", "vague", "s12q01", "s12q02", "s12q07", "s12q08"])
    s12 = s12.assign(codpr=s12["s12q01"].astype("string"))
    wel = table(dossier, "ehcvm_welfare_civ2018", ["hhid", "grappe", "menage", "vague", "hhweight"])
    s12 = s12.merge(wel, on=["grappe", "menage", "vague"], how="left", validate="m:1")
    hors = s12["hhid"].isna() | ~s12["hhid"].isin(menages["hhid"])
    retraits.append(_compter(s12[hors].assign(hhweight=s12.loc[hors, "hhweight"].fillna(0.0)), "hors_perimetre",
                             "s12q08", "s12"))
    s12 = s12[~hors]
    # Casse différente de 2021 (vérifié : s12q02 2018 = "Oui"/"Non", 2021 = "oui"/"non" en minuscules).
    possede = s12["s12q02"].astype("string") == "Oui"
    retraits.append(_compter(s12[~possede], "s12_non_possede", "s12q08", "s12"))
    s12 = s12[possede]
    for motif, masque in [("s12_age_manquant", s12["s12q07"].isna()),
                          ("s12_possede_un_an_ou_plus", s12["s12q07"] >= 1),
                          ("s12_valeur_manquante", (s12["s12q07"] == 0) & s12["s12q08"].isna())]:
        retraits.append(_compter(s12[masque], motif, "s12q08", "s12"))
    s12 = s12[(s12["s12q07"] == 0) & s12["s12q08"].notna()]
    s12 = s12.merge(corr.loc[corr["source"] == "s12", ["codpr", "prod_id"]], on="codpr", how="left", validate="m:1")
    sans = s12["prod_id"].isna()
    retraits.append(_compter(s12[sans], "sans_equivalent", "s12q08", "s12"))
    s12 = s12[~sans]
    if achats_durables == "s12":
        lignes.append(s12[["hhid", "prod_id", "s12q08", "hhweight"]].rename(columns={"s12q08": "depense"}))
    else:
        retraits.append(_compter(s12, "durables_autre_source", "s12q08", "s12"))

    p = pd.concat(lignes, ignore_index=True)
    p = p.groupby(["hhid", "prod_id"], as_index=False).agg(depense=("depense", "sum"), hhweight=("hhweight", "first"))
    nulle = p["depense"] == 0
    if nulle.any():
        retraits.append(pd.DataFrame({"source": ["agrege"], "codpr": pd.array([pd.NA], dtype="string"),
                                      "modep": pd.array([pd.NA], dtype="string"),
                                      "motif": ["depense_nulle"], "lignes": [int(nulle.sum())], "montant": [0.0],
                                      "montant_pondere": [0.0]}))
    p = p[~nulle].merge(menages, on="hhid", how="inner", validate="m:1")
    p["prod_id"] = p["prod_id"].astype("int64")
    p["bien_durable"] = p["prod_id"].between(*DURABLES).astype(float)
    prdt = p.sort_values(["hh_id", "prod_id"])[["hh_id", "prod_id", "depense", "bien_durable"]].reset_index(drop=True)
    colonnes = ["source", "codpr", "modep", "motif", "lignes", "montant", "montant_pondere"]
    retraits = pd.concat([r[colonnes] for r in retraits if r is not None], ignore_index=True)
    return prdt, retraits


def produits(dossier, demo, achats_durables="s12"):
    """``TaxeIneq_prdt_CIV`` 2018 : une ligne par ménage × ``prod_id`` ENV 2015, même schéma que
    :func:`ehcvm_2021.produits` (voir :func:`correspondance_2018` : 95,1 % de la valeur pondérée de
    ``ehcvm_conso`` rattachée depuis le lot 3, contre 41 % au lot 2)."""
    prdt, retraits = _produits_et_retraits_2018(dossier, demo, achats_durables)
    LOG.info("TaxeIneq_prdt_CIV (EHCVM 2018, achats_durables=%s) : %d lignes gardées ; retraits : %s",
             achats_durables, len(prdt),
             ", ".join(f"{r.motif} {r.lignes} lignes / {r.montant:,.0f} FCFA"
                       for r in retraits.groupby("motif", as_index=False)[["lignes", "montant"]].sum().itertuples()))
    return prdt


def retraits_produits(dossier, demo, achats_durables="s12"):
    """Lignes sources écartées du fichier produits 2018, mêmes motifs que :func:`ehcvm_2021.retraits_produits`
    (voir aussi :func:`correspondance_2018` : la très grande majorité du motif ``sans_equivalent`` ici vient du
    mapping COICOP non fait, pas d'une vraie absence d'équivalent)."""
    return _produits_et_retraits_2018(dossier, demo, achats_durables)[1]


def construire_produits(achats_durables="s12"):
    """Fichier produits seul (``TaxeIneq_prdt_CIV``) 2018 depuis la collection."""
    dossier = verifier()
    return produits(dossier, demographie(dossier), achats_durables)
