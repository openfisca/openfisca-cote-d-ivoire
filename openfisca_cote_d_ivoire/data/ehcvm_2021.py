"""Production (premier lot) du fichier ``TaxeIneq_inc_harm_CIV`` depuis l'EHCVM 2021 Côte d'Ivoire.

Tâche A2 du plan ``~/projets/openfisca-ceq-afrique-ouest/docs/notes/plan-ehcvm-taxineq.md``, suite à la
cartographie ``cartographie-taxineq-ehcvm-civ-2021.md/.csv`` (même dossier, y compris son « Correctif » du
21/12/2026 : s13 = transferts, s16-s19 = agriculture/élevage/pêche, s11 = logement).

Entrée : la collection ``openfisca-data-manager`` ``ehcvm_cote_d_ivoire``, enquête ``ehcvm_cote_d_ivoire_2021``
(parquets). Aucun chemin absolu d'utilisateur n'est écrit en dur : le dossier des parquets est retrouvé soit via la
variable d'environnement ``OPENFISCA_COTE_D_IVOIRE_EHCVM_2021`` (surcharge explicite, comme
``OPENFISCA_COTE_D_IVOIRE_ENV_2015``), soit via la configuration standard ``openfisca-survey-manager``
(``~/.config/openfisca-survey-manager/config.ini``, section ``[collections]``, clé ``ehcvm_cote_d_ivoire``, qui
pointe vers le JSON de métadonnées de la collection contenant ``parquet_file_path``).

Unité d'analyse (voir cartographie, bloc « Conséquence pour A2 ») : l'EHCVM 2021 CIV est un panel à deux vagues
dont ``ehcvm_welfare`` est déjà la base « cross-section » dédupliquée (12 965 ménages). ``hhid`` (``grappe*100 +
menage``, vérifié colonne par colonne sur la collection) est unique par ménage dans ``ehcvm_welfare`` ET dans
``ehcvm_individu``/``ehcvm_menage`` restreints à ce ``hhid`` : chaque ménage n'apparaît qu'une fois, sous une seule
vague, dans ces trois tables (panel tournant, pas un doublon vague 1 + vague 2 du même ménage). On retient donc
``ehcvm_welfare`` comme périmètre de référence (ménages) et on restreint ``ehcvm_individu`` à ces ``hhid`` (inner
join). ``ehcvm_menage`` porte 13 863 lignes, 898 de plus que ``ehcvm_welfare`` : ce sont des ménages enquêtés mais
non retenus dans la base de bien-être (non expliqué plus avant dans ce lot ; à vérifier, hypothèse : ménages hors
panel de rotation ou avec un module consommation incomplet).

Clé individuelle : ``(grappe, menage, vague, numind)`` dans ``ehcvm_individu`` ; les tables modules (``s04b``,
``s05``, ``s13_1``...) utilisent la même clé avec ``membres__id`` au lieu de ``numind``. ``hh_id``/``pers_id``
suivent la convention de :mod:`.ceq` (chaîne : ``hh_id`` = ``hhid`` en texte, ``pers_id`` = ``hh_id`` + ``numind``
sur 2 chiffres).

Poids (``pond_i``) : ``ehcvm_individu:hhweight`` (poids du ménage, identique pour tous ses membres). Choix par
défaut parmi les 5 variantes recensées dans ``ehcvm_ponderations`` (lisse/brute/calibré RGPH2014/2021) : c'est la
seule présente directement dans ``ehcvm_individu`` et ``ehcvm_welfare`` (où elle coïncide), donc la plus simple à
apparier sans table supplémentaire ; **non tranché** contre l'oracle (aucun ``pond_i`` d'EHCVM 2021 à comparer).

Consommation (``cov_m_conso``, ``cov_i_conso``) : ``ehcvm_welfare:dtot`` est la dépense totale annuelle du ménage
(alimentaire ``dali`` + non alimentaire ``dnal``, écart constaté ≤ 1 FCFA, bruit d'arrondi). Convention retenue :
``cov_m_conso`` = ``dtot`` tel quel, **nominal, annuel, non déflaté** (les colonnes de déflateurs ``def_spa``/
``def_temp*`` de la table ne servent qu'au calcul du bien-être par tête ``pcexp`` utilisé pour la pauvreté, pas à
``dtot`` lui-même ; vérifié : ``pcexp`` ≈ ``dtot / (hhsize * def_spa)``, à l'arrondi près, alors que ``dtot/hhsize``
seul s'en écarte de plusieurs centaines de milliers). C'est la même convention que l'ENV2015 (cov_m_conso = agrégat
nominal de dépenses, pas un indicateur de pauvreté). ``cov_i_conso`` = ``dtot / hhsize`` (répartition uniforme par
tête, sans échelle d'équivalence, comme dans l'ENV2015). ``cov_m_conso_incl_equipement`` (consommation + biens
durables, sections ``s09a-f``) est **reportée** : non traitée dans ce lot (biens durables non ouverts), colonne à
NaN.

Revenus salariés (s04) : montant de l'emploi principal (``s04q43`` + unité ``s04q43_unite``), primes (``s04q45`` +
unité) et avantages en nature valorisés (``s04q47`` + unité) sont annualisés (semaine×52, mois×12, trimestre×4,
an×1, comme les règles d'annualisation des do-files TaxIneq) puis sommés en un salaire annuel total par individu.
**Hypothèse explicite** (comme documenté dans le journal du 21/12/2026) : ``s04q43`` n'est assorti d'aucune
distinction brut/net dans le questionnaire EHCVM 2021 ; on le traite comme le montant **NET** effectivement perçu
par le salarié (hypothèse, non vérifiable contre l'enquête faute de variable brute). Split formel/informel (proxy,
``cov_i_secteur_formel_informel``) : formel si le secteur institutionnel (``sectins``) est l'État, une entreprise
publique/parapublique ou un organisme international, OU si l'individu cotise à la CNPS/FNRB (``s04q38`` = Oui) ;
informel sinon (y compris « ménage employeur de personnel domestique »). Catégories non exclusives au sens de la
colonne (comme l'ENV2015, D-2) : chaque salarié a un montant dans une seule des deux colonnes, l'autre à 0.

Pensions et revenus du capital (s05, un module par individu) : les 4 paires oui/non + montant (``s05q01/02``
retraite, ``s05q03/04`` veuvage, ``s05q05/06`` invalidité, ``s05q07/08`` pension alimentaire) sont **sommées** en
``rev_i_pensions`` — hypothèse non vérifiée contre un do-file EHCVM (aucun do-file EHCVM-CIV disponible ici), à
confirmer. ``rev_i_locatifs`` = ``s05q10`` (revenus locatifs). ``rev_i_autres_revenus_capital`` = ``s05q12``
(revenus mobiliers/financiers). ``rev_i_autres`` = ``s05q14`` (autres revenus déclarés). Montants manquants (non
bénéficiaire) mis à 0, pas NaN (comme pour les colonnes de revenu de l'ENV2015).

Transferts privés reçus (s13_1/s13_2) : **corrigé** (lecture des libellés du .dta, 22/12/2026 — le constat du
premier lot, qui attribuait s13_2 aux transferts envoyés, était erroné). ``s13_1_me_civ2021`` (une ligne par
ménage) ne porte que des indicatrices « a reçu un transfert de cette source dans les 12 derniers mois : oui/non »
(9 sources) et un code de source principale (``s13q00``), aucune variable de montant : filtre seulement.
``s13_2_me_civ2021`` (une ligne par versement reçu, ``grappe``/``menage``/``vague`` + ``s13q10`` rang) porte les
montants des transferts **reçus** : ``s13q11`` = bénéficiaire sélectionné dans le ménage (numéro de ligne de
``s01``, vérifié = ``numind`` d'``ehcvm_individu`` : 5 705/5 758 lignes à montant renseigné s'apparient, 53
bénéficiaires orphelins, voir plus bas) ; ``s13q12``-``s13q19`` = caractéristiques de l'**expéditeur** (lien,
sexe, âge, lieu) ; ``s13q22a`` = montant envoyé par l'expéditeur à chaque versement, ``s13q22b`` = fréquence des
versements ; ``s13q23`` = qui contrôle ce revenu dans le ménage. ``rev_i_autres_transferts`` = pour chaque
bénéficiaire, somme sur ses lignes s13_2 de ``montant × nombre de versements annuel`` déduit de ``s13q22b``, puis
attribuée à l'individu (0 si aucune ligne). Table de conversion fréquence → nombre de versements par an (modalités
lues dans le parquet, ordre de catégorie Stata ``Mois < Trimestre < Semestre < Année < Irrégulier``) :
``Mois``→12, ``Trimestre``→4, ``Semestre``→2, ``Année``→1, ``Irrégulier``→**1** (convention, documentée ci-dessous,
non demandée explicitement par le questionnaire). ``Irrégulier`` concerne 3 318 lignes sur 15 058 (22 %) ; une
variable ``s13q18`` (nombre de fois dans les 12 derniers mois) existe et pourrait affiner ce cas, mais elle est
manquante sur 65 % des lignes « Irrégulier » et n'a pas été utilisée dans ce lot (le périmètre demandé est
``s13q22b`` seul) — **limite à signaler** : le total pour les versements irréguliers est probablement sous-estimé.
``s13q11`` manquant (ligne de ménage sans transfert reçu) est écarté avant l'agrégation ; les lignes à bénéficiaire
renseigné mais non apparié à un ``numind`` d'``ehcvm_individu`` (53, périmètre restreint à l'inner join du lot 1)
sont comptées et EXCLUES du total par individu (donc absentes de la masse agrégée, limite documentée dans le test).

Lot 2 (22/12/2026, collection reconstruite) : ``cov_i_chomage``/``cov_i_inactif`` (depuis ``activ7j``, déjà
calculée par l'EHCVM, voir :func:`demographie`), ``cov_m_proprietaire``/``rev_i_loyers_imputes`` (s11 + loyer
imputé d'``ehcvm_conso``, voir :func:`logement`), ``rev_i_autoconsommation`` (autoconsommation alimentaire
d'``ehcvm_conso``, voir :func:`autoconsommation`), ``rev_i_independants_taxe``/``rev_i_independants_Ntaxe`` (s10,
voir :func:`independants`), ``rev_i_agricoles`` (s16, cultures seulement, voir :func:`agricoles`),
``cov_m_conso_incl_equipement`` (= ``cov_m_conso``, voir :func:`consommation`).

Lot 6 (22/12/2026) : ``rev_i_transferts_publics`` = barèmes 2021 × bénéficiaires déclarés de s15, sans calage
(voir :func:`transferts_publics`, :func:`couverture_transferts_publics`).

Colonnes volontairement laissées à NaN (périmètre d'un lot ultérieur ou bloqué) :

- ``rev_i_agricoles`` n'inclut PAS l'élevage (``s17``) ni la pêche (``s18``) : reportés, voir :func:`agricoles`.
- ``cov_i_categorie_CGU`` : catégorie chef d'entreprise (section ``s10b``, forme juridique), non ouverte dans ce
  lot (seule l'attribution ventes/charges par propriétaire a été traitée).
- ``cov_i_secteur_calage``, ``cov_i_secteur_activite`` : nomenclature de branches EHCVM à faire correspondre à la
  nomenclature ``occup98``/``secteur_formel_1a`` de l'ENV2015, non faite dans ce lot.

Pour toutes les colonnes catégorielles renseignées dans ce lot (``cov_m_region``, ``cov_i_sexe``,
``cov_i_lien_cm``, ``cov_i_statut_matrimonial``, ``cov_i_cadre``, ``cov_i_type_ecole``, ``cov_i_classe_frequente``,
``cov_i_secteur_publique_prive``, ``cov_i_secteur_formel_informel``) : les codes numériques utilisés sont ceux de
la nomenclature **EHCVM 2021** (rang des catégories observées dans la collection, 0-indexé puis +1), **différents**
de la nomenclature ENV2015 de l'oracle — aucune table de passage n'a été construite dans ce lot (signalé dès
la cartographie pour ``cov_m_region``).
"""

