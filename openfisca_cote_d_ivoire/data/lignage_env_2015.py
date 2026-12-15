"""Lignage des fichiers TaxIneq produits à partir de l'ENV 2015 : une déclaration par colonne.

Les fichiers préparent l'ENV 2015 pour être injectée dans openfisca-ceq-afrique-ouest. Pour chaque colonne : l'étape
qui la calcule, les variables qu'elle lit (dérivées du graphe de son étape), les variables du modèle qu'elle alimente
(``data_ceq_correspondence`` d'openfisca-ceq-afrique-ouest), la trace du do-file TaxIneq de départ (racine : dossier
``do`` du projet TaxIneq) et son statut de vérification contre les fichiers Stata livrés. Rendu :
``python -m openfisca_cote_d_ivoire.data lignage``.

Quatre étapes, un graphe chacune : 1a (``menages.py`` : ``hhdata2015``, ``indata2015``), 1b (``revenus.py`` :
``indinc2015``), 1c (``consommation.py`` : ``all_consowide_hhdata``), 1d (``ceq.py`` : les deux fichiers CEQ). Une
colonne calculée en 1d a pour entrées les colonnes des fichiers 1a, 1b, 1c qu'elle lit (les colonnes de 1a que 1d
réécrit portent le suffixe ``_1a``, voir ``ceq.RENOMMEES``) ; une colonne reprise telle quelle de 1a, 1b ou 1c a pour
étape le nœud de cette étape et pour entrées ses variables brutes (sections de l'ENV ``WB.*``, fichiers apurés
``AFD.*``). Le fichier de l'alimentation (``aliment_apureT.dta``) manquait lors du portage : les colonnes qui en
dépendent sont vérifiées conditionnellement aux valeurs du run (statut ``conditionnelle``).
"""

from openfisca_cote_d_ivoire.data import ceq, consommation, menages, revenus
from openfisca_cote_d_ivoire.data._lignage import Colonne, Lignage

REVENUS = "TaxeIneq_inc_harm_CIV.dta"
CONSOMMATION = "TaxeIneq_prdt_CIV.dta"
DO = "01-prepare-data-civ/1d-gen-ceq-data.do"
MODULES = {"1a": menages, "1b": revenus, "1c": consommation, "1d": ceq}
ALIMENTATION = (
    "dépenses alimentaires (all_consowide_hhdata du run, data/micro/CIV/wip) et autoconsommation individuelle "
    "(fichier livré) reprises du run : aliment_apureT.dta absent lors du portage, son traitement n'est pas comparé"
)
DEPENDANTES_ALIMENTATION = {"rev_i_autoconsommation", "rev_i_autres_transferts", "rev_i_agricoles",
                            "cov_m_conso", "cov_m_conso_incl_equipement", "cov_i_conso"}

MODELE = "openfisca-ceq-afrique-ouest"
VARIABLES_DU_MODELE = {
    "hh_id": "household_id",
    "pers_id": "person_id",
    "pond_i": "person_weight",
    "cov_i_lien_cm": "household_role_index",
    "rev_i_autoconsommation": "autoconsumption",
    "rev_i_autres": "other_income",
    "rev_i_autres_transferts": "gifts_sales_durables",
    "rev_i_loyers_imputes": "imputed_rent",
    "rev_i_agricoles": "revenu_agricole",
    "rev_i_independants_Ntaxe": "revenu_informel_non_salarie",
    "rev_i_independants_taxe": "revenu_non_salarie",
    "rev_i_salaires_formels": "salaire",
    "rev_i_salaires_informels": "revenu_informel_salarie",
    "cov_i_categorie_CGU": "categorie_cgu",
    "cov_i_cadre": "cadre",
    "cov_i_classe_frequente": "eleve_enseignement_niveau",
    "cov_i_secteur_formel_informel": "secteur_formel",
    "cov_i_secteur_activite": "secteur_activite",
    "cov_i_secteur_calage": "secteur_calage",
    "cov_i_secteur_publique_prive": "secteur_public",
    "cov_i_statut_matrimonial": "statut_marital",
    "cov_m_urbain_rural": "urbain",
    "cov_i_type_ecole": "eleve_enseignement_public",
    "rev_i_autres_revenus_capital": "autres_revenus_du_capital",
    "rev_i_locatifs": "revenu_locatif",
    "rev_i_pensions": "pension_retraite",
    "rev_i_transferts_publics": "direct_transfers",
}
"""Colonne des revenus harmonisés -> variable d'openfisca-ceq-afrique-ouest (``data_ceq_correspondence``)."""

