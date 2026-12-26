# Étape 6 : Bronze et Silver

Éditions chargées : **2025 et 2026**. Les éditions 2013 à 2024 seront ajoutées à l'étape 7 avec le même code.

## Ce qui a été construit

| Table | Contenu | Lignes |
|---|---|---|
| `bronze.fichier` | Un fichier officiel, sa taille et son empreinte | 2 |
| `bronze.cellule` | Chaque case non vide, sans aucune correction | 7 876 |
| `silver.projet_edition` | Un projet dans une édition, nettoyé | 402 (213 + 189) |
| `silver.rejet` | Chaque valeur absente ou non lue, avec sa raison | Voir le [contrôle](resultats/06_controle_silver.json) |

## Comment ça marche

1. Le PC dépose les fichiers dans Databricks et lance les calculs : `python src/executer.py 2025 2026`.
2. [01_bronze](../databricks/01_bronze.py) enregistre chaque case avec sa position.
3. [02_silver](../databricks/02_silver.py) redresse les tableaux, puis applique les règles de [regles.py](../src/regles.py).

Les règles sont écrites en Python simple, dans un seul fichier : les tests GitHub vérifient exactement le code utilisé dans Databricks. Relancer remplace les tables, sans créer de doublons.

La connexion passe par le navigateur : aucune clé n'est enregistrée dans le projet.

## Les contrôles

**Silver s'arrête en erreur** si un projet est en double dans une édition, si une valeur est illisible, si la colonne des responsables existe encore ou si l'un de leurs noms reste dans un texte.

**Contrôle indépendant** : `python outils/verifier_silver.py`. Il relit les fichiers **Excel** officiels, alors que la chaîne lit les CSV, avec un code écrit à part.

| Contrôle | 2025 | 2026 |
|---|---|---|
| Projets, Silver et Excel | 213 = 213 | 189 = 189 |
| Date de fin, coût total, budget et prévision de l'année | 852 valeurs, 0 écart | 756 valeurs, 0 écart |
| Notes rouge, ambre, vert et sans note, comparées au rapport officiel | Identiques | Identiques |

Les empreintes des 2 fichiers déposés sont identiques au catalogue.

## Les problèmes rencontrés

1. **Une date de début qui vaut « No ».** Le premier lancement s'est arrêté dessus, comme prévu. Elle est maintenant classée « non fourni ».
2. **Un nom de responsable dans un commentaire.** Supprimer la colonne ne suffisait pas : la description d'un projet de 2026 cite deux responsables, dont celui d'un autre projet. Tous les noms connus sont donc masqués dans tous les textes.
3. **Deux écritures des nombres.** 2026 utilise une virgule pour les milliers (`1,029.78`). Une virgule placée ailleurs est signalée, jamais interprétée.
4. **Deux façons d'écrire une exemption**, dont une avec un caractère invisible.

## Les limites

- Le masquage couvre les responsables listés dans les fichiers. Une autre personne citée dans un commentaire ne serait pas détectée.
- La colonne d'origine reste dans Bronze, qui n'est pas publiée.
- Deux projets de 2026 n'ont pas d'identifiant officiel. Ils ont une clé provisoire faite avec leur nom.
- La relecture à la main des noms proches (tâche n° 15) concerne les éditions sans identifiant : elle est reportée à l'étape 7, avec ces éditions.