import configparser
import json
import os
from pathlib import Path

import logging

import numpy as np
import pandas as pd

LOG = logging.getLogger(__name__)

NOM_COLLECTION = "ehcvm_cote_d_ivoire"
NOM_ENQUETE = "ehcvm_cote_d_ivoire_2021"
VARIABLE_ENVIRONNEMENT = "OPENFISCA_COTE_D_IVOIRE_EHCVM_2021"

UNITES_PAR_AN = {"semaine": 52, "mois": 12, "trimestre": 4, "an": 1}

# s13q22b (fréquence des versements reçus, s13_2) -> nombre de versements par an. "Irrégulier" : convention à 1
# versement par an (documentée dans la docstring du module ; s13q18 pourrait affiner mais n'est pas utilisée ici).
FREQUENCE_PAR_AN = {"Mois": 12, "Trimestre": 4, "Semestre": 2, "Année": 1, "Irrégulier": 1}

# Les 39 colonnes de TaxeIneq_inc_harm_CIV.dta (ordre indifférent ; voir docstring pour celles à NaN).
COLONNES_INC = [
    "hh_id", "pers_id", "pond_i",
    "cov_m_taille", "cov_m_region", "cov_m_urbain_rural", "cov_m_proprietaire",
    "cov_m_conso", "cov_m_conso_incl_equipement", "cov_i_conso",
    "cov_i_age", "cov_i_sexe", "cov_i_lien_cm", "cov_i_statut_matrimonial",
    "cov_i_chomage", "cov_i_inactif", "cov_i_no_mere", "cov_i_no_pere",
    "cov_i_classe_frequente", "cov_i_type_ecole", "cov_i_cadre", "cov_i_categorie_CGU",
    "cov_i_secteur_formel_informel", "cov_i_secteur_publique_prive", "cov_i_secteur_calage",
    "cov_i_secteur_activite",
    "rev_i_salaires_formels", "rev_i_salaires_informels",
    "rev_i_independants_taxe", "rev_i_independants_Ntaxe",
    "rev_i_agricoles", "rev_i_autres", "rev_i_pensions", "rev_i_locatifs",
    "rev_i_autres_revenus_capital", "rev_i_transferts_publics", "rev_i_autres_transferts",
    "rev_i_autoconsommation", "rev_i_loyers_imputes",
]


class CollectionAbsente(FileNotFoundError):
    pass


def _repertoire_collection(nom_enquete, variable_environnement):
    """Dossier des parquets d'une enquête de la collection, ou ``None`` si introuvable.

    Générique (réutilisée par :mod:`.ehcvm_2018`) : cherche d'abord ``variable_environnement`` (surcharge
    explicite), puis la configuration standard ``openfisca-survey-manager`` (jamais de chemin absolu en dur).
    """
    env = os.environ.get(variable_environnement)
    if env:
        dossier = Path(env)
        return dossier if dossier.is_dir() else None
    config_path = Path.home() / ".config" / "openfisca-survey-manager" / "config.ini"
    if not config_path.is_file():
        return None
    config = configparser.ConfigParser()
    config.read(config_path)
    chemin_json = config.get("collections", NOM_COLLECTION, fallback=None)
    if not chemin_json or not Path(chemin_json).is_file():
        return None
    meta = json.loads(Path(chemin_json).read_text())
    enquete = meta.get("surveys", {}).get(nom_enquete)
    if not enquete or not enquete.get("parquet_file_path"):
        return None
    dossier = Path(enquete["parquet_file_path"])
    return dossier if dossier.is_dir() else None


def repertoire_collection():
    """Dossier des parquets de l'enquête, ou ``None`` si introuvable.

    Cherche d'abord ``OPENFISCA_COTE_D_IVOIRE_EHCVM_2021`` (surcharge explicite), puis la configuration standard
    ``openfisca-survey-manager`` (jamais de chemin absolu en dur dans ce module).
    """
    return _repertoire_collection(NOM_ENQUETE, VARIABLE_ENVIRONNEMENT)