# --- source de chaque entrée, par étape ---

SOURCES_1A = {
    "strate_enquete": "WB.section_0", "b05_region": "WB.section_0", "b06_departemen": "WB.section_0",
    "b07_souspref": "WB.section_0", "milieu": "WB.section_0",
    "pond_moyen": "WB.section_a", "a1": "WB.section_a", "a2": "WB.section_a", "a4aimput": "WB.section_a",
    "a16": "WB.section_a", "a19": "WB.section_a", "hhid": "WB.section_a",
    "a03aa": "AFD.baseindividu.vf", "a03mm": "AFD.baseindividu.vf", "a03jj": "AFD.baseindividu.vf",
    "eb3b": "WB.section_eb", "eb4": "WB.section_eb", "eb12c": "WB.section_eb", "eb2a_nombranchactiv": "WB.section_eb",
    "ligne_eb": "WB.section_eb",
    "f3b_codentreprise": "AFD.actgenrevenu", "libelles_f3b": "AFD.actgenrevenu",
    "indep_regime_fiscal": "AFD.actgenrevenu",
    "dq14": "WB.section_d", "dq15": "WB.section_d",
}
TABLES = {
    "menages": "1a.hhdata2015", "individus": "1a.indata2015",
    "table_aliment": "AFD.aliment_apureT", "table_alimentation": "WB.section_m|AFD.aliment_apureT",
    "table_elevage": "AFD.elevage", "table_elevages_suite": "AFD.elevages_suite",
    "table_culture_suite": "AFD.culture_suite",
    "section_o": "WB.section_o", "section_la": "WB.section_la", "section_lb": "WB.section_lb",
    "section_lc": "WB.section_lc", "section_ld": "WB.section_ld", "section_le": "WB.section_le",
    "section_lf": "WB.section_lf", "section_lg": "WB.section_lg", "section_ko": "WB.section_ko",
}
COLONNES_1B = set(revenus.cibles(True))
COLONNES_1C = {"exp_rent", "hosownship", "cov_m_conso", "cov_m_conso_incl_equipement"}


def _source(etape, entree):
    """Nom d'entrée du graphe d'une étape -> ``SOURCE:variable``."""
    if entree in TABLES:
        source = TABLES[entree]
    elif etape == "1a":
        source = SOURCES_1A[entree]
    elif etape == "1b":
        source = "AFD.baseindividu.vf"
    elif etape == "1d":
        if entree in COLONNES_1B:
            source = "1b.indinc2015"
        elif entree in COLONNES_1C:
            source = "1c.all_consowide_hhdata"
        else:
            source = "1a.indata2015"
    else:
        raise KeyError(entree)
    return f"{source}:{entree}"


def revenu(nom, ligne, motif, etape="1d", noeud=None, **autres):
    """Colonne des revenus harmonisés : étape = nœud du graphe de ``etape``, entrées = sa tranche amont."""
    noeud = noeud or nom
    module = MODULES[etape]
    if nom in DEPENDANTES_ALIMENTATION:
        autres.setdefault("statut", "conditionnelle")
        autres.setdefault("condition", ALIMENTATION)
    return Colonne(
        REVENUS,
        nom,
        f"{module.__name__}:{noeud}",
        autres.pop("statut", "verifiee"),
        reference=f"{DO}:{ligne}",
        motif=motif,
        entrees=tuple(_source(etape, e) for e in module.GRAPHE.entrees_de(noeud)),
        cibles=(f"{MODELE}:{VARIABLES_DU_MODELE[nom]}",) if nom in VARIABLES_DU_MODELE else (),
        **autres,
    )


def reprise(nom, etape, noeud=None, **autres):
    """Colonne calculée en 1a, 1b ou 1c et reprise telle quelle par 1d (``keep … cov_i_* cov_m_*``)."""
    note = f"calculée à l'étape {etape}, reprise telle quelle"
    return revenu(nom, 147, "keep hh_id pers_id pond_i", etape, noeud, note=note, **autres)


def produit(nom, ligne, motif, entrees, **autres):
    """Colonne de la consommation par ménage et produit (mise en long dans ``ceq.construire``)."""
    return Colonne(CONSOMMATION, nom, "openfisca_cote_d_ivoire.data.ceq:construire", autres.pop("statut", "verifiee"),
                   reference=f"{DO}:{ligne}", motif=motif, entrees=entrees, **autres)


