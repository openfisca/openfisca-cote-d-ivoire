
from openfisca_core.model_api import *
from openfisca_cote_d_ivoire.entities import *


class salaire(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaires et Traitements tirés d'une activité formelle (activité principale)"


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Salaires et traitements brut tirés d'une activité formelle"


class revenus_activites_secondaires(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Tous les revenus tirés des activités secondaires"


class pension_retraite(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Pension de retraite"


class revenu_locatif(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu tiré de la location de propriétés"


# Règle (roadmap, 26/12/2026) : les revenus sont des ENTRÉES fournies par l'injecteur de l'enquête ; les impôts
# indirects (TVA, droits de douane) sont calculés par le cadre CEQ (openfisca-ceq-afrique-ouest). Les revenus
# ci-dessous sont donc déclarés comme entrées (valeur par défaut nulle). En mode inversion (défaut), les versions
# brutes sont remplacées par des formules (inversion.py) qui partent des revenus nets.


class autres_revenus_du_capital(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus des capitaux (créances, intérêts), nets de l'impôt sur le revenu des créances"


class revenu_non_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu non salarié (indépendants du secteur formel)"


class autres_revenus_du_capital_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus des capitaux bruts (entrée en calcul direct)"


class revenu_foncier_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu locatif (foncier) brut (entrée en calcul direct)"


class revenu_non_salarie_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenu non salarié brut (entrée en calcul direct)"


class interets_dividendes(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus sous formes d'intérêt ou de dividendes"


class bourses_transfers(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus sous formes ou de transferts directs émis par l'état (hors pension) ou des ONG/OI"


class aide_monetaire_autre_menage(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Aide monétaire provenant d'autres ménages"


class aide_non_monetaire_autre_menage(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Aide non-monétaire provenant d'autres ménages"


class autre_revenus_individuels(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Revenus individuels différents de ceux déjà listés dans l'enquête"


class revenus_complementaires_elevage(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Revenus tirés de la vente de produits d'elevage"


class revenus_complementaires_miel(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Revenus tirés de la vente d'autres produits agricoles"


class autoconsommation(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    label = "Revenus estimés à partir des denrées consommées produites."