def verifier():
    """Arrête avec un message explicite si la collection est introuvable."""
    dossier = repertoire_collection()
    if dossier is None:
        raise CollectionAbsente(
            "Collection EHCVM Côte d'Ivoire 2021 introuvable : définissez "
            f"{VARIABLE_ENVIRONNEMENT} (dossier des parquets) ou configurez "
            "~/.config/openfisca-survey-manager/config.ini ([collections] ehcvm_cote_d_ivoire = ...)."
        )
    return dossier


def table(dossier, nom, colonnes=None):
    """Lit une table parquet de la collection par colonnes (sobre en mémoire)."""
    return pd.read_parquet(Path(dossier) / f"{nom}.parquet", columns=colonnes)


def _code_categorie(serie):
    """Code numérique 1-indexé d'une colonne catégorielle (rang d'apparition dans la collection), NaN conservé."""
    codes = serie.cat.codes.astype("float64")
    return codes.where(codes >= 0) + 1


def _annualiser(montant, unite):
    facteur = unite.astype("string").map(UNITES_PAR_AN)
    return (montant.astype("float64") * facteur).fillna(0.0)


PLANCHER_DEFICIT_CONSO = -2.0
"""Déficit annuel d'une entreprise borné à −2 × dtot du ménage (règle du 22/12/2026, voir :func:`independants`)."""
PLAFOND_POSITIF_CONSO = 10.0
"""Flux annuel positif d'une ligne source (marge d'entreprise, versement reçu) borné à 10 × dtot du ménage.

Règle écrite avant calcul le 22/12/2026 (journal ``plan-ehcvm-taxineq.md``) : au-delà, un seul flux impliquerait un
taux d'épargne > 90 % ; vise les erreurs de saisie ou d'unité (EHCVM 2018 : un versement de 250 M FCFA par mois, une
entreprise à 350 M FCFA de services par mois), pas les hauts revenus. Même k pour 2018 et 2021, à soumettre aux
coauteurs avec le plancher des déficits."""
JOURNAL_PLAFONDS = {}
"""Dernier comptage par famille : ``{famille: {"plafonnees": n, "planchees": n, "retire": montant non pondéré}}``."""


def borner_par_conso(montant, dtot, famille, plancher=True):
    """Borne chaque ligne source à ``[−2 × dtot, 10 × dtot]`` (plancher optionnel) et compte les lignes touchées
    dans :data:`JOURNAL_PLAFONDS` (rien n'est modifié en silence)."""
    montant = np.asarray(montant, dtype="float64")
    dtot = np.asarray(dtot, dtype="float64")  # NaN (ménage hors périmètre, ligne écartée ensuite) : pas de borne
    haut = np.where(np.isnan(dtot), np.inf, PLAFOND_POSITIF_CONSO * dtot)
    bas = np.where(np.isnan(dtot) | (not plancher), -np.inf, PLANCHER_DEFICIT_CONSO * dtot)
    borne = np.minimum(np.maximum(montant, bas), haut)
    JOURNAL_PLAFONDS[famille] = {
        "plafonnees": int((montant > haut).sum()), "planchees": int((montant < bas).sum()),
        "retire": float((montant - borne).sum()),
    }
    LOG.info("%s : %s", famille, JOURNAL_PLAFONDS[famille])
    return borne


def demographie(dossier):
    """Identifiants, poids, démographie et ménage (colonnes directes de la cartographie), restreints au périmètre
    ``ehcvm_welfare`` (12 965 ménages, cross-section)."""
    ind = table(dossier, "ehcvm_individu_civ2021",
                ["hhid", "grappe", "menage", "vague", "numind", "hhweight", "age", "sexe", "lien", "mstat",
                 "region", "milieu", "csp", "sectins", "activ7j"])
    wel = table(dossier, "ehcvm_welfare_civ2021", ["hhid", "hhsize", "dtot"])
    base = ind.merge(wel, on="hhid", how="inner", validate="m:1")

    s01 = table(dossier, "s01_me_civ2021", ["grappe", "menage", "vague", "membres__id", "s01q22", "s01q23",
                                             "s01q29", "s01q30"])
    s02 = table(dossier, "s02_me_civ2021", ["grappe", "menage", "vague", "membres__id", "s02q09", "s02q16"])
    s04b = table(dossier, "s04b_me_civ2021",
                 ["grappe", "menage", "vague", "membres__id", "s04q38", "s04q43", "s04q43_unite", "s04q45",
                  "s04q45_unite", "s04q47", "s04q47_unite"])
    modules = s01.merge(s02, on=["grappe", "menage", "vague", "membres__id"], how="outer", validate="1:1")
    modules = modules.merge(s04b, on=["grappe", "menage", "vague", "membres__id"], how="outer", validate="1:1")
    base = base.merge(
        modules, left_on=["grappe", "menage", "vague", "numind"],
        right_on=["grappe", "menage", "vague", "membres__id"], how="left", validate="1:1",
    )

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

    # BIT simplifié depuis activ7j (voir docstring) : Moins de 5 ans -> NaN (hors champ), Occupe -> 0/0,
    # Chomeur/TF cherchant emploi -> chômage, Inactif/TF cherchant pas -> inactif.
    activ7j = base["activ7j"]
    hors_champ = activ7j.isna() | (activ7j == "Moins de 5 ans")
    out["cov_i_chomage"] = np.where(hors_champ, np.nan,
                                     np.where(activ7j.isin(["Chomeur", "TF cherchant emploi"]), 1.0, 0.0))
    out["cov_i_inactif"] = np.where(hors_champ, np.nan,
                                     np.where(activ7j.isin(["Inactif", "TF cherchant pas"]), 1.0, 0.0))

    # Colonnes du périmètre non traité dans ce lot (voir docstring) : présentes, à NaN.
    for colonne in ["cov_i_categorie_CGU", "cov_i_secteur_calage", "cov_i_secteur_activite"]:
        out[colonne] = np.nan

    out["_salaire_total"] = _annualiser(base["s04q43"], base["s04q43_unite"]) \
        + _annualiser(base["s04q45"], base["s04q45_unite"]) \
        + _annualiser(base["s04q47"], base["s04q47_unite"])
    out["_salaire_formel"] = formel
    out["_a_un_salaire"] = base["s04q43"].notna()
    return out


def consommation(dossier, demo):
    """``cov_m_conso``/``cov_i_conso`` depuis ``ehcvm_welfare:dtot`` (nominal, annuel ; voir docstring).

    ``cov_m_conso_incl_equipement`` : ``ehcvm_conso`` valorise déjà l'usage des biens durables (``modep`` =
    ``"Valeur usage BD"``, coicop ``furnishings/equipment``/``info/comm``/``transport``/``recreation``) et les
    inclut dans l'agrégat officiel (``inclus`` = 1 pour les 71 773 lignes concernées, vérifié sur la collection) :
    ``dtot`` les porte déjà. Contrairement à l'ENV2015 (où l'équipement s'ajoutait à une consommation de base qui
    l'excluait), la distinction « avec »/« sans » équipement ne se retrouve pas dans l'agrégat EHCVM : les deux
    colonnes sont donc égales ici (``cov_m_conso_incl_equipement`` = ``cov_m_conso``).
    """
    wel = table(dossier, "ehcvm_welfare_civ2021", ["hhid", "hhsize", "dtot"])
    m = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    cov_m_conso = m["dtot"].astype("float64")
    cov_i_conso = cov_m_conso / m["hhsize"].astype("float64")
    return cov_m_conso, cov_i_conso


def _agreger_conso_par_menage(dossier, modep, coicop=None):
    """Somme (``depan``) par ménage des lignes ``ehcvm_conso`` d'un mode d'acquisition donné (``"Autoconso"``,
    ``"Loyer imputee"``...), restreinte à un poste ``coicop`` si fourni."""
    c = table(dossier, "ehcvm_conso_civ2021", ["hhid", "coicop", "modep", "depan"])
    c = c[c["modep"].astype("string") == modep]
    if coicop is not None:
        c = c[c["coicop"].astype("string") == coicop]
    return c.groupby("hhid")["depan"].sum()


