# Étape 7 : Gold

**État : partie 1.** Le schéma en étoile fonctionne sur les 14 éditions. Il reste la relecture à la main des noms proches (tâche n° 15) ; les chiffres marqués « provisoire » changeront ensuite.

## Ce qui a été construit

- Les **14 éditions** (2013 à 2026) sont dans Bronze et Silver : 2 492 fiches de projets.
- Le **schéma en étoile** : `fait_promesse` au centre, et 5 listes autour (`dim_edition`, `dim_projet`, `dim_ministere`, `dim_categorie`, `dim_note`).
- Le **suivi des projets** d'une édition à l'autre : 769 projets distincts (provisoire).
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
4. **La définition de la date de fin peut changer.** 33 projets bougent de plus de 10 ans en une édition (provisoire). Exemple : l'avion Lightning passe de 2035 à 2048, puis 2069, puis 2025. Ces cas portent un drapeau (règle R4 bis).

## Les limites

- La catégorie n'est pas publiée avant 2019, sauf pour une partie de 2017. Elle est déduite quand le même projet apparaît plus tard ; 577 fiches restent « inconnue » (provisoire).
- 175 fiches ont une date de fin déjà passée au moment du relevé : elles ne sont pas éligibles au radar (règle R12).
