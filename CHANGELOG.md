# Changelog

### 1.1.1

* Amélioration technique.
* Détails :
  - Mise à jour du verrou `uv.lock` (correctifs de sécurité) : OpenFisca-Core 46.1.1, pytest 9.2.0, pyarrow 25.0.1, OpenFisca-CEQ 2.0.1, OpenFisca-Survey-Manager 6.7.1.

### 1.1.0

* Ajout.
* Périodes concernées : à partir du 01/01/2024.
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/`, `variables/prelevements_obligatoires/impots_directs.py`.
* Détails :
  - Ajoute l'impôt sur les traitements et salaires (ITS, ordonnance n° 2023-719 du 13 septembre 2023, art. 119 bis du CGI ; note DGI n° 00026 du 3 janvier 2024) : variable `impot_traitements_salaires`, barème `bareme_its`, réduction pour charges de famille `ricf`, abattement des pensions (320 000 F par mois) et réduction de 75 % pour les retraités de plus de 70 ans.
  - `impot_general_revenu` vaut 0 à partir de 2024 (fusionné dans l'ITS) ; `impot_revenu` et `salaire_net_a_payer` incluent l'ITS.
  - Limites : barème trimestriel non modélisé ; impôt sur salaire (IS) et contribution nationale (CN) n'étaient pas modélisés.

### 1.0.0

* Amélioration technique. **Rupture de compatibilité** : Python 3.11 ou plus récent, OpenFisca-Core 43 ou plus récent.
* Détails :
  - Empaquetage par `pyproject.toml` (hatchling) au lieu de `setup.py` ; `uv.lock` versionné.
  - Intégration continue par GitHub Actions (Python 3.11 et 3.12, versions minimale et maximale d'OpenFisca-Core : ruff, pytest, tests YAML, contrôle de version et de CHANGELOG, déploiement PyPI) au lieu de CircleCI.
  - Lint par ruff au lieu de flake8 et autopep8 ; yamllint d'OpenFisca-Tunisie ; tests YAML conformes (booléens en minuscules).
  - `CoteDIvoireSurveyScenario` porté sur `ReformScenario` d'OpenFisca-Survey-Manager 6 (fichiers Stata lus par pandas) ;
    `input_data_builder` lit `openfisca_survey_manager.paths`.
  - Tests nécessitant les données d'enquête (Stata, agrégats, CEQ) : ignorés explicitement (`pytest.skip`) quand les données sont absentes.
  - `test_aggregates.py` : correction d'une erreur de syntaxe (`formel_informel == ` sans valeur, lu comme `== 1`) et suppression de `pkg_resources`.
  - Extras : `survey` (OpenFisca-Survey-Manager, pandas, scipy, python-slugify), `ceq` (openfisca-ceq >= 1.0.1), `dev`.

### 0.9.7 [#XX](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/XX)

* Amélioration technique.
* Détails :
  - Utilise une version non buggée de openfisca-survey-manager

### 0.9.6 [#44](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/44)

* Amélioration technique.
* Détails :
  - Amélioration de la création des bases d'entrée
  - Création d'embryon de test d'agrégats

### 0.9.5 [#43](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/43)

* Changement mineur.
* Détails :
  - Vérifie la validité des périodes des données d'entrée


### 0.9.4 [#41](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/41)

* Amélioration technique.
  - Utilise version non bugguée de openfisca-survey-manager (0.24)

### 0.9.3 [#40](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/40)

* Amélioration technique.
  - Adapte aux nouvelles version de openfisca-survey-manager (0.23)

### 0.9.2 [#39](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/39)

* Amélioration technique.
  - Adapte aux nouvelles version de openfisca-core (34.20) et openfisca-survey-manager (0.20)

### 0.9.1 [#29](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/29)

* Amélioration technique.
  - Utilise ConfigParser au lieu de SafeConfigParser (fix #20)

## 0.9.0 [#27](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/27)

* Évolution du système socio-fiscal.
* Périodes concernées : toutes.
* Zones impactées : `weights`.
* Détails:
  - Ajoute household_weights
  - Ajoute person_weights
  - Ajoute test avec chargement du framework CEQ

## 0.8.0 [#24](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/24)

* Évolution du système socio-fiscal.
* Périodes concernées : toutes.
* Zones impactées : `revenus`.
* Détails:
  - Ajoute revenus_activites_secondaires
  - Ajoute pension
  - Ajoute revenus_locatifs
  - Ajoute interets_dividendes
  - Ajoute bourses_transfers
  - Ajoute aide_monetaire_autre_menage
  - Ajoute aide_non_monetaire_autre_menage
  - Ajoute autre_revenus_individuels
  - Ajoute revenus_complementaires_elevage
  - Ajoute revenus_complementaires_miel
  - Ajoute auto_consommation

## 0.7.0 [#XX](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/XX)

* Évolution du système socio-fiscal.

  - Ajoute `nombre_de_parts`

### 0.6.1 [#15](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/15)

* Amélioration technique.
  - Ajout de tests
  - Retire les teest python2

## 0.6.0 [#7](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/7)

* Amélioration technique.
  - Début de chargement des données

### 0.5.1 - [#6](https://github.com/openfisca/openfisca-cote-d-ivoire/pull/6)

* Technical change
  - Utilisation de la version core 25.2.2
  - Utilisatation de pytest au lieu de nose
  - Configure CircleCI
