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

Agricoles (cultures, section 16) : la structure diffère de 2021 (qui avait ``s16b``/``s16d``) : 2018 a ``s16a``
(roster des cultures, 14 417 lignes), ``s16b`` (intrants/charges, 11 259 lignes) et ``s16c`` (récolte/vente, 22 223
lignes). **Non ouvert dans ce lot** (budget de temps) : ``rev_i_agricoles`` reste à NaN, comme l'élevage (``s17``,
structure très proche de 2021 mais non vérifiée ligne à ligne) et la pêche (``s18_1``-``s18_4``, structure différente
de 2021 — ``s18_2`` = licences, ``s18_3``/``s18_4`` = charges/ventes à vérifier). RAPPORTÉ à un lot ultérieur.

Colonnes volontairement à NaN (comme 2021, périmètre non traité dans ce lot) : ``rev_i_transferts_publics``
(programmes sociaux, section 15, pas de montant direct, barème externe requis — section non ouverte dans ce lot),
``rev_i_agricoles`` (voir plus haut, REPORTÉ entièrement contrairement à 2021 où les cultures étaient faites),
``cov_i_categorie_CGU``, ``cov_i_secteur_calage``, ``cov_i_secteur_activite`` (mêmes raisons que 2021).

Nomenclatures catégorielles (``cov_m_region``, ``cov_i_sexe``...) : codes par rang d'apparition dans la collection
2018, PAS harmonisés avec 2021 ni avec l'ENV2015 (même limite que 2021, non traitée dans ce lot). ``region`` a une
casse mixte dans la collection 2018 (ex. ``"AUTONOME D'ABIDJAN"`` vs ``"poro"``, vérifié : résidu de l'encodage
source, pas corrigé ici, n'affecte que le code numérique attribué, pas la validité du rattachement).
"""

import numpy as np
import pandas as pd

from .ehcvm_2021 import (
    CollectionAbsente,
    COLONNES_INC,
    FREQUENCE_PAR_AN,
    UNITES_PAR_AN,  # noqa: F401 (réexporté pour compatibilité éventuelle)
    _annualiser,
    _code_categorie,
    _repertoire_collection,
    borner_par_conso,
    table,
)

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
                                     np.where(activ7j.isin(["Inactif", "TF cherchant pas"]), 1.0, 0.0))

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


def construire():
    """Construit le tableau individuel (lot 1 : identifiants/démographie, consommation, salariés/pensions,
    transferts privés reçus, chômage/inactif, propriétaire/loyers imputés, autoconsommation, indépendants).

    Agricoles (cultures/élevage/pêche) et transferts publics : reportés (voir docstring du module), colonnes à
    NaN.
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
    out["rev_i_agricoles"] = np.nan  # reporté (voir docstring du module)
    out["rev_i_transferts_publics"] = np.nan
    return out[COLONNES_INC]
