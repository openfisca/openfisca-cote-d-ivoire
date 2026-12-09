from openfisca_core.model_api import *
from openfisca_cote_d_ivoire.entities import *

from openfisca_cote_d_ivoire import calculs_salaires


class impots_directs(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Impôts directs payés par le ménage"

    def formula(household, period):
        return household("impot_revenu", period)


class impot_revenu(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Impôts sur le revenu payés par le ménage"

    def formula(household, period):
        impot_general_revenu_individu = household.members('impot_general_revenu', period)
        impot_traitements_salaires_individu = household.members('impot_traitements_salaires', period)
        impot_revenu_foncier_individu = household.members('impot_revenu_foncier', period)
        impot_revenu_creances_individu = household.members('impot_revenu_creances', period)
        contribution_nationale_individu = household.members('contribution_nationale', period)
        return household.sum(
            impot_general_revenu_individu
            + impot_traitements_salaires_individu
            + contribution_nationale_individu
            + impot_revenu_foncier_individu
            + impot_revenu_creances_individu
            )


class impot_general_revenu(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt général sur le revenu (IGR) retenu sur les salaires"
    reference = "Art. 243-4° du CGI ancien ; DGI, Impôts et taxes en Côte d'Ivoire, édition 2022, 2.1.3, p. 20-21 du PDF"

    def formula(person, period, parameters):
        # Base de la source : R = [80 % B - (IS + CN)] x 85 %, B = salaire brut. Les cotisations
        # sociales obligatoires ne sont pas déductibles ; les versements volontaires de retraite
        # (déductibles dans la limite de 6 %) ne sont pas modélisés.
        nombre_de_parts = person.household('nombre_de_parts', period)
        p = parameters(period).prelevements_obligatoires
        base = calculs_salaires.base_igr(person('salaire_brut', period), p)
        return calculs_salaires.igr(base, nombre_de_parts, p)

    def formula_2024_01_01(person, period):
        # L'IGR sur salaires est supprimé : fusionné dans l'ITS (ordonnance n° 2023-719).
        return person.empty_array()


class impot_traitements_salaires(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur les traitements et salaires (avant 2024 : impôt sur les salaires, IS ; à partir de 2024 : ITS, pensions et rentes viagères comprises)"
    reference = [
        "Avant 2024 : impôt sur les salaires (IS), art. 115 et suivants du CGI ; DGI, Impôts et taxes en Côte d'Ivoire, édition 2022, 2.1.1, p. 18 du PDF",
        "À partir de 2024 : ordonnance n° 2023-719 du 13 septembre 2023, art. 119 bis du CGI ; note DGI n° 00026 du 3 janvier 2024",
        ]

    def formula(person, period, parameters):
        # Avant 2024 : impôt sur les salaires (IS) = 1,5 % de 80 % du brut (salaires seuls ; les
        # pensions, aussi soumises à l'IS, ne sont pas modélisées).
        p = parameters(period).prelevements_obligatoires
        return calculs_salaires.impot_salaires(person('salaire_brut', period), p)

    def formula_2024_01_01(person, period, parameters):
        # Calcul mensuel puis annualisation (12 × impôt mensuel).
        p = parameters(period).prelevements_obligatoires
        pension = person('pension_retraite', period) / 12
        base = (
            person('salaire_imposable', period) / 12
            + max_(pension - p.impot_revenu.abattement_pension_its, 0)
            )
        impot_net = calculs_salaires.its_mensuel(base, person.household('nombre_de_parts', period), p)
        reduction = p.impot_revenu.reduction_retraites_its
        reduction_retraite = (
            (person('age', period) > reduction.age_minimum_exclusif)
            * (person('pension_retraite', period) > 0)
            )
        impot_net = impot_net * (1 - reduction_retraite * reduction.taux)
        return 12 * impot_net


class contribution_nationale(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Contribution nationale (CN) retenue sur les salaires"
    reference = "Loi n° 62-61 du 16 février 1962 ; DGI, Impôts et taxes en Côte d'Ivoire, édition 2022, 2.1.2, p. 19-20 du PDF ; FMI SCR 98/46, p. 43-44 du PDF"

    def formula(person, period, parameters):
        # Barème mensuel appliqué à 80 % du brut mensuel (salaire mensuel supposé constant).
        p = parameters(period).prelevements_obligatoires
        return calculs_salaires.contribution_nationale(person('salaire_brut', period), p)

    def formula_2024_01_01(person, period):
        # Fusionnée dans l'ITS (ordonnance n° 2023-719).
        return person.empty_array()


class impot_revenu_creances(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur le revenu des créances"

    def formula(person, period, parameters):
        taux = parameters(period).prelevements_obligatoires.impot_revenu.creances.taux
        return taux * person('autres_revenus_du_capital_brut', period)


class impot_revenu_foncier(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur le revenu foncier (IRF)"

    def formula(person, period, parameters):
        taux = parameters(period).prelevements_obligatoires.impot_revenu.foncier
        return taux * person('revenu_foncier_brut', period)


class salaire_net_a_payer(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaire net à payer"

    def formula(person, period, parameters):
        return (
            person('salaire_imposable', period)
            - person('impot_general_revenu', period)
            - person('impot_traitements_salaires', period)
            - person('contribution_nationale', period)
            )
