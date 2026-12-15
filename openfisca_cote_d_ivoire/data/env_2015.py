"""Fichiers de l'Enquête sur le niveau de vie des ménages (ENV) 2015 lus par la préparation des données.

Deux dossiers, comme dans le projet TaxIneq : ``WB`` (sections de l'enquête diffusées par la Banque mondiale) et
``AFD`` (fichiers apurés transmis à l'AFD). Les données sont sous licence et ne sont jamais dans le dépôt : leurs
chemins sont donnés à la commande.

Alimentation : ``Section M.dta`` est ``aliment_apureT.dta`` (INS) dont quelques colonnes inutiles ont été retirées
(``20160107_ENV15_sectionbysection.do`` de l'INS). Seul ``aliment_apureT.dta`` est exigé ; ``Section M.dta`` est
lu à sa place pour les dépenses s'il est présent, comme dans le do-file. Aucun des deux n'a été disponible pour
vérifier la réplique : le code qui les lit est porté du do-file sans comparaison au fichier livré (voir CHANGELOG).
"""

from pathlib import Path

from openfisca_cote_d_ivoire.data._stata import f32

FICHIERS_WB = [
    "Section 0.dta",
    "Section A.dta",
    "Section D.dta",
    "Section EB.dta",
    "Section K&O.dta",
    "Section La.dta",
    "Section Lb.dta",
    "Section Lc.dta",
    "Section Ld.dta",
    "Section Le.dta",
    "Section Lf.dta",
    "Section Lg.dta",
    "Section O.dta",
]
FICHIERS_AFD = [
    "actgenrevenu.dta",
    "aliment_apureT.dta",
    "baseindividu.vf.dta",
    "culture_suite.dta",
    "elevage.dta",
    "elevages_suite.dta",
]
ALIMENTATION_WB = "Section M.dta"
ALIMENTATION_AFD = "aliment_apureT.dta"

# master.do : global correct_nbrday (nombre de jours travaillés retenu pour les revenus journaliers aberrants)
CORRECT_NBRDAY = 104


class FichiersAbsents(FileNotFoundError):
    pass


def verifier(wb, afd, alimentation=True):
    """Arrête avec la liste des fichiers absents. Sans ``alimentation``, le fichier de l'alimentation n'est pas exigé
    (préparation partielle, réservée aux tests)."""
    attendus = [Path(wb) / f for f in FICHIERS_WB] + [Path(afd) / f for f in FICHIERS_AFD]
    if not alimentation:
        attendus = [c for c in attendus if c.name != ALIMENTATION_AFD]
    absents = [str(c) for c in attendus if not c.is_file()]
    if absents:
        raise FichiersAbsents("Fichiers de l'ENV 2015 absents :\n  " + "\n  ".join(absents))


def fichier_alimentation(wb, afd):
    """``Section M.dta`` s'il est présent, sinon ``aliment_apureT.dta`` dont il est tiré."""
    section_m = Path(wb) / ALIMENTATION_WB
    return section_m if section_m.is_file() else Path(afd) / ALIMENTATION_AFD


def hhid(table):
    """``gen hhid = hh1*1000 + hh2`` (variable ``float``)."""
    return f32(table["hh1"] * 1000 + table["hh2"])
