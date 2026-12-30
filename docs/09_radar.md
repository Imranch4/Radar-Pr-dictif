# Étape 9 : le radar

## Règles écrites avant de voir un résultat (26 décembre 2026)

**La question posée :** ce projet annoncera-t-il un retard d'au moins 6 mois dans le prochain rapport ?

1. **Point de départ : les projets comparables** (règles R13 à R15). Sur les cas passés du même groupe, quelle part a eu un retard important ?
2. **Un projet disparu ou sans date** compte comme « retard non confirmé », comme dans le test final. Le risque affiché est donc plutôt sous-estimé.
3. **Correction par des indices.** Si une caractéristique est deux fois plus fréquente chez les projets en retard, la cote du projet est multipliée par deux.
4. **Fourchette à 80 % :** entre le 10e et le 90e centile des décalages du groupe.
5. **Catégorie manquante :** elle n'est reprise que des éditions déjà parues à la date de la prévision.

**Quatre versions comparées**, de la plus simple à la plus complète : groupes seuls ; + passé du projet ; + note officielle ; + dépassement du budget annuel.

**Règle de choix :** la mesure est la chance qu'un projet en retard soit classé avant un projet sans retard (0,5 = hasard), en moyenne sur les éditions 2018, 2019 et 2021. Une version plus complète n'est retenue que si elle gagne au moins 0,02.

Les éditions 2023 à 2026 ne sont pas chargées pendant le réglage.

## Résultat du réglage

Chance qu'un projet en retard soit classé avant un projet sans retard (0,5 = hasard) :

| Version | 2018 | 2019 | 2021 | Moyenne |
|---|---|---|---|---|
| V1 groupes seuls | 0,651 | 0,545 | 0,570 | 0,589 |
| V2 + passé du projet | 0,643 | 0,550 | 0,562 | 0,585 |
| **V3 + passé et note (retenue)** | 0,782 | 0,583 | 0,684 | **0,683** |
| V4 + passé, note et budget | 0,761 | 0,555 | 0,683 | 0,666 |
| *Note officielle seule* | 0,730 | 0,610 | 0,660 | 0,667 |

Vrais retards trouvés dans une liste de 10 (résultat moyen en cas d'égalité) :

| | 2018 | 2019 | 2021 | Total sur 30 |
|---|---|---|---|---|
| **V3** | 3,7 | 3,0 | 4,0 | **10,7** |
| Note officielle | 3,3 | 1,7 | 3,0 | 8,0 |
| Au hasard | 1,1 | 1,4 | 1,8 | 4,3 |

La fourchette à 80 % contient la réalité dans 268 cas sur 325, soit 82 %.

## Ce qu'il faut en penser

- Sur ces trois éditions, le radar fait mieux que le hasard, et **à peine mieux que la note officielle**. L'écart est trop petit pour conclure.
- **La cible de 6 sur 10 paraît hors de portée** : le radar trouve ici 3 à 4 vrais retards sur 10. La cible n'est pas modifiée ; le test final dira le vrai chiffre.
- Le passé du projet n'apporte rien quand on l'ajoute seul.
- Je n'ai pas essayé d'autres versions : avec 58 retards seulement, on finirait par en trouver une bonne par hasard.
- Ces chiffres ont servi à choisir : ils sont plutôt optimistes. Seul le test final (étape 10) compte.

## Lire une ligne du radar

Exemple, édition 2026, rang 1 : East Coast Mainline Programme. Risque estimé 53 %. Dans son groupe (infrastructure, fin dans moins de 2 ans), 18 cas passés sur 60 ont eu un retard important. Le projet est noté rouge et a déjà glissé, ce qui augmente le risque. Fin promise : mai 2027. Fourchette à 80 % : de mai 2027 à mai 2031.

La fourchette vient du groupe seul : elle ne tient pas compte de la note ni du passé du projet.

## Dans Databricks

`gold.fait_prevision` contient les éditions 2018, 2019, 2021 et 2022 à 2026. Celles de 2022 à 2025 ont été ajoutées par le test final (étape 10). Relancer : `python src/executer.py --sans-depot --depuis 06_radar`. Les 397 prévisions de 2018, 2019 et 2021 sont identiques sur le PC et dans Databricks.

## Essai d'amélioration : règles écrites avant de voir un résultat (26 décembre 2026)

Le premier réglage était faible. **Un seul** autre essai est fait, avant le test final.

- **Plus d'années de vérification :** 2015, 2016, 2017, 2018, 2019 et 2021. Les éditions 2023 à 2026 ne sont toujours pas chargées.
- **Une autre façon de calculer :** une régression logistique, qui pèse tous les indices ensemble au lieu de les multiplier.
- **Cinq familles d'indices**, testées une par une, puis toutes ensemble : temps (reste à faire, part écoulée, ancienneté), taille (budget, coût), ministère, trajectoire (note qui se dégrade, nombre de retards), mots (listes de mots fixées d'avance, cherchées dans les commentaires).
- **Règle de choix :** la meilleure version remplace le radar actuel si elle classe mieux d'au moins 0,02 en moyenne, dans au moins 4 éditions sur 6, sans trouver moins de retards. Sinon, le radar actuel reste.
- *À dire :* les listes de mots ont été écrites après la lecture de 80 commentaires (étape 8), sans connaître la suite de ces projets.