def logement(dossier, demo):
    """``cov_m_proprietaire`` et ``rev_i_loyers_imputes`` depuis s11 (statut d'occupation) et ``ehcvm_conso``.

    ``s11q04`` (« Quel est actuellement votre statut d'occupation ? », libellé vérifié) distingue propriétaire
    avec/sans titre, copropriétaire avec/sans titre, locataire, logé gratuitement, logé par l'employeur, autre,
    colocataire. ``cov_m_proprietaire`` = 1 si propriétaire/copropriétaire (avec ou sans titre), 0 sinon.

    ``rev_i_loyers_imputes`` : ``ehcvm_conso`` porte déjà un loyer imputé monétisé par la Banque mondiale
    (``modep`` = ``"Loyer imputee"``, ``codpr`` = « Loyer maison », ``depan`` annuel, ``inclus`` = 1 : déjà compté
    dans ``dtot``/``cov_m_conso``), présent pour 10 258/12 965 ménages (tous les non-locataires : propriétaires,
    logés gratuitement, logés par l'employeur, « autre » — périmètre un peu plus large que le seul
    ``cov_m_proprietaire``, assumé tel quel plutôt que recalculé). On reprend ce montant (0 pour les locataires et
    colocataires, sans valeur imposée) plutôt que ``s11q05`` (valeur déclarée brute, échelle implausible : médiane
    700 000 FCFA/mois, bien au-dessus de la médiane du loyer réellement payé ``s11q06`` – 15 000 FCFA/mois — non
    retenue). Répartition individuelle : par tête (``/hhsize``), même convention que ``cov_i_conso``.
    """
    s11 = table(dossier, "s11_me_civ2021", ["grappe", "menage", "vague", "s11q04"])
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

    wel = table(dossier, "ehcvm_welfare_civ2021", ["hhid", "hhsize"])
    mw = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    loyer_total = mw["hhid"].map(loyer_impute_menage).fillna(0.0)
    rev_i_loyers_imputes = (loyer_total / mw["hhsize"].astype("float64")).to_numpy()
    return cov_m_proprietaire, rev_i_loyers_imputes


def autoconsommation(dossier, demo):
    """``rev_i_autoconsommation`` depuis ``ehcvm_conso`` (alimentaire, ``modep`` = ``"Autoconso"``).

    ``s07b`` ne porte que des quantités d'autoconsommation (``s07bq04``), sans valorisation monétaire directe (pas
    de prix unitaire dans cette table). ``ehcvm_conso`` porte déjà la valeur monétisée par la Banque mondiale
    (``depan`` annuel, poste ``food/bev``, ``inclus`` = 1, déjà dans ``dtot``), pour 7 791/12 965 ménages ; 0 pour
    les autres (aucune autoconsommation alimentaire déclarée). Répartition par tête (``/hhsize``), comme le loyer
    imputé et ``cov_i_conso``.
    """
    auto_menage = _agreger_conso_par_menage(dossier, "Autoconso", coicop="food/bev")
    wel = table(dossier, "ehcvm_welfare_civ2021", ["hhid", "hhsize"])
    mw = demo[["hhid"]].merge(wel, on="hhid", how="left", validate="m:1")
    total = mw["hhid"].map(auto_menage).fillna(0.0)
    return (total / mw["hhsize"].astype("float64")).to_numpy()


def independants(dossier, demo):
    """``rev_i_independants_taxe``/``rev_i_independants_Ntaxe`` depuis s10 (entreprises non agricoles).

    Par entreprise (``s10b``, une ligne par entreprise, 14 506 lignes pour 12 965 ménages — 1 541 ménages en ont
    plus d'une) : chiffre d'affaires du dernier mois d'activité (``s10q46`` + ``s10q48`` + ``s10q50`` — vente en
    l'état, produits transformés, services) moins charges du même mois (``s10q47`` + ``s10q49`` + ``s10q51`` +
    ``s10q52`` + ``s10q53`` + ``s10q54``), annualisé par le nombre de mois d'activité dans les 12 derniers mois
    (``s10q59``, 12 si manquant et entreprise active ``s10q58`` = « Oui », sinon 0), puis net de la patente
    (``s10q55``) et des autres impôts/taxes (``s10q56``) payés dans les 12 derniers mois (ces deux variables sont
    déjà annuelles, lues telles quelles, pas de x12). Règle taxe/non taxe (proxy, comme pour l'ENV2015, faute de
    distinction directe dans le questionnaire) : taxe si l'entreprise a un NIF (``s10q30`` = « Oui ») OU est
    enregistrée au Registre de Commerce (``s10q31`` = « Oui ») OU a payé une patente positive (``s10q55`` > 0) ;
    non taxe sinon. Attribution à l'individu : propriétaire 1 de l'entreprise (``s10q15__0``, numéro de membre du
    ménage) ; le propriétaire 2 éventuel (``s10q15__1``) n'est pas crédité (limite documentée, ``s10q15__1``
    n'est d'ailleurs jamais renseigné quand ``s10q15__0`` manque). Entreprises sans propriétaire identifié :
    exclues (comptabilisées comme non appariées dans le test) ; 7 700/7 749 de ces lignes sont des créneaux de
    roster vides (``s10q58`` NaN, montants nuls, aucune perte réelle, 1 seule exception à 6 037 FCFA négligeable) ;
    les 49 restantes ont un ``s10q15__0`` renseigné mais absent d'``ehcvm_individu`` du même ménage (7 hors plage
    du nombre de membres, 42 probablement mal codées ou individus sortis du ménage) : perte réelle, non
    rattachable faute d'un code fiable, −93,2 Md FCFA pondérés (22/12/2026, diagnostic non corrigé faute de règle
    fiable).

    Correction des marges aberrantes (22/12/2026, diagnostic sur les composantes de chaque entreprise extrême) :
    1 665/14 506 entreprises ont une marge annuelle négative (899 944 personnes pondérées), dont 122 (poids
    253 905 personnes-entreprises, contribution −1 625 Md sur un total négatif de −2 401 Md, soit 68 %) ont
    ``|net_annuel| > 2 × dtot`` (consommation annuelle du ménage propriétaire) : un déficit d'exploitation ne peut
    dépasser durablement les moyens du ménage qui l'encaisse, ce seuil sépare donc un déficit plausible (charges un
    peu supérieures au CA d'un mois, souvent petite activité) d'une incohérence (ex. grappe 45/ménage 3 : charges
    mensuelles 28,3 M FCFA, 7× le CA du même mois, annualisées en −295 M, 74× la consommation du ménage). Les
    libellés Stata de ``s10q46``-``s10q54`` confirment tous « pendant le dernier mois où l'entreprise a fonctionné »
    (le ×nb_mois du code est donc correct, pas une confusion d'unité dans la formule) : l'anomalie est dans la
    DÉCLARATION (une charge très supérieure au CA du mois, mois atypique ou erreur de saisie côté charges), pas
    dans le calcul. Les do-files TaxIneq n'offrent pas de règle transposable telle quelle : ``corriger_revenu``
    (``revenus.py`` de wt-civ-data, ENV2015) ne s'applique qu'à des revenus DÉCLARÉS directement (``i1a``…``i12a``)
    et remplace l'aberrant par la MÉDIANE DU LOGARITHME (donc toujours positive) — inadapté ici, cela effacerait le
    signe d'un vrai déficit. La seule règle du do-file pour une marge CALCULÉE (``inc_marge_agri_hh`` = ventes −
    charges agricoles) est de SUPPRIMER purement les négatives (``drop if inc_marge_agri_hh<0``,
    ``1b-gen-inc-data.do`` l. ~200-215) : inapplicable ici (l'utilisateur demande explicitement de garder les
    déficits plausibles, pas de les supprimer par principe). Règle retenue (nouvelle, documentée, à discuter) :
    plafond (floor) symétrique ``net_annuel = max(net_annuel, -2 × dtot_ménage)`` — ne touche que les 122 cas
    extrêmes (41 côté taxé, 81 côté non taxé), laisse inchangés les 1 543 autres déficits. Effet : total pondéré
    ``rev_i_independants_taxe`` passe de −351,7 Md à +461,7 Md FCFA ; ``rev_i_independants_Ntaxe`` de 1 484,5 Md à
    1 912,5 Md.

    Plafond des marges positives (22/12/2026, :data:`PLAFOND_POSITIF_CONSO`, k = 10 écrit avant calcul) : 11
    entreprises au-delà de 10 × dtot ; taxés 461,7 → 455,5 Md, non taxés 1 912,5 → 1 828,8 Md.
    """
    b = table(dossier, "s10b_me_civ2021",
              ["grappe", "menage", "vague", "s10q15__0", "s10q46", "s10q47", "s10q48", "s10q49", "s10q50",
               "s10q51", "s10q52", "s10q53", "s10q54", "s10q55", "s10q56", "s10q58", "s10q59", "s10q30", "s10q31"])
    wel = table(dossier, "ehcvm_welfare_civ2021", ["grappe", "menage", "vague", "dtot"])

    def z(colonne):
        return b[colonne].astype("float64").fillna(0.0)

    revenu_mensuel = z("s10q46") + z("s10q48") + z("s10q50") \
        - z("s10q47") - z("s10q49") - z("s10q51") - z("s10q52") - z("s10q53") - z("s10q54")
    actif = b["s10q58"] == "Oui"
    nb_mois = b["s10q59"].astype("float64")
    nb_mois = nb_mois.where(nb_mois.notna(), np.where(actif, 12.0, 0.0))
    net_annuel = revenu_mensuel * nb_mois - z("s10q55") - z("s10q56")

    dtot = b[["grappe", "menage", "vague"]].merge(wel, on=["grappe", "menage", "vague"], how="left")["dtot"]
    dtot = dtot.astype("float64").to_numpy()
    net_annuel = borner_par_conso(net_annuel.to_numpy(), dtot, "independants_2021")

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


