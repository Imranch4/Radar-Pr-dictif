# Étape 5 : organisation

## Le suivi

Chaque tâche est une **issue** GitHub : une fiche avec un titre, une description et un état. Elles sont rangées dans un tableau **GitHub Projects** nommé « Projet Clair » (privé pour l'instant), avec trois colonnes : **Todo** (à faire), **In Progress** (en cours) et **Done** (terminé).

**36 tâches**, dont 6 terminées. La liste complète est dans [outils/taches.py](../outils/taches.py).

| Étape | Issues | Contenu |
|---|---|---|
| 0 à 5 | #5 à #10 | Préparation, besoin, faisabilité, cahier des charges, architecture, organisation : **faites** |
| 6. Bronze et Silver | #11 à #16 | Databricks, chargement, nettoyage, identifiant stable, noms supprimés |
| 7. Gold | #17 à #21 | Schéma en étoile, retards, tests, dictionnaire, années anciennes |
| 8. Signaux faibles | #22 à #25 | Consigne, classement par l'IA, contrôle des citations, relecture |
| 9. Radar | #26 à #28 | Projets comparables, liste des 10, avec et sans signaux |
| 10. Preuve | #29 à #32 | Aucun regard vers le futur, test final, comparaison, ratés |
| 11. Power BI et mise en ligne | #33 à #39 | Rapport, Excel, 15 chiffres, README, vidéo, passage en public |
| Plus tard | #40 | Version 2 : coûts et Microsoft Fabric |

Les numéros commencent à 5 : GitHub numérote ensemble les issues et les pull requests, et les quatre premières étapes ont pris les numéros 1 à 4.

## Les tâches qui demandent une personne

| Tâche | Pourquoi |
|---|---|
| #11 Créer le compte Databricks | Un compte est personnel |
| #15 Relire les noms rapprochés | Une ressemblance ne prouve pas que deux projets sont le même |
| #25 Relire 80 commentaires | L'IA ne doit pas se noter elle-même. Finalement fait par une autre IA, et annoncé comme tel |
| #39 Rendre le dépôt public | La décision engage son auteur |

## Les habitudes de travail

- **Une branche et une pull request par étape**, fusionnée quand les tests automatiques passent.
- **Fermer une tâche** : `Closes #12` dans la description de la pull request ferme la tâche n° 12 à la fusion.
- **Une tâche est terminée** quand son résultat est vérifié. Une cible manquée est écrite, puis la tâche est fermée.

## L'ordre à respecter

L'étape 10 dépend de tout ce qui précède : le test final n'est lancé qu'une fois, quand le radar ne bouge plus. L'étape 8 est limitée par le quota journalier de l'IA : elle peut tourner pendant que l'étape 9 est préparée sans les signaux.
