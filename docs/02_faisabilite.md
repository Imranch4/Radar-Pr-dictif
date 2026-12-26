# Étape 2 : faisabilité

**Question :** les données permettent-elles de prévoir un retard un rapport à l'avance ?

**Réponse : oui pour classer les projets par risque, avec une fourchette. Non pour prédire précisément un projet donné.** On dispose de 1 580 comparaisons « avant / après » et de 359 retards importants.

Refaire les calculs : `python src/telecharger_donnees.py`, puis `python src/faisabilite.py`.

## Les données

- **Source :** [Major projects data](https://www.gov.uk/government/collections/major-projects-data), gov.uk. 197 publications, 545 fichiers, 22,7 Mo, de 2013 à 2026. Adresses et empreintes : [catalogue](resultats/02_catalogue_fichiers.csv).
- **Licence :** Open Government Licence v3.0, vérifiée sur quatre pages (2016, 2019, 2025, 2026). Il faut citer la source.
- **Contrôle :** pour 2025 (213 projets) et 2026 (189 projets), le nombre de projets et le nombre de notes de chaque couleur sont identiques à ceux des rapports officiels. Ce contrôle n'a pas été fait pour les autres années.

## Trois formes de fichiers

| Années | Forme | Identifiant officiel |
|---|---|---|
| 2013 à 2020 | Un fichier par ministère, tableau couché : un projet par **colonne** | Seulement en 2020, et pour une partie des projets de 2017 |
| 2021 à 2024 | Un fichier par ministère, un projet par ligne | Oui |
| 2025 et 2026 | Un seul fichier, un projet par ligne | Oui (2 cases vides en 2026) |

## Assez de projets suivis ?

Un **retard important** est une date de fin qui recule d'au moins 6 mois d'un rapport au suivant (définition de l'étape 1).

| Passage | Projets avant | Retrouvés après | Deux dates lisibles | Retards importants | Part |
|---|---|---|---|---|---|
| 2013 → 2014 | 181 | 117 | 109 | 15 | 13,8 % |
| 2014 → 2015 | 192 | 132 | 126 | 27 | 21,4 % |
| 2015 → 2016 | 178 | 92 | 87 | 17 | 19,5 % |
| 2016 → 2017 | 138 | 104 | 102 | 22 | 21,6 % |
| 2017 → 2018 | 139 | 100 | 99 | 16 | 16,2 % |
| 2018 → 2019 | 130 | 106 | 100 | 14 | 14,0 % |
| 2019 → 2020 | 131 | 101 | 94 | 20 | 21,3 % |
| 2020 → 2021 (18 mois) | 120 | 84 | 78 | 20 | 25,6 % |
| 2021 → 2022 | 182 | 156 | 145 | 30 | 20,7 % |
| 2022 → 2023 | 232 | 203 | 176 | 39 | 22,2 % |
| 2023 → 2024 | 244 | 191 | 162 | 38 | 23,5 % |
| 2024 → 2025 | 227 | 198 | 164 | 52 | 31,7 % |
| 2025 → 2026 | 213 | 170 | 138 | 49 | 35,5 % |
| **Total** | **2 307** | **1 754** | **1 580** | **359** | **22,7 %** |

Environ 742 projets distincts (estimation), dont 399 présents dans au moins 3 rapports et 184 dans au moins 5.

## La cible « 6 sur 10 » est-elle réaliste ?

Dix projets tirés au hasard donneraient en moyenne 2 à 3 retards importants, et 3 à 4 au rythme de 2025 → 2026. **Six sur dix est donc une cible ambitieuse** : il faut faire environ deux fois mieux que le hasard. Elle n'est pas modifiée.

## Les pièges trouvés

1. **Le relevé a changé de mois.** Données de septembre jusqu'à l'édition 2020, de mars à partir de 2021. Le passage 2020 → 2021 couvre donc 18 mois au lieu de 12.
2. **Une copie.** La page 2020 du ministère des Affaires étrangères (FCO) est celle de 2019. Elle est ignorée en 2020.
3. **Des dates à l'américaine** (mois/jour) dans trois fichiers CSV. Elles sont détectées fichier par fichier.
4. **Des fourchettes de dates** (Low / Mid / High) depuis 2025. On prend provisoirement la date centrale (Mid) ; la règle sera fixée à l'étape 3.
5. **Une échelle de notes modifiée.** Cinq niveaux jusqu'à l'édition 2021, puis trois : les notes ambre/rouge et ambre/vert n'existent plus.
6. **Deux colonnes de note depuis 2022** (autorité centrale et responsable du projet). Si la première est vide, on prend la seconde.
7. **Des noms qui changent** avant 2020. Le rapprochement par nom en rate certains : une table de correspondance relue à la main sera nécessaire à l'étape 6.
8. **Des cases exemptées.** La loi britannique sur l'accès à l'information permet de masquer une donnée (sécurité nationale, intérêts commerciaux...). En 2026, 23 dates de fin sur 189 sont exemptées. Ce ne sont pas des zéros.
9. **Des noms de personnes** : une colonne « Senior Responsible Owner » en 2025 et 2026, à supprimer en Silver.

## Les coûts : pas de comparaison entre années pour l'instant

L'édition 2026 est en prix réels 2024/25. Le rapport officiel précise que les montants des années précédentes **ne sont pas directement comparables**. Avant 2026, la base de prix n'est pas indiquée dans les en-têtes, et les commentaires citent des bases différentes. La version 1 se concentre donc sur les retards.

## Correction du 26 décembre 2026 (étape 7)

Le fichier de l'Environnement (Defra) publié sur la page 2014 contient les données de 2015. Les chiffres ci-dessus l'ont compté à tort en 2014, soit 3 projets. Les chiffres de référence sont désormais ceux de l'[étape 7](07_gold.md).

## Les limites

- **Les projets disparus.** 553 projets sur 2 307 ne sont pas retrouvés au rapport suivant : terminés, annulés, fusionnés, renommés ou sortis du périmètre. On ignore s'ils ont glissé, et le taux de 22,7 % ne porte que sur les projets retrouvés avec deux dates lisibles.
- **Le portefeuille change.** Il a été réduit à 81 projets en avril 2026 : le taux passé peut ne plus s'appliquer.
- **Le taux monte** en 2025 et 2026. La cause n'est pas connue. Les nouvelles fourchettes de dates ne suffisent pas à l'expliquer : sans elles, le taux est encore d'environ 32 % et 34 %.
- **Une note rouge ne veut pas dire échec.** Le rapport officiel 2025-26 le précise : elle reflète souvent la taille, la complexité ou l'avancement du projet.