def _marge_attribuee(ids, ventes_items, charges_menage, demo):
    """Règle commune cultures/élevage/pêche : ``marge_menage`` = somme des ventes monétaires (``ventes_items``,
    liste de ``(vente, numind_proprietaire)`` alignés sur leur table source) moins ``charges_menage`` (série
    indexée par ``ids``, agrégée au niveau ménage faute d'identification individuelle des charges dans tous les
    modules EHCVM). Attribution au prorata de la part de chaque individu dans les ventes du ménage ; à parts
    égales entre les membres (``/hhsize``, comme ``cov_i_conso``) pour les ménages à charges positives mais sans
    vente identifiée. Rend ``(montants alignés sur demo, n_menages_avec_vente, n_menages_sans_vente)``.
    """
    # Total des ventes du ménage : TOUTES les lignes de vente (numérateur de l'attribution exclu si le
    # propriétaire manque, mais le dénominateur/la marge du ménage portent sur la vente entière, comme pour s16).
    frames_total = []
    frames_attribuable = []
    for vente, numind in ventes_items:
        t = vente.to_frame("vente").reset_index()
        t.columns = ids + ["vente"]
        frames_total.append(t.groupby(ids)["vente"].sum())
        t2 = t.copy()
        t2["numind"] = numind
        t2 = t2[t2["vente"] != 0].dropna(subset=["numind"]).copy()
        t2["numind"] = t2["numind"].astype("int64")
        frames_attribuable.append(t2.groupby(ids + ["numind"])["vente"].sum().reset_index())
    ventes_menage_total = pd.concat(frames_total, axis=1).sum(axis=1).rename("ventes_menage").reset_index() \
        if frames_total else pd.DataFrame(columns=ids + ["ventes_menage"])
    ventes_i = pd.concat(frames_attribuable).groupby(ids + ["numind"])["vente"].sum().reset_index() \
        if frames_attribuable else pd.DataFrame(columns=ids + ["numind", "vente"])

    menages = charges_menage.rename("charges_menage").reset_index().merge(
        ventes_menage_total, on=ids, how="outer"
    ).fillna(0.0)
    menages["marge_menage"] = menages["ventes_menage"] - menages["charges_menage"]

    jointe = ventes_i.merge(menages[ids + ["marge_menage", "ventes_menage"]], on=ids, how="left")
    jointe["part"] = np.where(jointe["ventes_menage"] > 0, jointe["vente"] / jointe["ventes_menage"], 0.0)
    jointe["marge_individu"] = jointe["part"] * jointe["marge_menage"]
    par_individu = jointe.groupby(ids + ["numind"])["marge_individu"].sum().reset_index()

    cles = demo[ids + ["numind"]].drop_duplicates()
    jointure = cles.merge(par_individu, on=ids + ["numind"], how="left")
    # BUG CORRIGÉ (22/12/2026, hérité du lot 3) : ``demo`` porte une ligne par INDIVIDU ; dropna_duplicates("hhid")
    # AVANT le comptage réduisait chaque ménage à une seule ligne et donnait toujours taille=1, donc la marge par
    # tête n'était jamais divisée (chaque membre recevait la marge ENTIÈRE du ménage). Comptage correct :
    # ``groupby`` directement sur ``demo`` (sans dédoublonner), qui compte bien les individus par ménage.
    hhsize = demo.groupby(ids).size().rename("taille").reset_index()

    sans_vente = menages[(menages["ventes_menage"] == 0) & (menages["charges_menage"] > 0)]
    sans_vente = sans_vente.merge(hhsize, on=ids, how="left")
    sans_vente["marge_par_tete"] = sans_vente["marge_menage"] / sans_vente["taille"]
    jointure = jointure.merge(sans_vente[ids + ["marge_par_tete"]], on=ids, how="left")
    montants = jointure["marge_individu"].fillna(jointure["marge_par_tete"]).fillna(0.0).to_numpy()
    return montants, int((menages["ventes_menage"] > 0).sum()), len(sans_vente)


def cultures(dossier, demo):
    """``rev_i_agricoles`` (volet cultures, s16) : ventes moins charges, voir :func:`_marge_attribuee`.

    Ventes (``s16d``, une ligne par culture récoltée) : ``s16dq06`` (montant tiré de la vente du produit) +
    ``s16dq10`` (revenu de la vente des résidus de la culture), déjà monétaires. Charges (``s16b``, une ligne par
    type d'intrant) : ``s16bq09c`` (valeur totale de l'intrant acheté), déjà monétaire, agrégée au ménage (``s16b``
    n'identifie pas l'individu qui supporte la charge). Attribution : ``s16dq07`` (« qui contrôle le revenu de
    cette vente ? »).
    """
    ids = ["grappe", "menage", "vague"]
    d = table(dossier, "s16d_me_civ2021", ids + ["s16dq06", "s16dq07", "s16dq10"])
    b = table(dossier, "s16b_me_civ2021", ids + ["s16bq09c"])
    vente = (d["s16dq06"].astype("float64").fillna(0.0) + d["s16dq10"].astype("float64").fillna(0.0))
    vente.index = pd.MultiIndex.from_frame(d[ids])
    numind = d["s16dq07"].to_numpy()
    charges_menage = (
        b["s16bq09c"].astype("float64").fillna(0.0).groupby([b["grappe"], b["menage"], b["vague"]]).sum()
    )
    return _marge_attribuee(ids, [(vente, numind)], charges_menage, demo)


def elevage(dossier, demo):
    """``rev_i_agricoles`` (volet élevage, s17) : ventes monétaires moins charges monétaires, même règle
    d'attribution que les cultures (voir :func:`_marge_attribuee`). Une ligne de ``s17`` par espèce/ménage.

    Ventes monétaires retenues (libellés Stata vérifiés), chacune avec son propre propriétaire déclaré :
    animaux sur pied (``s17q13`` brut moins ``s17q14`` frais de transport/commission/taxes de cette vente,
    propriétaire ``s17q15__0``) ; viande après abattage (``s17q21``, ``s17q22__0``) ; peaux (``s17q26``,
    ``s17q27__0``) ; lait (``s17q35`` montant moyen par jour × ``s17q30`` nombre de mois de production × 30 jours
    — convention, aucune variable ne donne le nombre de jours de vente lui-même, ``s17q36__0``) ; œufs (``s17q46``
    montant moyen par mois × ``s17q43`` nombre de mois, ``s17q47__0``). Charges monétaires (aucun propriétaire
    dans le questionnaire, agrégées au ménage comme ``s16b``) : achat d'animaux (``s17q09``), charges espèces de
    production de viande (``s17q24a``), aliments achetés (``s17q51`` × ``s17q50`` mois), eau (``s17q55`` ×
    ``s17q54`` mois), vaccination (``s17q57``), déparasitage (``s17q59``), soins (``s17q61``).

    **Charges en nature exclues** (``s17q24b`` production de viande, ``s17q52`` aliments produits par le ménage
    lui-même) : ce ne sont pas des sorties de caisse, ce choix évite de doublement compter l'autoconsommation
    d'intrants déjà saisie par ailleurs (``rev_i_autoconsommation``) ; non soustraites de la marge monétaire,
    reportées pour information seulement (34,3 M FCFA non pondérés, 1 639 lignes).
    """
    ids = ["grappe", "menage", "vague"]
    cols = ["s17q13", "s17q14", "s17q15__0", "s17q21", "s17q22__0", "s17q24a", "s17q26", "s17q27__0",
            "s17q30", "s17q35", "s17q36__0", "s17q43", "s17q46", "s17q47__0", "s17q09",
            "s17q50", "s17q51", "s17q54", "s17q55", "s17q57", "s17q59", "s17q61"]
    s17 = table(dossier, "s17_me_civ2021", ids + cols)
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
    return _marge_attribuee(ids, ventes_items, charges_menage, demo)


