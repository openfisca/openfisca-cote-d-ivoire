"""Transferts monétaires publics aux ménages : barèmes appliqués à des bénéficiaires donnés en entrée.

Le modèle ne cible pas les bénéficiaires (critères de pauvreté du registre social, listes du comité du FSS,
sélection des jeunes THIMO) : la qualité de bénéficiaire et la durée de versement sont des entrées, à imputer
depuis l'enquête ménages (EHCVM, section 15) ou depuis les effectifs publiés.
"""

from openfisca_core.model_api import *
from openfisca_cote_d_ivoire.entities import *


class pfsp_beneficiaire(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    label = "Ménage bénéficiaire du Programme des filets sociaux productifs (PFSP) dans l'année"


class pfsp_nombre_trimestres(Variable):
    value_type = int
    default_value = 4
    entity = Household
    definition_period = YEAR
    label = "Nombre de transferts trimestriels du PFSP reçus dans l'année"


class pfsp_transferts_trimestriels(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Transferts trimestriels du PFSP reçus dans l'année"
    unit = "currency"

    def formula_2017_01_01(household, period, parameters):
        p = parameters(period).prestations.filets_sociaux_productifs
        return (
            household("pfsp_beneficiaire", period)
            * min_(max_(household("pfsp_nombre_trimestres", period), 0), 4)
            * p.transfert_trimestriel
            )


class pfsp_sortie_dans_annee(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    label = "Ménage sortant du PFSP dans l'année (fin du cycle de trois ans)"


class pfsp_forfait_sortie(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Forfait de sortie du PFSP versé dans l'année"
    unit = "currency"

    def formula_2020_01_01(household, period, parameters):
        p = parameters(period).prestations.filets_sociaux_productifs
        return household("pfsp_sortie_dans_annee", period) * p.forfait_sortie


class soutien_covid_beneficiaire(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    label = "Ménage vulnérable bénéficiaire du transfert d'urgence du Fonds spécial de solidarité COVID-19 dans l'année"


class soutien_covid_transfert(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Transfert d'urgence du Fonds spécial de solidarité COVID-19 reçu dans l'année"
    reference = "Rapport d'activités du FSS COVID-19, décembre 2021 : versements en 2020 et 2021 seulement"
    unit = "currency"
    end = "2021-12-31"

    def formula_2020_01_01(household, period, parameters):
        p = parameters(period).prestations.soutien_covid_19
        return household("soutien_covid_beneficiaire", period) * p.transfert_menage


class thimo_jours_travailles(Variable):
    value_type = int
    entity = Person
    definition_period = YEAR
    label = "Jours de travail rémunérés au titre des travaux à haute intensité de main-d'œuvre (THIMO) dans l'année"


class thimo_remuneration(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Rémunération des THIMO perçue dans l'année"
    unit = "currency"

    def formula_2012_01_01(person, period, parameters):
        p = parameters(period).prestations.travaux_himo
        return max_(person("thimo_jours_travailles", period), 0) * p.remuneration_journaliere


class transferts_monetaires_publics(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Transferts monétaires publics aux ménages (PFSP, FSS COVID-19)"
    reference = "THIMO exclus : rémunération d'un travail, classée en revenu d'activité"
    unit = "currency"

    def formula(household, period):
        return (
            household("pfsp_transferts_trimestriels", period)
            + household("pfsp_forfait_sortie", period)
            + household("soutien_covid_transfert", period)
            )
