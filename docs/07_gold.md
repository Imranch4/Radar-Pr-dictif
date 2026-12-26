# Étape 7 : Gold

Le schéma en étoile fonctionne sur les 14 éditions.

## Ce qui a été construit

- Les **14 éditions** (2013 à 2026) sont dans Bronze et Silver : 2 492 fiches de projets.
- Le **schéma en étoile** : `fait_promesse` au centre, et 5 listes autour (`dim_edition`, `dim_projet`, `dim_ministere`, `dim_categorie`, `dim_note`).
- Le **suivi des projets** d'une édition à l'autre : 699 projets distincts, dont 412 présents dans au moins 3 rapports et 191 dans au moins 5.
- Le [dictionnaire des données](dictionnaire.md), recopié automatiquement dans Databricks. Une colonne oubliée bloque le traitement.

Tout relancer : `python src/executer.py --sans-depot`.

## Les tests de qualité

20 tests bloquants, tous réussis : pas de projet en double, aucune fiche perdue, chaque clé trouve sa liste, chaque date absente a sa raison, totaux 2025 et 2026 identiques aux rapports officiels, aucune colonne de responsables. Leur résultat est dans `gold.controle`.

**Contrôle indépendant des éditions 2013 à 2024** (`python outils/verifier_anciennes.py`) : la chaîne lit les CSV, le contrôle relit les Excel officiels.

| | Comparés | Différents |
|---|---|---|
| Dates de fin | 1 947 | 0 |
| Coûts totaux (2013 à 2020) | 1 074 | 2 |

Les deux coûts différents sont voulus : l'un est donné en livres au lieu de millions (« unité douteuse »), l'autre est exempté dans le CSV mais visible dans l'Excel. Par prudence, il reste exempté.

## Les problèmes rencontrés

1. **Deux fichiers dans la mauvaise édition.** Ma première règle gardait la plus ancienne copie. Le contrôle a montré que c'était faux pour l'Environnement : 3 projets manquaient en 2015. La règle utilise maintenant l'année budgétaire écrite dans le fichier.
2. **Des symboles abîmés** : `œ` ou `$` à la place de `£`. Vérifié dans les Excel d'origine.
3. **Un projet publié par deux ministères** en 2021 : compté une seule fois.
4. **La définition de la date de fin peut changer.** 34 fiches bougent de plus de 10 ans en une édition. Exemple : l'avion Lightning passe de 2035 à 2048, puis 2069, puis 2025. Ces cas portent un drapeau (règle R4 bis).

## Reconnaître un projet qui change de nom

| Méthode | Fiches reliées |
|---|---|
| Identifiant officiel | 1 019 |
| Nom identique | 704 |
| Nom proche vérifié | 70 |

Pour les noms proches, 86 couples ont été examinés : 70 « oui », 8 « non » et 8 « doute » (projets laissés séparés). **Ces décisions ont été prises par un assistant IA, pas par une personne**, à partir du nom, de la date de début et de la description, sans regarder les dates de fin. Chaque décision et sa raison sont dans [noms_relus.csv](../donnees_reference/noms_relus.csv).

## Les retards mesurés

Ces chiffres remplacent ceux de l'étape 2. Un retard important est un recul d'au moins 6 mois.

| Édition | Comparaisons possibles | Retards importants | Part |
|---|---|---|---|
| 2014 | 125 | 21 | 16,8 % |
| 2015 | 127 | 27 | 21,3 % |
| 2016 | 96 | 21 | 21,9 % |
| 2017 | 101 | 21 | 20,8 % |
| 2018 | 101 | 15 | 14,9 % |
| 2019 | 100 | 14 | 14,0 % |
| 2020 | 91 | 19 | 20,9 % |
| 2021 (18 mois, exclue) | 78 | 20 | 25,6 % |
| 2022 | 145 | 30 | 20,7 % |
| 2023 | 176 | 39 | 22,2 % |
| 2024 | 162 | 36 | 22,2 % |
| 2025 | 164 | 52 | 31,7 % |
| 2026 | 138 | 49 | 35,5 % |
| **Total sans 2021** | **1 526** | **344** | **22,5 %** |

Parmi ces 344 retards, 220 dépassent 12 mois, et 16 viennent peut-être d'un changement de définition (plus de 10 ans).

## Les limites

- Les rapprochements de noms n'ont pas été relus par une personne. Une erreur créerait un faux retard ou en cacherait un vrai, surtout avant 2020.

- La catégorie n'est pas publiée avant 2019, sauf pour une partie de 2017. Elle est déduite quand le même projet apparaît plus tard ; 521 fiches restent « inconnue ».
- 175 fiches ont une date de fin déjà passée au moment du relevé : elles ne sont pas éligibles au radar (règle R12).
