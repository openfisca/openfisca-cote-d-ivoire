import pandas as pd

from openfisca_core import periods
from openfisca_survey_manager.scenarios.reform_scenario import ReformScenario

from openfisca_cote_d_ivoire import CountryTaxBenefitSystem as CoteDIvoireTaxBenefitSystem


class CoteDIvoireSurveyScenario(ReformScenario):
    weight_variable_by_entity = dict(
        household = 'household_weight',
        person = 'person_weight',
        )

    def __init__(self, tax_benefit_system = None, baseline_tax_benefit_system = None,
            data = None, period = None, year = None):
        super(CoteDIvoireSurveyScenario, self).__init__()
        if period is None:
            period = year
        assert period is not None
        self.period = period
        self.year = year if year is not None else period

        if tax_benefit_system is None:
            tax_benefit_system = CoteDIvoireTaxBenefitSystem()
        if baseline_tax_benefit_system is not None:
            self.set_tax_benefit_systems(
                tax_benefit_systems = {"reform": tax_benefit_system, "baseline": baseline_tax_benefit_system},
                )
        else:
            self.set_tax_benefit_systems(tax_benefit_systems = {"baseline": tax_benefit_system})

        if data is None:
            return

        if 'stata_file_by_entity' in data:
            input_data_frame_by_entity = {
                entity: pd.read_stata(file_path)
                for entity, file_path in data.pop('stata_file_by_entity').items()
                }
            person_data_frame = input_data_frame_by_entity['person']
            person_data_frame['household_id'] = person_data_frame.id
            person_data_frame['person_id'] = person_data_frame.id
            person_data_frame['household_role_index'] = 0
            data['input_data_frame_by_entity_by_period'] = {
                periods.period(period): dict(person = person_data_frame),
                }

        period = periods.period(period)
        dataframe_variables = set()
        assert period in data['input_data_frame_by_entity_by_period'], "Period {} is not found in the data. Period(s) available(s) are {}".format(
            period, [str(key) for key in data['input_data_frame_by_entity_by_period'].keys()])
        for entity_dataframe in data['input_data_frame_by_entity_by_period'][period].values():
            if not isinstance(entity_dataframe, pd.DataFrame):
                continue
            dataframe_variables = dataframe_variables.union(set(entity_dataframe.columns))
        self.used_as_input_variables = list(
            set(tax_benefit_system.variables.keys()).intersection(dataframe_variables)
            )

        self.init_from_data(data = data)
