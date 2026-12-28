# Changelog

### 2.5.0

* Nouvelle fonctionnalité : imposition forfaitaire des petits contribuables non salariés formels (impôt synthétique jusqu'en 2020 ; taxes communale et d'État de l'entreprenant et impôt des microentreprises depuis 2021).
* Zones impactées : `parameters/prelevements_obligatoires/petits_contribuables/` (nouveau), `variables/prelevements_obligatoires/impots_directs.py`, `tests/formulas/petits_contribuables.yaml` (nouveau).
* Détails : impôt synthétique, CGI art. 75-80 (tarif art. 77, réduction de moitié des adhérents de centre de gestion agréé art. 80), barème dès 2000 (ordonnance n° 2000-252 ; date d'effet exacte non lue) ; régime de l'entreprenant (annexe fiscale à la loi n° 2020-972, art. 33, source secondaire DGI 2022) dès 2021 ; IME (CGI art. 71 bis) : 7 % en 2021, 6 % dès 2022 (annexe fiscale à la loi n° 2021-899, art. 1). Variables d'entrée `chiffre_affaires`, `adherent_cga`, `activite_commerciale` ; sorties `impot_synthetique`, `taxe_communale_entreprenant`, `taxe_etat_entreprenant`, `impot_microentreprises`, `impot_petits_contribuables`. Non branchées sur les agrégats du ménage.

### 2.4.9

* Correction d'un crash (métadonnées de paramètres).
* Zones impactées : `parameters/prelevements_obligatoires/impot_foncier/{ipf_productif_personnes_physiques,irf_entreprises,irf_personnes_physiques}.yaml`,
  `parameters/prelevements_obligatoires/impot_revenu/{abattement,abattement_igr,creances}.yaml`, `tests/test_metadata_references.py` (nouveau).
* Détails : onze références non citées contenaient « : » (deux-points puis espace) ; YAML les lisait comme un dictionnaire
  {début: suite}, et la construction de l'explorateur de paramètres (json-model) échouait. Elles sont mises entre guillemets,
  texte inchangé. Un test vérifie que toute entrée de `reference` ou `notes` est une chaîne ou un objet title/href/note.

### 2.4.8

* Amélioration technique (date et métadonnées d'un paramètre).
* Zones impactées : `parameters/prelevements_obligatoires/droits_enregistrement/droits_sociaux.yaml`.
* Détails : annexe fiscale 2016 lue (loi n° 2015-840 du 18 décembre 2015, et non du 28 ; art. 12, page imprimée 22) :
  elle crée l'art. 764 bis du CGI (1 % sur les cessions de droits sociaux). Date d'effet portée du 2016-01-01 au
  2016-01-04, jour fixé par la note de service DGI n° 4060 jointe à l'annexe (exécution trois jours francs après le
  JO du 31 décembre 2015). Valeur inchangée.

### 2.4.7

* Amélioration technique (suppression d'un paramètre inutilisé).
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/bareme_pwc.yaml` (supprimé).
* Détails : barème à 7 tranches (0 à 60 %) sans source, sans date (valeur depuis 1950) ni usage dans le code ; ses
  seuils sont ceux de l'IGR sur salaires de 1979, sans la tranche à 10 %. `bareme.yaml` porte le barème sourcé.

### 2.4.6

* Amélioration technique (métadonnées).
* Zones impactées : `parameters/prelevements_obligatoires/impot_foncier/` (`ipf_productif_personnes_physiques`,
  `irf_entreprises`, `irf_personnes_physiques`) et `parameters/prestations/soutien_covid_19/transfert_menage.yaml`.
* Détails : annexe fiscale 2014 (loi n° 2013-908, JORCI du 27 décembre 2013, p. 335) lue : ses art. 9 à 11 touchent
  au champ des impôts fonciers (art. 156 et 158 du CGI ; l'art. 11 soumet à l'IPF les immeubles bâtis productifs),
  aucun taux n'y est fixé ; référence ajoutée et documentation corrigée (la date de 2014 n'est pas celle des taux
  de l'IRF). COVID-19 : la date du 1er mai 2020 est dite date d'annonce. Aucune valeur ni formule touchée.

### 2.4.5

* Amélioration technique (métadonnées et une valeur de paramètre inutilisé).
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/` (`creances.yaml`, `abattement.yaml`,
  `abattement_igr.yaml`).
* Détails : (1) `creances.bons_et_obligations_tresor_*` (10 %, 5 %, sans source) : référencés à l'annexe fiscale
  2019 (loi n° 2018-984, art. 12, p. 41 du PDF), qui rappelle ces taux de l'art. 193-2° c du CGI puis abroge cet
  alinéa et exonère de l'IRC les intérêts des bons et obligations du Trésor souscrits par les personnes physiques
  (art. 236 ter) : valeur 0 au 2019-01-01 (date déduite du budget de la gestion 2019). Aucune variable n'emploie ces
  paramètres. (2) `abattement` (20 %) et `abattement_igr` (85 %) : la clôture au 2024-01-01 est référencée à
  l'ordonnance n° 2023-719 (art. 1 et 2) et à l'annexe fiscale 2025 (art. 16 A, p. 78 du PDF). Aucune formule
  touchée.

### 2.4.4

* Amélioration technique (métadonnées des paramètres).
* Zones impactées : 31 fichiers de `openfisca_cote_d_ivoire/parameters/` (droits d'enregistrement, impôt foncier,
  impôt sur le revenu, droits d'accises, prélèvements communautaires, TVA, prélèvements sociaux, SMIG,
  allocations familiales) et `creances.yaml`.
* Détails : (1) 30 paramètres à plusieurs dates de valeur : `metadata.reference` (liste) devient un dictionnaire
  indexé par la date de valeur que chaque référence atteste ; une référence qui atteste plusieurs valeurs est
  répétée sous chaque date. Aucune référence n'est rangée sous une première date
  conventionnelle (1950-01-01) : celles qui attestent cette première valeur sont indexées par la date attestée (note
  `attestee_le` de `metadata.notes`) ; pour la retraite (FMI 1986 : 1,2 %) et les accidents du travail (FMI 1986 :
  2,5 % unique, valeur par défaut sans source), la référence qui n'atteste pas la valeur saisie passe en
  `metadata.notes` sous 1950-01-01.
  (2) 3 taux de `creances.yaml` sans référence (comptes de dépôts à plus d'1 an) : référence au CGI, version 2026,
  art. 193-2° a (valeurs 10 %, 5 % et 1 % vérifiées). Aucune valeur, date de valeur ni formule touchée.

### 2.4.3

* Amélioration technique (métadonnées des paramètres).
* Zones impactées : 34 fichiers de `openfisca_cote_d_ivoire/parameters/` (droits d'enregistrement, impôt foncier,
  impôt sur le revenu, droits d'accises, prélèvements communautaires, TVA, prélèvements sociaux).
* Détails : (1) 14 `metadata.attestee_le` (refusées par openfisca-json-model) qui attestent la première valeur,
  appliquée par défaut depuis 1950, passées en `metadata.notes` sous cette première date
  (`attestee_le: <date> (…)`), forme lue par le socle des guides ; l'explorateur de paramètres se construit.
  (2) 20 références non datées de paramètres à une seule date de valeur indexées par cette date
  (`ppg-explorer fix --tier B --conventional-date 2008-01-01`), après un sondage de 23 cas contre les textes ;
  14 propositions écartées (dates conventionnelles, d'adoption ou de publication, références décrivant un état
  antérieur, ou loi non lue). Aucune valeur ni formule touchée.

### 2.4.2

* Amélioration technique (métadonnées des paramètres).
* Zones impactées : 9 fichiers de `openfisca_cote_d_ivoire/parameters/prelevements_obligatoires/` (droits
  d'enregistrement : associations, bail_duree_limitee, bail_illimite, fonds_commerce, immeubles_etranger, partage ;
  impôt sur le revenu : creances, foncier ; prélèvement de l'Union africaine).
* Détails : `metadata.attestee_le`, refusée par openfisca-json-model (l'explorateur de paramètres ne se construit pas),
  renommée `last_value_still_valid_on`, la clé OpenFisca du même fait, là où la date attestée n'est pas antérieure à la
  dernière valeur (`ppg-explorer fix --tier A`). Aucune valeur ni formule touchée.

### 2.4.1

* Amélioration technique (paramètres).
* Zones impactées : `openfisca_cote_d_ivoire/parameters/prelevements_obligatoires/impot_revenu/creances.yaml`
* Détails : CGI version 2026, art. 193-2° a : le taux des comptes de dépôts à 1 an au plus distingue les particuliers
  (13,5 %) des entreprises (16,5 %). Nouveau paramètre `comptes_de_depots_inferieur_a_1_an_particuliers` (13,5 %,
  `attestee_le: 2026-01-01`, date d'effet non établie, valeur appliquée depuis la date conventionnelle 2008-01-01) ;
  `comptes_de_depots_inferieur_a_1_an` est désormais décrit comme le taux des entreprises. Aucune formule ne lit ces
  taux : aucun résultat changé.

## 2.4.0

* Évolution technique (entrées du modèle).
* Zones impactées : `openfisca_cote_d_ivoire/variables/revenus.py`, `openfisca_cote_d_ivoire/tests/test_years.py`
* Détails : règle « revenus = entrées de l'injecteur ; impôts indirects = cadre CEQ » (décision du 26/12/2026). Nouvelles
  variables d'entrée `autres_revenus_du_capital` et `revenu_non_salarie` (nettes), et versions brutes
  `autres_revenus_du_capital_brut`, `revenu_foncier_brut`, `revenu_non_salarie_brut` déclarées en entrée pour le calcul
  direct (en inversion, elles restent calculées par `inversion.py`). `impots_indirects` (TVA et droits de douane calculés
  par openfisca-ceq-afrique-ouest) est exclu du balayage du modèle seul. Défauts déclarés retirés du test par année ; seul
  reste le défaut des taux fonciers et des créances avant 2008 (aucun texte en libre accès ne les date : notes du CGI
  art. 156 et 193 lues). Aucune valeur ni formule changée.

### 2.3.11

* Amélioration technique (tests).
* Zones impactées : `openfisca_cote_d_ivoire/tests/test_years.py`
* Détails : libellé corrigé : les paramètres `impot_revenu[foncier]` et `impot_revenu.creances[taux]` sont absents avant
  2008 (date conventionnelle 2008-01-01), et non avant 1989. Aucune valeur ni formule changée.

### 2.3.10

* Amélioration technique (tests).
* Zones impactées : `openfisca_cote_d_ivoire/tests/test_years.py`
* Détails : test « chaque variable à formule se calcule pour chaque année d'enquête ou de cas type »
  (1978, 1985-1988, 2015, 2016, 2018, 2019, 2021-2024), en inversion et en calcul direct, pour un actif et un
  retraité (52 cas). Il trouve des défauts du modèle, non corrigés ici et déclarés dans `KNOWN_FAILURES` :
  paramètres `impot_revenu[foncier]` et `impot_revenu.creances[taux]` absents avant 1989 ; entrées
  `tva`, `revenu_non_salarie`, `autres_revenus_du_capital`, `revenu_foncier_brut` absentes du modèle seul.
  Aucune valeur ni formule changée.

### 2.3.9

* Amélioration technique (métadonnées).
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/bareme_its.yaml`
* Détails : la description du barème de l'ITS est aussi posée à la racine (elle n'était que sous `metadata`) ;
  les interfaces qui lisent `description` (Public Policy Lab) affichaient un libellé brut. Aucune valeur changée.

### 2.3.8

* Évolution du système socio-fiscal (datation d'un paramètre).
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/tva/taux_reduit.yaml`
* Détails : le taux réduit de TVA de 9 % est daté du 2009-01-01 (annexe fiscale pour 2009, ordonnance
  n° 2008-381, art. 2, qui complète l'art. 359 du CGI) au lieu de la date conventionnelle 2003-01-01 ;
  `attestee_le` retiré. Avant 2009 le paramètre n'est plus défini.

### 2.3.7

* Métadonnées seulement ; valeurs et résultats inchangés.
* Détails : `tva/taux_normal` et `tva/taux_reduit` citent l'annexe fiscale pour 2025 (loi n° 2024-1109, art. 1-4°),
  dernière modification de l'art. 359 du CGI qui fixe les deux taux.

### 2.3.6

* Évolution du système socio-fiscal (datation d'un paramètre déprécié).
* Zones impactées : `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`
* Détails : `droits_douane.prelevement_communautaire_de_solidarite` (doublon déprécié du PCS, 1 %) est daté du
  2000-01-01 (acte additionnel n° 07/99) au lieu de la date conventionnelle 2007-01-01, comme les catégories 0 à 3
  en 2.3.5. Aucune variable ne le lit : résultats inchangés.

### 2.3.5

* Évolution du système socio-fiscal (datation des paramètres du tarif extérieur commun d'après les textes UEMOA).
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/prelevements_communautaires/prelevement_communautaire_solidarite.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/prelevements_communautaires/redevance_statistique.yaml`
* Détails :
  - Catégories 0 à 3 du droit de douane : 2000-01-01 (règlement n° 02/97/CM/UEMOA, art. 7 et 14) au lieu de la
    date conventionnelle 2007-01-01 ; taux inchangés (0, 5, 10, 20 %). Valeurs désormais définies de 2000 à 2006.
  - PCS : 1 % au 2000-01-01 (acte additionnel n° 07/99), 0,8 % au 2017-07-01 (acte additionnel n° 03/2017) au lieu
    de 0,8 % au 2018-01-01 seulement.
  - Redevance statistique : 1 % dès le 2000-01-01 (règlement n° 02/97, art. 8 ; règlement n° 02/2000).
  - Aucune variable ne lit ces paramètres : résultats de simulation inchangés.

### 2.3.4

* Métadonnées seulement ; valeurs et résultats inchangés.
* Détails : la référence à l'ordonnance n° 2023-719 ajoutée en 2.3.3 (`impot_salaires`, `contribution_nationale`,
  `bareme`) contenait « : » et se lisait comme un dictionnaire YAML ; elle redevient une chaîne.

### 2.3.3

* Métadonnées et paramètres non utilisés ; valeurs et résultats inchangés.
* Détails :
  - `impot_salaires`, `contribution_nationale`, `bareme` (IGR) : référence à l'ordonnance n° 2023-719 qui
    les clôt au 2024-01-01 (fusion dans l'ITS).
  - `tva/taux_normal` : référence à la loi de finances n° 2001-338 (annexe fiscale, art. 6 : taux unique de
    20 % hors taxe).
  - Nouveaux paramètres `prestations/bourses_scolaires/bourse_entiere` (36 000 F) et `demi_bourse`
    (18 000 F), barème publié le 15 juillet 2021 ; aucune variable ne les utilise encore.

### 2.3.2

* Métadonnées seulement ; valeurs et résultats inchangés.
* Détails : rend les paramètres lisibles par l'explorateur de législation de LexImpact (openfisca-json-model),
  en vue de parameters.ci.tax-benefit.org.
  - `units.yaml` : unités des paramètres (`/1`, `currency` en francs CFA, `hour`, `year`, `month`, `day`,
    `parts`).
  - `index.yaml` : un titre pour chacun des 18 dossiers.
  - `abattement`, `abattement_igr`, `impot_salaires` : la valeur `2024-01-01: null` s'écrit
    `2024-01-01: {value: null}` (même sens ; la forme courte est refusée par json-model).
  - `droits_douane` : le `href` du nœud devient `reference`.
  - `attestee_le` est conservé (lu par la chaîne des guides) ; la construction de l'explorateur le convertit en
    note datée.

### 2.3.1

* Évolution du système socio-fiscal (bornage d'une variable).
* Zones impactées :
  - `variables/prestations/prestations_en_espece.py`
  - `parameters/prestations/soutien_covid_19/transfert_menage.yaml`
  - `tests/formulas/transferts_monetaires.yaml`
* Détails :
  - `soutien_covid_transfert` bornée à 2020-2021 (`end = "2021-12-31"`) : le rapport d'activités du FSS COVID-19
    (décembre 2021) ne documente de versements qu'en 2020 et 2021 ; nul à partir de 2022.
  - THIMO : classement tranché, rémunération en revenu d'activité, hors `transferts_monetaires_publics`.

### 2.3.0

* Évolution du système socio-fiscal (ajout de variables).
* Zones impactées :
  - `variables/prestations/prestations_en_espece.py`
  - `tests/formulas/transferts_monetaires.yaml` (nouveau)
* Détails :
  - Barèmes des transferts appliqués à des bénéficiaires donnés en entrée (le modèle ne les cible pas) :
    `pfsp_transferts_trimestriels` (nombre de trimestres reçus × 36 000 F, 4 au plus), `pfsp_forfait_sortie`,
    `soutien_covid_transfert`, `thimo_remuneration` (jours travaillés × 2 500 F, par personne).
  - Agrégat ménage `transferts_monetaires_publics` (PFSP et FSS COVID-19 ; THIMO exclus, classement à trancher).

### 2.2.0

* Évolution du système socio-fiscal (ajout de paramètres).
* Zones impactées :
  - `parameters/prelevements_obligatoires/prelevements_sociaux/cmu_cotisation_mensuelle.yaml` (nouveau)
  - `parameters/prestations/filets_sociaux_productifs/transfert_trimestriel.yaml` (nouveau)
  - `parameters/prestations/filets_sociaux_productifs/forfait_sortie.yaml` (nouveau)
  - `parameters/prestations/soutien_covid_19/transfert_menage.yaml` (nouveau)
  - `parameters/prestations/travaux_himo/remuneration_journaliere.yaml` (nouveau)
* Détails :
  - Cotisation CMU totale : 1 000 F par personne et par mois au 22 février 2017 (communiqué du Conseil des
    ministres, décret n° 2017-123 non lu) ; complète `cmu_obligatoire` (part de 500 F de chaque côté).
  - Programme des filets sociaux productifs : transfert trimestriel de 36 000 F par ménage (décembre 2016) et
    forfait de sortie de 72 000 F (borne conventionnelle 2020) d'après les documents de la Banque mondiale.
  - Fonds spécial de solidarité COVID-19 : 75 000 F par ménage vulnérable (mai 2020).
  - THIMO (PEJEDEC) : 2 500 F par jour de travail (2012).
  - Paramètres repris du guide « repères socio-fiscaux » de Côte d'Ivoire ; aucune variable ne les lit encore
    (imputation des transferts à faire, voir la PR suivante).

### 2.1.1

* Amélioration de la documentation des paramètres.
* Zones impactées :
  - `parameters/prelevements_obligatoires/prelevements_sociaux/cmu_obligatoire.yaml`
* Détails :
  - Cotisation CMU (500 F par mois, part salarié et part employeur) datée du 22 février 2017 (adoption du
    décret n° 2017-123 en Conseil des ministres) au lieu du 1er janvier 1950 conventionnel ; références
    (communiqué du Conseil des ministres, fiche du service public sur le partage 50/50) et documentation
    ajoutées. Sans effet sur les calculs : `sante_salarie` et `sante_employeur` commencent au 1er juillet 2019.

### 2.1.0

* Évolution du système socio-fiscal (ajout de paramètres).
* Zones impactées :
  - `parameters/prelevements_obligatoires/impot_foncier/irf_personnes_physiques.yaml` (nouveau)
  - `parameters/prelevements_obligatoires/impots_indirects/droits_douane.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/droits_accises/tsu_litre.yaml` (nouveau)
  - `parameters/prelevements_obligatoires/impots_indirects/droits_accises/tsu_kilogramme.yaml` (nouveau)
* Détails :
  - Impôt sur le revenu foncier des personnes physiques : 3 % de la valeur locative au 1er janvier 2014
    (annexe fiscale 2014, loi n° 2013-908, art. 9 à 11, d'après les notes d'historique du CGI ; texte non lu,
    valeur d'après DGI, Le système fiscal ivoirien, p. 39).
  - Droits de douane : documentation corrigée (le PUA et le PCS à 0,8 % sont dans
    `impots_indirects.prelevements_communautaires`) ; le doublon `droits_douane.prelevement_communautaire_de_solidarite`
    (1 %, lu par aucune formule) est signalé, conservé pour ne rien casser.
  - Taxe spécifique unique sur les produits pétroliers : tarifs légaux de l'art. 408 du CGI (ordonnance
    n° 2014-50, datés de sa signature, le 4 février 2014, borne inférieure) par litre (super 85 F, essence
    auto 75 F, gas-oil 25 F, huiles minérales 25 F) et par kilogramme (DDO 45 F, fuel-oil 10 F, graisses
    20 F). La part du Budget, modulée par arrêté mensuel, et la part électricité de 2025 ne sont pas saisies.

### 2.0.1

* Amélioration de la documentation des paramètres.
* Zones impactées :
  - `parameters/prelevements_obligatoires/impots_indirects/droits_accises/cartouches.yaml`
  - `parameters/prelevements_obligatoires/impots_indirects/droits_accises/eau.yaml`
* Détails :
  - Cartouches : 12 F datés du 26 avril 1970 (loi de finances n° 70-209, art. 19 ; date d'application de la
    circulaire des douanes n° 66 du 30 avril 1970) au lieu du 1er janvier 1950 conventionnel.
  - Eau : tarifs par tranche datés du 9 janvier 1995 (décret n° 94-657, JO du 5 janvier 1995) au lieu du
    1er janvier 1950 conventionnel. Clé `attestee_le` retirée des deux paramètres.

### 2.0.0

* Évolution technique (incompatible).
* Détails :
  - Le modèle ne charge plus de données d'enquête : retrait de `input_data_builder`, `survey_scenarios`, des tests
    qui les utilisaient (`test_add_ceq_framework`, `test_aggregates`, `test_aggregates_bis`,
    `test_analyse_preliminaire`, `test_survey_scenario_from_stata_data`), de `aggregates.csv` et de l'extra `survey`.
  - La préparation des données d'enquête (ENV 2015, EHCVM 2018 et 2021) vit désormais dans
    [openfisca-ceq-afrique-ouest](https://github.com/openfisca/openfisca-ceq-afrique-ouest)
    (`openfisca_ceq_afrique_ouest.data.env_2015`, `openfisca_ceq_afrique_ouest.data.ehcvm`).
  - Paramètre `coicop` de `CountryTaxBenefitSystem` sans effet (défaut `False`, avertissement de dépréciation si `True`) : le crochet importait un module retiré d'openfisca-ceq >= 3 et ne faisait plus rien ; les variables COICOP sont ajoutées par openfisca-ceq-afrique-ouest. Extra `ceq` retiré.

### 1.8.0

* Évolution du système socio-fiscal et amélioration technique.
* Zones impactées :
  - `parameters/marche_travail/smig_mensuel.yaml`
  - `cas_types/`
* Détails :
  - Ajoute le SMIG mensuel : 36 607 F CFA (1994, date conventionnelle), 60 000 F CFA (décret
    n° 2013-791 du 20 novembre 2013) et 75 000 F CFA au 1er janvier 2023 (décret n° 2022-986).
  - Ajoute le module `openfisca_cote_d_ivoire.cas_types` : cas types canoniques (`canoniques.yaml`,
    5 ménages définis en multiples du SMIG), `definitions`, `valider`, `smig_mensuel` et
    `situation(nom, annee, tax_benefit_system, **modifications)`, au schéma d'openfisca-senegal et
    d'openfisca-mali (lu par openfisca-ceq-afrique-ouest) ; statuts `celibataire` (ou divorcé) et
    `veuf`.

### 1.7.0

* Convention de date du 10/12/2026 (date de la valeur = date d'entrée en vigueur). Zones impactées :
  `parameters/prelevements_obligatoires/prelevements_sociaux/accidents_du_travail/` (`taux_minimal`,
  `taux_maximal`), `parameters/prelevements_obligatoires/prelevements_sociaux/prestations_familiales.yaml`,
  `parameters/prelevements_obligatoires/impots_indirects/droits_accises/` (`boissons`, `tabacs`).
* AT/MP (`taux_minimal`, `taux_maximal`) et `prestations_familiales` : `metadata.official_journal_date`
  (JO de la loi n° 99-477 du 2 août 1999, JORCI du 2 septembre 1999) était rattaché à tort à la clé
  1950-01-01 (valeur par défaut antérieure à 1999, pas la date d'entrée en vigueur de la loi). Ajoutée
  une clé 1999-09-06 (entrée en vigueur, JO + trois jours francs, décret n° 61-175) portant le JO et
  la valeur de la loi de 1999 (inchangée pour AT : 2 % et 5 % ; `prestations_familiales` : 5,75 %).
* `prestations_familiales` : valeur de la clé 1950-01-01 corrigée de 5,75 % à 5,5 %, d'après le FMI
  (SM/86/128, attestation au 1er janvier 1986), seule référence disponible pour la période antérieure
  à 1999 (`metadata.attestee_le: '1986-01-01'`). Résultats modifiés de 1950 à 1999-09-05 pour ce
  paramètre (cotisation famille employeur, -0,25 point).
* AT (`taux_minimal`, `taux_maximal`) : le FMI (SM/86/128) donne au 1er janvier 1986 un taux AT unique
  de 2,5 %, qui ne permet pas de distinguer le minimum (2 %) du maximum (5 %) de la fourchette : non
  utilisé pour redater ou revaloriser ces paramètres ; question ouverte signalée dans la PR et la
  documentation.
* `droits_accises/boissons.yaml` et `droits_accises/tabacs.yaml` : la clé 2018-01-01 (annexe fiscale
  à la loi n° 2017-870 du 27 décembre 2017, JO n° 7 spécial du 29/12/2017) redatée au 2018-01-02.
  Lecture intégrale (OCR) des articles 8 et 9 de l'annexe fiscale et de sa note de présentation
  générale : aucune clause d'effet propre (« à compter du 1er janvier 2018 ») pour ces articles, ni
  disposition générale d'entrée en vigueur ailleurs dans l'annexe. Entrée en vigueur de droit commun
  (décret n° 61-175, JO + trois jours francs) : 29/12/2017 + 4 jours = 2 janvier 2018, conforme à la
  note DGI n° 4359 du 29/12/2017 déjà citée dans la documentation. Résultats modifiés pour le 1er
  janvier 2018 uniquement (un jour).

### 1.6.0

* Évolution du système socio-fiscal. Résultats modifiés : aucun (les formules calculaient déjà un IS, une CN et un IGR nuls à partir de 2024 ; les paramètres modifiés par ailleurs ne sont pas utilisés par les formules ou ne changent que de métadonnées).
* Périodes concernées : paramètres de l'IS, de la CN et de l'IGR non définis à partir du 01/01/2024 ; droits d'enregistrement des associations et des immeubles à l'étranger désormais définis avant le 01/01/2024.
* Zones impactées : `parameters/prelevements_obligatoires/` (`impot_revenu/` : `impot_salaires`, `contribution_nationale`, `bareme`, `abattement`, `abattement_igr` ; `prelevements_sociaux/` : `prestations_familiales`, `accidents_du_travail` ; `droits_enregistrement/` : `vente_immeubles`, `credit_bailleur`, `associations`, `immeubles_etranger` ; `impots_indirects/` : `droits_douane`, `droits_accises/tabacs`, `droits_accises/boissons`).
* Détails :
  - Réconciliation avec les repères socio-fiscaux de la Côte d'Ivoire. Règle de date : un texte sans clause d'effet est exécutoire trois jours francs après sa publication au Journal officiel (décret n° 61-175 du 18 mai 1961, art. 1er), date ajoutée aux références.
  - Prestations familiales, accidents du travail (taux minimal et maximal) : `attestee_le` passe du 02/08/1999 (signature de la loi n° 99-477) au 06/09/1999 (JORCI du 02/09/1999 + trois jours francs).
  - Date de publication au JO notée dans `metadata.official_journal_date` (format de baremes-ipp-yaml) : vente d'immeubles (2013-2015 : ordonnances n° 2013-280, 2014-163 et 2015-206), crédit-bailleur (2016, ordonnance n° 2015-771, JO à confirmer), loi n° 99-477 (prestations familiales, accidents du travail), annexe fiscale 2018 (tabacs, boissons).
  - Droits d'enregistrement des associations caritatives (2 %) et des immeubles situés à l'étranger (1,5 %) : valeurs seulement attestées au 01/01/2024, appliquées par défaut depuis 1950 avec `attestee_le: '2024-01-01'`.
  - Redevance statistique : un seul paramètre, `impots_indirects.prelevements_communautaires.redevance_statistique` (1 % au 01/01/2015) ; le doublon `impots_indirects.droits_douane.redevance_statistique` est supprimé (aucune formule ne l'utilisait).
  - IS, CN et IGR sur salaires (avec l'abattement de 20 % et le facteur de 85 % de la base de l'IGR) : paramètres clos au 01/01/2024 (valeur `null`), date de la fusion dans l'ITS (ordonnance n° 2023-719).

### 1.5.0

* Évolution du système socio-fiscal. Résultats modifiés : aucun (paramètres nouveaux, non utilisés par les formules ; taux réduit de TVA non utilisé).
* Périodes concernées : taux réduit de TVA désormais non défini avant le 01/01/2003.
* Zones impactées : `parameters/prelevements_obligatoires/` (`impots_indirects/droits_accises/`, `impots_indirects/prelevements_communautaires/`, `droits_enregistrement/`, `impot_foncier/`, `prelevements_sociaux/cgrae/`, `impots_indirects/tva/taux_reduit`, `impot_revenu/foncier`), `parameters/prestations/prestations_familiales/`.
* Détails :
  - Reprise des paramètres sourcés des repères socio-fiscaux de la Côte d'Ivoire : droits d'accises (tabacs, boissons, marbres et véhicules, cosmétiques, cartouches, eau ; 2015-2026, annexes fiscales et CGI), droits d'enregistrement (mutations, baux, échanges, successions ; 2012-2024), impôt sur le patrimoine foncier et TVHA (2014-2026), prélèvements communautaires à l'importation (RS, PCC, PCS, PUA ; circulaires des Douanes n° 1687, 1883, 2258), cotisations de retraite à la CGRAE (8,33 % / 16,67 % au 01/01/2012), allocation familiale de la CNPS (2 500 F au 01/01/2015, 5 000 F au 01/07/2016).
  - Dates : date d'effet uniquement ; une date de signature ou de publication est une date de référence (`metadata.reference`) ou d'attestation (`attestee_le`). Valeurs seulement attestées (droits d'enregistrement au 31/12/2011 et en 2020, taxe sur l'eau et cartouches en 2024) : appliquées par défaut depuis 1950 avec `attestee_le`. Droit de vente d'immeubles à 7 % daté du 19/05/2013 (effet calculé) et non du 24/04/2013 (signature de l'ordonnance n° 2013-280) ; taxe sur les boissons de l'ordonnance n° 2018-145 datée du 15/02/2018 (comme les tabacs) et non du 14/02/2018 (signature).
  - Taux réduit de TVA de 9 % : daté du 01/01/2003 (date conventionnelle de l'étape des repères) avec `attestee_le: '2011-12-28'` (ordonnance n° 2011-480, date de référence) ; texte de rétablissement non retrouvé.
  - IRF : références DGI 2024 et 2025 et `attestee_le: '2014-01-01'` (valeur et date de 2008 inchangées) ; test YAML.

### 1.4.0

* Évolution du système socio-fiscal. Résultats modifiés en 2012 (cotisations de retraite) et à partir de 2023 (plafonds des cotisations de retraite et de prestations familiales).
* Périodes concernées : du 11/01/2012 au 31/12/2012 ; à partir du 01/01/2023.
* Zones impactées : `parameters/prelevements_obligatoires/prelevements_sociaux/` (`retraite/salarie`, `retraite/employeur`, `prestations_familiales`, `accidents_du_travail`), `parameters/prelevements_obligatoires/impots_indirects/droits_douane`.
* Détails :
  - Datation des cotisations sociales de la CNPS, jusqu'ici sans référence : taux de retraite de 6,3 % / 7,7 % attestés au 01/01/2013 (ordonnance n° 2012-03 du 11 janvier 2012, art. 22 : 14 %, répartition 55/45), prestations familiales de 5,75 % et accidents du travail de 2 à 5 % au 02/08/1999 (loi n° 99-477, art. 12, 13 et 17) ; valeurs appliquées par défaut depuis 1950 (`attestee_le`), historique antérieur (8 % jusqu'en 2011, état FMI de janvier 1986) documenté mais non saisi.
  - Retraite en 2012 : 12 % répartis 55/45, soit 5,4 % (salarié) et 6,6 % (employeur), du 11/01/2012 au 31/12/2012 (même ordonnance).
  - Plafonds au 01/01/2023 (communiqué de la CNPS, SMIG de 75 000 F) : retraite 3 375 000 F par mois au lieu de 1 647 315 F ; prestations familiales 75 000 F au lieu de 70 000 F. Le plafond retraite intermédiaire de 2 700 000 F n'est pas saisi (date d'effet non établie).
  - Droits de douane : TEC de la CEDEAO au 01/01/2015 (circulaire des Douanes n° 1687 du 29 décembre 2014) ; la catégorie 4 (35 %) est datée du 01/01/2015 au lieu de 2007 ; les autres taux gardent la date conventionnelle de 2007 avec `attestee_le: '2015-01-01'`. PCS de 0,8 % (attesté au 12/12/2017, circulaire n° 1883) non saisi faute de date de passage.
  - Exemple : brut mensuel de 2 000 000 F en 2023 : retraite salariale 103 781 F avant, 126 000 F après.

### 1.3.0

* Évolution du système socio-fiscal. Résultats modifiés de 1950 à 1978 (CN et IGR sur salaires).
* Périodes concernées : du 01/01/1950 au 31/12/1978.
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/` (`bareme`, `contribution_nationale`, `impot_salaires`, `abattement`, `abattement_igr`).
* Détails :
  - Barèmes de janvier 1978 (Banque mondiale, rapport 3113, Annex Table 12, p. 44-49 du PDF), appliqués par défaut depuis 1950 (`attestee_le: '1978-01-01'`) : CN mensuelle 0 % jusqu'à 30 000 F, 1,5 % jusqu'à 100 000 F, 5 % jusqu'à 150 000 F, 10 % au-delà ; IGR par part publié sur le revenu net de l'IGR (exonération 200 000 F, seuils 350 000 à 5 000 000 F, taux 10 à 60 %), converti avant déduction de l'IGR : 200 000, 365 000, 652 500, 1 012 500, 1 762 500, 3 112 500, 6 737 500 F.
  - Barèmes en vigueur datés du 01/01/1979 (loi de finances pour 1979), attestés par les résumés du système fiscal du FMI de décembre 1980 à janvier 1986 (SM/81/45, SM/82/85, SM/86/128) ; réécrit avant déduction de l'IGR, le barème de 1979 redonne à 500 F près les seuils de 1992-2022 : valeurs inchangées à partir de 1979. IS de 1,5 % attesté dès 1978.
  - Inconnues avant 1992, non inventées : l'assiette de 80 % du brut et la formule R = [80 % B - (IS + CN)] x 85 % ne sont attestées qu'à partir de décembre 1992 (FMI SM/92/224, désormais `attestee_le` de `abattement` et `abattement_igr`) et sont appliquées par défaut avant ; la contribution de solidarité nationale de 1 % n'est pas modélisée.
  - Tests : salaire de 1 200 000 F en 1978 et en 1988 ; aller-retour de l'inversion du net en 1978.
  - Exemple : brut 1 200 000 F, une part, 1978 : CN 5 400 F et IGR 55 346 F avant, CN 9 000 F et IGR 76 435 F après.

### 1.2.0

* Évolution du système socio-fiscal. Résultats modifiés de 1950 à 2023 (impôts sur les salaires) et inversion du salaire net modifiée pour toutes les périodes.
* Périodes concernées : du 01/01/1950 au 31/12/2023 (IS, CN, IGR, inversion) ; à partir du 01/01/2024 (inversion du salaire net).
* Zones impactées : `parameters/prelevements_obligatoires/impot_revenu/`, `parameters/prelevements_obligatoires/impots_indirects/tva/`, `variables/prelevements_obligatoires/`, `variables/caracteristiques_socio_demographiques.py`, `variables/revenus.py`, `calculs_salaires.py`, `inversion.py`.
* Détails :
  - Ajoute l'impôt sur les salaires (IS, 1,5 % de 80 % du brut ; paramètre `impot_salaires`), qui devient la formule de `impot_traitements_salaires` avant 2024, et la contribution nationale (CN, barème mensuel sur 80 % du brut : 0 % jusqu'à 50 000 F, 1,5 %, 5 %, 10 % au-delà de 200 000 F ; paramètre `contribution_nationale`) : nouvelle variable `contribution_nationale`, nulle à partir de 2024 (fusion dans l'ITS), comptée dans `impot_revenu` et déduite de `salaire_net_a_payer`. Sources : DGI « Impôts et taxes en Côte d'Ivoire », édition 2022 (p. 18-20) et FMI SCR 98/46 au 31/12/1997 (p. 43-44 du PDF) ; la DGI imprime 1,5 % pour la tranche 130 001-200 000 de la CN, coquille probable : 5 % (FMI) est retenu.
  - Base de l'IGR conforme à la source : R = [80 % du brut - (IS + CN)] x 85 % (nouveau paramètre `abattement_igr`), au lieu de 80 % du salaire diminué des cotisations sociales ; les versements volontaires de retraite (déductibles dans la limite de 6 %) ne sont pas modélisés.
  - Taux exacts du barème de l'IGR, t / (100 + t) : 10/110, 15/115, 20/120, 25/125, 35/135, 45/145, 60/160, au lieu des arrondis 0,09, 0,13, 0,167, 0,26 et 0,31. Seuils vérifiés (DGI 2022 et FMI 1997).
  - Inversion du salaire net à payer (`salaire_brut`) exacte et vectorisée, sans itération : le net étant affine par morceaux et croissant en brut, on calcule par nombre de parts tous les points de rupture (cotisations, CN, seuils de l'IGR ou de l'ITS, RICF) et on interpole. Elle intègre désormais l'IS, la CN et la nouvelle base de l'IGR avant 2024, et l'ITS avec la RICF à partir de 2024 (elle appliquait à tort le barème de l'IGR après 2024). Formules partagées entre variables et inversion dans le nouveau module `calculs_salaires.py`.
  - Dates : les paramètres attestés au 31/12/1997 (barème de l'IGR, abattement de 20 %, IS, CN, abattement de 85 %) sont appliqués par défaut depuis 1950, la date d'attestation étant notée en métadonnée (`attestee_le`) ; de même pour la TVA (25 % HT appliqué avant 1982, 9 % appliqué avant 2012). Aucun paramètre ne devient indéfini avant 1997.
  - TVA : taux normal 25 % HT (20 % TTC) en 1982, 20 % en 1994, 18 % en 2003 (Banque mondiale DRD-227 et 13115-CI, FMI, annexe fiscale 2012, DGI 2022) ; taux réduit de 9 % (date d'instauration inconnue). IRC et IRVM : références DGI 2022 ajoutées (valeurs et dates inchangées).
  - `nombre_de_parts` : référence à la note DGI n° 00026 du 3 janvier 2024 (exemples p. 3 et 4) et tests par situation ; aucune source ne donne le tableau des parts pour 1997-2023.
  - Libellés corrigés (« revenu », « activité(s) », `salaire_super_brut`, `sante_salarie`, `salaire_imposable`).
  - Exemple : salaire net à payer de 1 200 000 F par an, une part, 2016 : brut 1 373 336 F avant, 1 382 289 F après.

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