### Résultat : aucune amélioration, le radar actuel est gardé

| Version | Classement moyen (0,5 = hasard) | Vrais retards trouvés sur 60 |
|---|---|---|
| Hasard | 0,500 | 8,2 |
| Note officielle | 0,631 | 15,0 |
| **Radar actuel (V3)** | 0,630 | **18,3** |
| Régression, mêmes indices | 0,641 | 19,8 |
| + mots | 0,639 | 20,0 |
| + temps | 0,638 | 20,0 |
| + trajectoire | 0,643 | 19,5 |
| + taille | 0,629 | 16,0 |
| + ministère | 0,609 | 8,0 |
| + tout | 0,610 | 11,0 |

- Aucune version ne gagne les 0,02 demandés. Les écarts de 1 ou 2 retards sur 60 peuvent venir du hasard.
- **Ajouter tous les indices fait moins bien** : avec 110 retards en 6 éditions, le calcul apprend des coïncidences.
- Sur ces six éditions, le radar ne classe pas mieux l'ensemble des projets que la note officielle ; il trouve un peu plus de retards dans ses 10 premiers.
- Conclusion : la limite semble venir des données publiées, plus que du calcul testé ici. Le code de l'essai est gardé dans `src/modele.py` et `src/ameliorer_radar.py`, mais le radar ne l'utilise pas.

## Avec ou sans les signaux de l'IA : règles écrites avant de voir un résultat (30 décembre 2026)

L'IA a fini de lire les 2 080 commentaires. **La question (règle R21) :** ses réponses aident-elles à classer les projets ?

- **Éditions :** 2015, 2016, 2017, 2018, 2019 et 2021, comme dans l'essai précédent. Les éditions 2023 à 2026 ne sont pas chargées et le test final n'est pas relancé.
- **Trois indices**, ajoutés un par un puis ensemble : le nombre de signaux faibles (0, 1, 2 ou 3), un retard déjà annoncé dans le texte (oui ou non), le ton (rassurant, prudent, inquiet).
- **Même calcul que pour la note et le passé :** un indice deux fois plus fréquent chez les projets en retard multiplie la cote par deux. Un projet sans commentaire forme un groupe à part.
- **Les signaux aident** si une version classe mieux d'au moins 0,02 en moyenne, dans au moins 4 éditions sur 6, sans trouver moins de retards. Sinon, on écrit qu'ils n'apportent rien.
- **Dans tous les cas, le radar principal ne change pas.** Le test final est déjà fait, et il n'y a plus de données neuves pour vérifier un nouveau radar.

### Résultat : les signaux n'aident pas assez, le radar reste sans eux

| Version | Classement moyen (0,5 = hasard) | Éditions où elle classe mieux | Vrais retards trouvés sur 60 |
|---|---|---|---|
| **Radar sans signaux** | 0,630 | | **18,3** |
| + signaux faibles | 0,639 | 3 sur 6 | 16,0 |
| + retard annoncé | 0,632 | 4 sur 6 | 17,0 |
| + ton | 0,662 | 5 sur 6 | 17,3 |
| + les trois | 0,647 | 4 sur 6 | 17,0 |

- **Aucune version ne remplit les trois conditions.** Toutes trouvent un peu moins de retards dans leurs 10 premiers projets.
- **Le ton est l'indice le plus proche du but.** Il classe mieux l'ensemble des projets (+0,032), mais il trouve 1 retard de moins sur 60. La règle n'est pas changée après coup pour le faire passer.
- Un écart de 1 ou 2 retards sur 60 peut venir du hasard.

**Ce que le ton dit quand même.** Part des projets qui ont annoncé un retard important dans le rapport suivant (toutes les éditions jusqu'à 2021, sauf 2020) :

| Ton du commentaire, selon l'IA | Projets | Retards ensuite | Part |
|---|---|---|---|
| Rassurant | 518 | 48 | 9 % |
| Prudent | 468 | 89 | 19 % |
| Inquiet | 96 | 15 | 16 % |

Un commentaire rassurant est suivi de deux fois moins de retards qu'un commentaire prudent. Un commentaire inquiet n'est pas pire qu'un commentaire prudent, mais il n'y a que 96 cas.

**Limites :** les textes sont anciens et publics. Le modèle d'IA a pu les voir pendant son entraînement, avec la suite de l'histoire. Son ton pourrait donc paraître plus utile qu'il ne l'est.

Relancer : `python src/comparer_signaux.py`. Tous les chiffres : [09_signaux.json](resultats/09_signaux.json).