def peche(dossier, demo):
    """``rev_i_agricoles`` (volet pêche, s18_1 à s18_5) : ventes monétaires moins charges monétaires, même
    règle d'attribution (voir :func:`_marge_attribuee`). Structure (libellés Stata vérifiés) : ``s18_1``
    identifie qui pêche dans le ménage et les mois de saison (non utilisé ici) ; ``s18_2`` (licences, 7 lignes
    par ménage) et ``s18_3`` (une ligne par ménage : ouvriers ``s18q10``, glace ``s18q11``, carburant
    ``s18q12``, entretien de pirogue ``s18q13``) portent les charges monétaires, SANS propriétaire — agrégées au
    ménage, comme l'élevage et les cultures. ``s18_4`` (saison haute, ``s18q19`` montant reçu de la vente de la
    saison, propriétaire ``s18q19a__0``) et ``s18_5`` (saison basse, ``s18q25``/``s18q25a__0``) portent les
    ventes, une ligne par espèce fréquente (7 par ménage), montant déjà total pour la saison (pas de variable de
    fréquence à appliquer). Secteur marginal : 88 ménages vendeurs, charges monétaires 8,8 M FCFA non pondérés.
    """
    ids = ["grappe", "menage", "vague"]
    s18_2 = table(dossier, "s18_2_me_civ2021", ids + ["s18q08"])
    s18_3 = table(dossier, "s18_3_me_civ2021", ids + ["s18q10", "s18q11", "s18q12", "s18q13"])
    s18_4 = table(dossier, "s18_4_me_civ2021", ids + ["s18q19", "s18q19a__0"])
    s18_5 = table(dossier, "s18_5_me_civ2021", ids + ["s18q25", "s18q25a__0"])

    def z(t, colonne):
        return t[colonne].astype("float64").fillna(0.0)

    licences = z(s18_2, "s18q08").groupby([s18_2["grappe"], s18_2["menage"], s18_2["vague"]]).sum()
    charges3 = (z(s18_3, "s18q10") + z(s18_3, "s18q11") + z(s18_3, "s18q12") + z(s18_3, "s18q13"))
    charges3.index = pd.MultiIndex.from_frame(s18_3[ids])
    charges_menage = licences.add(charges3, fill_value=0.0)

    vente_haute = z(s18_4, "s18q19")
    vente_haute.index = pd.MultiIndex.from_frame(s18_4[ids])
    vente_basse = z(s18_5, "s18q25")
    vente_basse.index = pd.MultiIndex.from_frame(s18_5[ids])
    ventes_items = [(vente_haute, s18_4["s18q19a__0"].to_numpy()), (vente_basse, s18_5["s18q25a__0"].to_numpy())]
    return _marge_attribuee(ids, ventes_items, charges_menage, demo)


def agricoles(dossier, demo):
    """``rev_i_agricoles`` : somme des trois volets — cultures (s16, voir :func:`cultures`), élevage (s17, voir
    :func:`elevage`) et pêche (s18, voir :func:`peche`) — chacun construit par la même règle d'attribution
    (:func:`_marge_attribuee`). Rend ``(montants, n_menages_avec_vente_cultures, n_menages_sans_vente_cultures)``
    pour compatibilité avec le test existant ; utiliser :func:`cultures`/:func:`elevage`/:func:`peche`
    directement pour le détail par composante.
    """
    m_cultures, n_avec, n_sans = cultures(dossier, demo)
    m_elevage, _, _ = elevage(dossier, demo)
    m_peche, _, _ = peche(dossier, demo)
    return m_cultures + m_elevage + m_peche, n_avec, n_sans


def transferts_prives_recus(dossier, demo):
    """``rev_i_autres_transferts`` depuis s13_2 (versements reçus, voir docstring du module).

    Rend ``(montants alignés sur demo, lignes à bénéficiaire renseigné, lignes non appariées à un individu du
    périmètre)``.
    """
    s13 = table(dossier, "s13_2_me_civ2021", ["grappe", "menage", "vague", "s13q11", "s13q22a", "s13q22b"])
    s13 = s13.dropna(subset=["s13q11"]).copy()
    s13["numind"] = s13["s13q11"].astype("int64")
    facteur = s13["s13q22b"].astype("string").map(FREQUENCE_PAR_AN)
    s13["montant_annuel"] = s13["s13q22a"].astype("float64").fillna(0.0) * facteur.fillna(1.0)
    wel = table(dossier, "ehcvm_welfare_civ2021", ["grappe", "menage", "vague", "dtot"])
    dtot = s13[["grappe", "menage", "vague"]].merge(wel, on=["grappe", "menage", "vague"], how="left")["dtot"]
    s13["montant_annuel"] = borner_par_conso(s13["montant_annuel"].to_numpy(),
                                             dtot.astype("float64").to_numpy(),
                                             "transferts_prives_2021", plancher=False)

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


FICHIER_BAREMES_TRANSFERTS = "baremes_transferts_publics_civ_2021.csv"
LIBELLES_S15 = {  # code du questionnaire (section 15, programmes 01-11) -> début du libellé dans la collection
    1: "Don de céréales", 2: "Don de farines", 3: "Don de nourriture pour les élèves", 4: "Nourriture contre travail",
    5: "Supplément alimentaire", 6: "Travaux publics à haute intensité", 7: "Transferts en cash",
    8: "Programme de prise en charge des femmes", 9: "Soins pour les enfants", 10: "Soutien à cause de la COVID",
    11: "Don de moustiquaire", 12: "12", 13: "13", 14: "14",
}


def baremes_transferts_publics():
    """Barèmes 2021 des programmes s15 (une ligne par code, traitement, montant, source, preuve).

    Source : ``public-policy-guides/cote-divoire`` ``docs/notes/ceq-baremes-2021-s15.md`` (synthèse du 21/12/2026,
    rangs de preuve). Seuls les programmes ``traitement == "impute"`` entrent dans ``rev_i_transferts_publics`` ;
    les transferts en nature (cantines, santé, moustiquaires) relèvent d'un autre fichier que ``inc_harm``.
    """
    return pd.read_csv(Path(__file__).parent / "parametres" / FICHIER_BAREMES_TRANSFERTS)


def _s15_beneficiaires(dossier, demo):
    """Lignes s15 « bénéficié au cours des 12 derniers mois » (``s15q05`` = Oui) du périmètre, avec le code."""
    s15 = table(dossier, "s15_me_civ2021",
                ["grappe", "menage", "vague", "s15q01", "s15q05", "s15q07", "s15q08__0", "s15q08__1", "s15q08__2",
                 "s15q08__3", "s15q09", "s15q10a", "s15q10b"])
    categories = list(s15["s15q01"].cat.categories)
    for code, debut in LIBELLES_S15.items():
        if not str(categories[code - 1]).startswith(debut):
            raise ValueError(f"s15q01 : la modalité {code} est « {categories[code - 1]} », attendu « {debut}… »")
    s15["code"] = s15["s15q01"].cat.codes.astype("int64") + 1
    s15 = s15[s15["s15q05"] == "Oui"]
    menages = demo[["grappe", "menage", "vague"]].drop_duplicates()
    return s15.merge(menages, on=["grappe", "menage", "vague"], how="inner")