LIGNAGE = Lignage(
    [
        # --- identifiants, poids, ménage ---
        revenu("hh_id", 134, "tostring hh_id"),
        revenu("pers_id", 135, "replace pers_id = hh_id + pers_id"),
        revenu("pond_i", 139, "ren weight pond_i", note="poids du ménage, moyenne arrondie des pond (A-8, D-6)"),
        revenu("cov_m_taille", 76, "ren hhsize cov_m_taille"),
        revenu("cov_m_region", 77, "ren district cov_m_region"),
        revenu("cov_m_urbain_rural", 87, "replace cov_m_urbain_rural = 2"),
        revenu("cov_m_proprietaire", 145, "ren cov_m_hosownship cov_m_proprietaire"),
        reprise("cov_m_conso", "1c", "consommation"),
        reprise("cov_m_conso_incl_equipement", "1c", "consommation"),
        revenu("cov_i_conso", 185, "g cov_i_conso =  cov_m_conso / cov_m_taille"),
        # --- covariables individuelles ---
        reprise("cov_i_age", "1b"),
        reprise("cov_i_sexe", "1b"),
        reprise("cov_i_lien_cm", "1b"),
        reprise("cov_i_statut_matrimonial", "1b"),
        reprise("cov_i_chomage", "1b"),
        reprise("cov_i_inactif", "1b"),
        reprise("cov_i_no_mere", "1a"),
        reprise("cov_i_no_pere", "1a"),
        reprise("cov_i_classe_frequente", "1a"),
        revenu("cov_i_type_ecole", 90, "replace cov_i_type_ecole = 2"),
        revenu("cov_i_cadre", 92, "replace cov_i_cadre   = cov_i_cadre +1"),
        reprise("cov_i_categorie_CGU", "1a"),
        # --- secteurs ---
        revenu("cov_i_secteur_formel_informel", 88, "replace cov_i_secteur_formel_informel = 2"),
        revenu("cov_i_secteur_publique_prive", 89, "replace cov_i_secteur_publique_prive = 2"),
        revenu("cov_i_secteur_calage", 70, "replace cov_i_secteur_calage =. if rev_i_act1==."),
        revenu("cov_i_secteur_activite", 56, 'g cov_i_secteur_activite = "agricoles"'),
        # --- revenus ---
        revenu("rev_i_salaires_formels", 16, "g rev_i_salaires_formels = rev_i_act1",
               note="catégories non exclusives (D-2)"),
        revenu("rev_i_salaires_informels", 25, "gen rev_i_salaires_informels = rev_i_act1"),
        revenu("rev_i_independants_taxe", 17, "g rev_i_independants_taxe = rev_i_act1",
               note="catégories non exclusives (D-2)"),
        revenu("rev_i_independants_Ntaxe", 18, "g rev_i_independants_Ntaxe = rev_i_act1"),
        revenu("rev_i_agricoles", 179, "replace rev_i_agricoles = rev_i_agricoles_2 if rev_m_tot ==0"),
        revenu("rev_i_autres", 27, "egen rev_i_autres = rowtotal("),
        revenu("rev_i_pensions", 30, "ren rev_i_pension rev_i_pensions"),
        revenu("rev_i_locatifs", 82, "ren rev_i_loyers rev_i_locatifs"),
        revenu("rev_i_autres_revenus_capital", 32, "ren rev_i_interest rev_i_autres_revenus_capital"),
        revenu("rev_i_transferts_publics", 33, "ren rev_i_grant rev_i_transferts_publics"),
        revenu("rev_i_autres_transferts", 186, "replace rev_i_autres_transferts = cov_i_conso if rev_m_tot == 0"),
        revenu("rev_i_autoconsommation", 35, "ren rev_i_autocons rev_i_autoconsommation"),
        revenu("rev_i_loyers_imputes", 48, "gen rev_i_loyers_imputes = exp_rent/hhsize"),
        # --- consommation par produit ---
        produit("hh_id", 707, "reshape long depense, i(hh_id) j(prod_id)", ("hh_id",)),
        produit("prod_id", 714, "destring prod_id", ("PARAMETRE.produits_env_2015:PRODUITS",)),
        produit("depense", 709, "drop if depense==0",
                ("PARAMETRE.produits_env_2015:PRODUITS", "1c.all_consowide_hhdata:variable"),
                statut="conditionnelle", condition=ALIMENTATION,
                note="une colonne de all_consowide_hhdata par produit (PRODUITS.variable)"),
        produit("bien_durable", 716, "g bien_durable = (75<=prod_id & prod_id<=119)", ("prod_id",)),
    ]
)
