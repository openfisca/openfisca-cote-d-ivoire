# Proposition de mise à jour : barème ITS 2024 (Côte d'Ivoire)

## Matière (candidat, non intégré)

- `contributions/impot_salaire_its_2024.yaml` : barème OpenFisca (`MarginalRateTaxScale`)
  du nouvel **impôt sur les traitements et salaires (ITS)**, daté `2024-01-01`, sourcé
  (`metadata.reference`). Généré par `socle.contribution.scale_openfisca`.

Ces fichiers sont des **candidats de PR**. Ils ne remplacent **aucun** paramètre existant
(cela casserait les tests du modèle). La décision d'intégration appartient au modéliste.

## Écart constaté loi ↔ modèle

Le paramètre actuel du modèle,
`parameters/prelevements_obligatoires/impot_revenu/bareme.yaml`, est l'**ancien IGR**
(Impôt Général sur le Revenu), daté `1950-01-01`, barème **annuel** à 8 tranches :

| Seuil (FCFA/an) | Taux |
|---|---|
| 0 | 0 % |
| 300 000 | 9 % |
| 547 000 | 13 % |
| 979 000 | 16,7 % |
| 1 519 000 | 20 % |
| 2 644 000 | 26 % |
| 4 669 000 | 31 % |
| 10 106 000 | 37,5 % |

Le droit en vigueur est l'**ITS réformé 2024** : barème **mensuel** à 6 tranches :

| Seuil (FCFA/mois) | Taux |
|---|---|
| 0 | 0 % |
| 75 000 | 16 % |
| 240 000 | 21 % |
| 800 000 | 24 % |
| 2 400 000 | 28 % |
| 8 000 000 | 32 % |

Comparaison `socle.contribution.diff_modele` à la date `2024-01-01` : **non identique**
(structures, périodicité, seuils et taux tous différents).

## Source

- **Ordonnance n° 2023-719 du 13 septembre 2023** portant réforme de la fiscalité
  applicable aux revenus salariaux (fusion IS/CN/IGR en un ITS unique), art. 119 bis
  du CGI. Entrée en vigueur au 1er janvier 2024 (DGI Côte d'Ivoire).

## Limite importante (tâche modéliste)

Ce n'est **pas** un simple ajout de date au barème IGR : l'IGR annuel et l'ITS mensuel
ont des **structures différentes** (périodicité, assiette, barème). Une intégration
correcte suppose une **restructuration** du modèle :

- nouvelle variable / nouveau paramètre ITS (barème **mensuel**) plutôt qu'une nouvelle
  tranche de dates sur `impot_revenu.bareme` (annuel) ;
- articulation avec l'assiette salariale et les éventuels abattements/CN de la réforme ;
- cas-types de test (`openfisca_cote_d_ivoire/tests`).

Cette restructuration relève du modéliste et sort du périmètre de cette matière, qui se
limite à fournir le barème ITS 2024 daté et sourcé + le constat d'écart.