def transferts_publics(dossier, demo):
    """``rev_i_transferts_publics`` : barème 2021 × bénéficiaires DÉCLARÉS dans s15 (pas de calage).

    s15 ne porte aucun montant : seuls le bénéfice (``s15q05``), le niveau (``s15q07`` ménage/individu), les
    bénéficiaires (``s15q08__0-3``), le nombre de réceptions (``s15q09``) et la durée (``s15q10a/b``). Règles
    (barèmes et sources : :func:`baremes_transferts_publics`) :

    - 07 transferts en cash (PFSP) : 36 000 FCFA × nombre de réceptions ``s15q09`` plafonné à 4 (paiement
      trimestriel ; forfait de sortie ignoré ; réceptions manquantes comptées 1) ;
    - 10 soutien COVID-19 : 75 000 FCFA par ménage, une fois ;
    - 06 HIMO : 55 000 FCFA × durée en mois (``s15q10b`` = Mois ; en jours : /30), plafonnée à 6 ; barème 2021
      non lu (lu fin 2020 et 2023, identique) ;
    - 04 nourriture contre travail : 0 (inactif en 2021) ; 01-02 céréales : exclus (barème PAM prévu, application
      2021 non établie) ; 05 : indécidable ; 03, 08, 09, 11 : en nature, hors ``inc_harm`` ; 12-14 : sans libellé.

    Attribution : programme déclaré au niveau du ménage, ou individuel sans bénéficiaire renseigné → chef de
    ménage ; individuel (07, 10) → montant du ménage partagé à parts égales entre les bénéficiaires listés ;
    HIMO → montant plein à chaque participant listé. Sous-déclaration forte (bénéficiaires pondérés contre
    effectifs administratifs : :func:`couverture_transferts_publics`) : AUCUN calage ici, choix à trancher.

    Rend ``(montants alignés sur demo, lignes s15 imputées avec leur code et leur montant de ménage)``.
    """
    return imputer_transferts_publics(_s15_beneficiaires(dossier, demo), baremes_transferts_publics(), demo)


def imputer_transferts_publics(s15, baremes, demo):
    """Corps de :func:`transferts_publics`, partagé avec 2018 : ``s15`` aux noms de questions et aux codes 2021
    (``code``, ``s15q07``, ``s15q08__0-3``, ``s15q09``, ``s15q10a/b`` avec l'unité « Jour »), ``baremes`` à
    colonne ``code_s15`` en codes 2021. Mêmes règles d'unités et d'attribution."""
    baremes = baremes.set_index("code_s15")
    imputes = baremes.index[baremes["traitement"] == "impute"]
    s15 = s15[s15["code"].isin(imputes)].copy()

    unitaire = s15["code"].map(baremes["montant_unitaire"]).astype("float64")
    plafond = s15["code"].map(baremes["plafond_unites"]).astype("float64")
    receptions = s15["s15q09"].astype("float64").fillna(1.0)
    duree_mois = np.where(s15["s15q10b"].astype("string") == "Jour", s15["s15q10a"].astype("float64") / 30.0,
                          s15["s15q10a"].astype("float64"))
    duree_mois = pd.Series(duree_mois, index=s15.index).fillna(1.0)
    unites = np.select(
        [s15["code"] == 7, s15["code"] == 10, s15["code"] == 6],
        [receptions, pd.Series(1.0, index=s15.index), duree_mois],
        default=np.nan,
    )
    s15["montant"] = unitaire * np.minimum(unites, plafond)

    colonnes_ind = [f"s15q08__{i}" for i in range(4)]
    cle = ["grappe", "menage", "vague"]
    individus = demo[cle + ["numind"]].assign(_ok=1)
    lignes = []
    for idx, ligne in s15.iterrows():
        listes = [int(ligne[c]) for c in colonnes_ind if pd.notna(ligne[c])]
        if ligne["s15q07"] == "Individu" and listes:
            part = ligne["montant"] if ligne["code"] == 6 else ligne["montant"] / len(listes)
            lignes += [(ligne["grappe"], ligne["menage"], ligne["vague"], n, part) for n in listes]
        else:
            lignes.append((ligne["grappe"], ligne["menage"], ligne["vague"], None, ligne["montant"]))
    attrib = pd.DataFrame(lignes, columns=cle + ["numind", "montant"])

    chefs = demo.loc[demo["cov_i_lien_cm"] == 1, cle + ["numind"]]
    au_chef = attrib["numind"].isna()
    attrib.loc[au_chef, "numind"] = attrib[au_chef].drop(columns="numind").merge(
        chefs, on=cle, how="left", validate="m:1")["numind"].to_numpy()
    attrib = attrib.merge(individus, on=cle + ["numind"], how="left")
    orphelins = attrib["_ok"].isna()
    if orphelins.any():  # bénéficiaire listé absent du périmètre : rendu au chef, jamais perdu
        LOG.info("transferts publics : %d bénéficiaires listés hors périmètre, montant rendu au chef",
                 int(orphelins.sum()))
        attrib.loc[orphelins, "numind"] = attrib[orphelins].drop(columns=["numind", "_ok"]).merge(
            chefs, on=cle, how="left", validate="m:1")["numind"].to_numpy()
    agg = attrib.groupby(cle + ["numind"])["montant"].sum().reset_index()
    agg["numind"] = agg["numind"].astype(demo["numind"].dtype)
    jointure = demo[cle + ["numind"]].merge(agg, on=cle + ["numind"], how="left", validate="1:1")
    return jointure["montant"].fillna(0.0).to_numpy(), s15[cle + ["code", "montant"]]


def couverture_transferts_publics(dossier, demo):
    """Bénéficiaires déclarés (ménages pondérés) et montant imputé pondéré par programme s15, face aux effectifs
    et dépenses administratifs 2021 de :func:`baremes_transferts_publics` (taux de couverture de l'enquête)."""
    s15 = _s15_beneficiaires(dossier, demo)
    poids = demo[["grappe", "menage", "vague", "pond_i"]].drop_duplicates(["grappe", "menage", "vague"])
    s15 = s15.merge(poids, on=["grappe", "menage", "vague"], how="left", validate="m:1")
    baremes = baremes_transferts_publics().set_index("code_s15")
    out = s15.groupby("code").agg(lignes=("pond_i", "size"), menages_ponderes=("pond_i", "sum"))
    out = baremes[["programme", "traitement", "effectif_admin_2021", "unite_effectif_admin",
                   "depense_admin_2021"]].join(out, how="left")
    montant, lignes = transferts_publics(dossier, demo)
    lignes = lignes.merge(poids, on=["grappe", "menage", "vague"], how="left", validate="m:1")
    out["montant_impute_pondere"] = (lignes["montant"] * lignes["pond_i"]).groupby(lignes["code"]).sum()
    out["couverture_effectif"] = out["menages_ponderes"] / out["effectif_admin_2021"]
    out["couverture_depense"] = out["montant_impute_pondere"] / out["depense_admin_2021"]
    return out, float((montant * demo["pond_i"]).sum())


def construire():
    """Construit le tableau individuel (premier lot : identifiants/démographie, consommation, salariés/pensions,
    transferts privés reçus)."""
    dossier = verifier()
    demo = demographie(dossier)
    cov_m_conso, cov_i_conso = consommation(dossier, demo)

    s05 = table(dossier, "s05_me_civ2021",
                ["grappe", "menage", "vague", "membres__id", "s05q01", "s05q02", "s05q03", "s05q04", "s05q05",
                 "s05q06", "s05q07", "s05q08", "s05q09", "s05q10", "s05q11", "s05q12", "s05q13", "s05q14"])
    s05 = s05.rename(columns={"membres__id": "numind"})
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


# --- Consommation par produit (``TaxeIneq_prdt_CIV``) -----------------------------------------------------------

FICHIER_CORRESPONDANCE = "correspondance_ehcvm2021_env2015.csv"
SOURCES_ACHATS_DURABLES = ("s12", "conso")
DURABLES = (75, 119)  # exp_equip_K1..K45 de l'ENV 2015 (do-file 1d, l. 716)


