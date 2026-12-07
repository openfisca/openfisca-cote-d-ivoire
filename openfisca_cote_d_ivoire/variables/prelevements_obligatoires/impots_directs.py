from openfisca_core.model_api import *
from openfisca_cote_d_ivoire.entities import *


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
    label = "Impôts sur le rveenu payés par le ménage"

    def formula(household, period):
        impot_general_revenu_individu = household.members('impot_general_revenu', period)
        impot_traitements_salaires_individu = household.members('impot_traitements_salaires', period)
        impot_revenu_foncier_individu = household.members('impot_revenu_foncier', period)
        impot_revenu_creances_individu = household.members('impot_revenu_creances', period)
        return household.sum(
            impot_general_revenu_individu
            + impot_traitements_salaires_individu
            + impot_revenu_foncier_individu
            + impot_revenu_creances_individu
            )


class impot_general_revenu(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt général sur le revenu"

    def formula(person, period, parameters):
        nombre_de_parts = person.household('nombre_de_parts', period)
        salaire_imposable = person('salaire_imposable', period)
        abattement = parameters(period).prelevements_obligatoires.impot_revenu.abattement
        bareme = parameters(period).prelevements_obligatoires.impot_revenu.bareme
        impot_general_revenu = nombre_de_parts * bareme.calc(
            salaire_imposable * abattement / nombre_de_parts
            )
        return impot_general_revenu

    def formula_2024_01_01(person, period):
        # L'IGR sur salaires est supprimé : fusionné dans l'ITS (ordonnance n° 2023-719).
        return person.empty_array()


class impot_traitements_salaires(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Impôt sur les traitements et salaires (ITS, pensions et rentes viagères comprises)"
    reference = "Ordonnance n° 2023-719 du 13 septembre 2023, art. 119 bis du CGI ; note DGI n° 00026 du 3 janvier 2024"

    def formula_2024_01_01(person, period, parameters):
        # Calcul mensuel puis annualisation (12 × impôt mensuel).
        p = parameters(period).prelevements_obligatoires.impot_revenu
        pension = person('pension_retraite', period) / 12
        base = (
            person('salaire_imposable', period) / 12
            + max_(pension - p.abattement_pension_its, 0)
            )
        impot_brut = p.bareme_its.calc(base)
        ricf = p.ricf.calc(person.household('nombre_de_parts', period))
        impot_net = max_(impot_brut - ricf, 0)
        reduction_retraite = (
            (person('age', period) > p.reduction_retraites_its.age_minimum_exclusif)
            * (person('pension_retraite', period) > 0)
            )
        impot_net = impot_net * (1 - reduction_retraite * p.reduction_retraites_its.taux)
        return 12 * impot_net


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
            )