def correspondance():
    """Table ``(source, codpr, modep) -> prod_id`` ENV 2015 (775 lignes, méthode et justification par ligne).

    ``source`` = ``ehcvm_conso`` (codpr × modep de ``ehcvm_conso``) ou ``s12`` (articles de la section 12, biens
    durables). ``prod_id`` vide = sans équivalent dans la nomenclature ENV 2015 (exclu du fichier produits ; voir
    ``methode``/``justification``). Construite le 22/12/2026 (libellés relus ligne à ligne, trois rattachements
    restaurant/alcool corrigés à la relecture) ; double codage non fait.
    """
    from importlib.resources import files

    c = pd.read_csv(files("openfisca_cote_d_ivoire.data.parametres") / FICHIER_CORRESPONDANCE,
                    dtype={"codpr": "string", "modep": "string"}, keep_default_na=False, na_values={"prod_id": [""]})
    c["modep"] = c["modep"].replace("", pd.NA)
    return c


def produits(dossier, demo, achats_durables="s12"):
    """``TaxeIneq_prdt_CIV`` : une ligne par ménage × ``prod_id`` ENV 2015 (``hh_id``, ``prod_id``, ``depense``,
    ``bien_durable``), dépense annuelle en FCFA, lignes nulles retirées (comme l'ENV, do-file 1d l. 709).

    Le ``prod_id`` ENV porte à la fois le produit et le mode d'acquisition pour l'alimentaire (achat
    ``exp_food_M<i>``, don reçu ``exp_food_gift_M<i>``, autoconsommation ``exp_autoconso_M<i>``) : il est donné par
    le couple ``(codpr, modep)`` de ``ehcvm_conso`` (``depan``, annuel). Les valeurs d'usage des biens durables
    (``modep`` = « Valeur usage BD ») n'ont pas d'équivalent : l'ENV prend les achats.

    ``achats_durables`` (achats de biens durables, ``prod_id`` 75-119) :

    - ``"s12"`` (défaut, comme l'ENV : inventaire K, ``k4`` si ``k3`` = 1) : articles de la section 12 possédés
      depuis moins d'un an (``s12q07`` = 0), valeur d'acquisition ``s12q08`` ; les achats de durables de
      ``ehcvm_conso`` (lignes ``inclus`` = 0) sont alors écartés pour ne pas compter deux fois ;
    - ``"conso"`` : achats des 12 derniers mois de ``ehcvm_conso`` (``inclus`` = 0, postes plus agrégés, montants
      plus élevés : voiture 92,0 contre 79,5 Md, moto 108,8 contre 39,3, téléphone 66,5 contre 35,5, pondérés) ; s12
      écartée.

    Rien n'est retiré en silence : chaque ligne source écartée est comptée dans :func:`retraits_produits` (même
    calcul), et le total retiré est journalisé.
    """
    prdt, retraits = _produits_et_retraits(dossier, demo, achats_durables)
    LOG.info("TaxeIneq_prdt_CIV (EHCVM 2021, achats_durables=%s) : %d lignes gardées ; retraits : %s", achats_durables,
             len(prdt), ", ".join(f"{r.motif} {r.lignes} lignes / {r.montant:,.0f} FCFA"
                                  for r in retraits.groupby("motif", as_index=False)[["lignes", "montant"]].sum()
                                  .itertuples()))
    return prdt


def retraits_produits(dossier, demo, achats_durables="s12"):
    """Lignes sources écartées du fichier produits, par motif et par produit source : ``source``, ``codpr``,
    ``modep``, ``motif``, ``lignes``, ``montant`` (FCFA, non pondéré), ``montant_pondere`` (FCFA × ``hhweight``).

    Motifs : ``sans_equivalent`` (pas de prod_id ENV, voir la justification de la correspondance) ;
    ``durables_autre_source`` (achats de durables pris dans l'autre source, pour ne pas compter deux fois) ;
    ``hors_perimetre`` (ménage absent de ``ehcvm_welfare``) ; pour s12 : ``s12_non_possede`` (``s12q02`` ≠ oui), ``s12_possede_un_an_ou_plus`` (pas un achat de l'année ; le montant est la valeur d'acquisition,
    pour information), ``s12_age_manquant`` (``s12q07`` manquant), ``s12_valeur_manquante`` (moins d'un an, ``s12q08``
    manquant) ; ``depense_nulle`` (somme nulle par ménage × prod_id, comme l'ENV).
    """
    return _produits_et_retraits(dossier, demo, achats_durables)[1]


def _compter(df, motif, montant, source, poids="hhweight"):
    if df.empty:
        return None
    t = df.assign(_m=df[montant].astype("float64").fillna(0.0))
    t["_mp"] = t["_m"] * t[poids].astype("float64")
    cles = ["codpr"] + (["modep"] if "modep" in t.columns else [])
    g = t.groupby(cles, dropna=False, observed=True).agg(lignes=("_m", "size"), montant=("_m", "sum"),
                                                         montant_pondere=("_mp", "sum")).reset_index()
    if "modep" not in g.columns:
        g["modep"] = pd.Series(pd.NA, index=g.index, dtype="string")
    return g.astype({"codpr": "string", "modep": "string"}).assign(source=source, motif=motif)


def _produits_et_retraits(dossier, demo, achats_durables):
    if achats_durables not in SOURCES_ACHATS_DURABLES:
        raise ValueError(f"achats_durables doit valoir {SOURCES_ACHATS_DURABLES}, pas {achats_durables!r}")
    corr = correspondance()
    menages = demo[["hhid", "hh_id"]].drop_duplicates("hhid")
    retraits = []

    conso = table(dossier, "ehcvm_conso_civ2021", ["hhid", "codpr", "modep", "depan", "hhweight"])
    conso = conso.assign(codpr=conso["codpr"].astype("string"), modep=conso["modep"].astype("string"))
    dedans = conso["hhid"].isin(menages["hhid"])
    retraits.append(_compter(conso[~dedans], "hors_perimetre", "depan", "ehcvm_conso"))
    conso = conso[dedans].merge(corr.loc[corr["source"] == "ehcvm_conso", ["codpr", "modep", "prod_id"]],
                                on=["codpr", "modep"], how="left", validate="m:1", indicator=True)
    if (conso["_merge"] != "both").any():
        raise ValueError("couples (codpr, modep) absents de la correspondance : "
                         f"{conso.loc[conso['_merge'] != 'both', ['codpr', 'modep']].drop_duplicates().head()}")
    sans = conso["prod_id"].isna()
    retraits.append(_compter(conso[sans], "sans_equivalent", "depan", "ehcvm_conso"))
    conso = conso[~sans]
    durable = conso["prod_id"].between(*DURABLES)
    if achats_durables == "s12":
        retraits.append(_compter(conso[durable], "durables_autre_source", "depan", "ehcvm_conso"))
        conso = conso[~durable]
    lignes = [conso[["hhid", "prod_id", "depan", "hhweight"]].rename(columns={"depan": "depense"})]

    s12 = table(dossier, "s12_me_civ2021", ["grappe", "menage", "vague", "s12q01", "s12q02", "s12q07", "s12q08"])
    s12 = s12.assign(codpr=s12["s12q01"].astype("string"))
    wel = table(dossier, "ehcvm_welfare_civ2021", ["hhid", "grappe", "menage", "vague", "hhweight"])
    s12 = s12.merge(wel, on=["grappe", "menage", "vague"], how="left", validate="m:1")
    hors = s12["hhid"].isna() | ~s12["hhid"].isin(menages["hhid"])
    retraits.append(_compter(s12[hors].assign(hhweight=s12.loc[hors, "hhweight"].fillna(0.0)), "hors_perimetre",
                             "s12q08", "s12"))
    s12 = s12[~hors]
    possede = s12["s12q02"].astype("string") == "oui"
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


def construire_produits(achats_durables="s12"):
    """Fichier produits seul (``TaxeIneq_prdt_CIV``) depuis la collection."""
    dossier = verifier()
    return produits(dossier, demographie(dossier), achats_durables)
