# Étape 10 : la preuve

## Règles écrites avant le test (26 décembre 2026)

Elles complètent le protocole du [cahier des charges](03_cahier_des_charges.md).

- **Une seule mesure**, sur les prévisions faites avec les éditions 2022, 2023, 2024 et 2025 : 4 listes de 10 projets. Le programme refuse de recommencer si le résultat existe.
- **Le radar est celui de l'étape 9**, sans modification. Il réapprend chaque année avec les seules éditions déjà parues ; le programme vérifie que retirer les éditions suivantes ne change rien.
- **Note officielle :** en cas d'égalité, résultat moyen de tous les choix possibles.
- **Intervalle à 95 %** de l'écart entre le radar et la note : 2 000 tirages au sort des projets, chaque projet gardant toutes ses éditions.
- Une répétition a été faite sur 2018, 2019 et 2021 pour corriger le programme.

*À dire :* un horizon de 2 ans a aussi été regardé après le réglage, sur 2015 à 2018 seulement. Le radar trouvait 15,5 retards sur 40, contre 8,2 au hasard, au lieu de 11,3 contre 5,0 à 1 an. Le gain sur le hasard n'était pas meilleur : l'horizon de 1 an est gardé.

## Résultat du test final

| Mesure | Cible | Résultat | |
|---|---|---|---|
| Vrais retards dans les listes du radar | au moins 24 sur 40 | **12 sur 40** | ratée |
| Mieux que la note officielle | oui | 12 contre 12,8 | **avantage non démontré** |
| Fourchette à 80 % | juste dans 70 à 90 % des cas | **502 sur 630, soit 80 %** | atteinte |
| Retards importants ratés | pas de cible | **156 sur 168** | publié |

Au hasard, on trouverait 8,9 retards sur 40. L'écart radar - note est de -0,8, avec un intervalle à 95 % de -4,9 à +5,8 : il contient zéro.

| Édition | Radar | Note officielle | Hasard |
|---|---|---|---|
| 2022 | 3 | 2,1 | 1,8 |
| 2023 | 1 | 1,3 | 1,7 |
| 2024 | 2 | 5,2 | 2,6 |
| 2025 | 6 | 4,2 | 2,9 |

**Autres lectures, prévues d'avance :**

- **Sans les projets disparus ou sans date :** 12 retards sur 31 projets suivis pour le radar (39 %), 12,8 sur 35 pour la note (37 %).
- **Sans les dates dont la définition a peut-être changé :** 12 pour le radar, 11,7 pour la note.
- **Classement de tous les projets** (0,5 = hasard) : 0,611 pour le radar, 0,546 pour la note. C'est une mesure secondaire : elle ne remplace pas la cible ratée.
- **Date de fin :** le radar ne prévoit pas mieux que « rien ne change » (erreur moyenne de 14,6 mois dans les deux cas), car le décalage du milieu est presque toujours zéro.

## Ce qu'on peut dire, et ce qu'on ne peut pas dire

- **Oui :** un projet promis à une date a une fourchette de retard réaliste, calculée sur des projets semblables, et elle est juste 8 fois sur 10.
- **Non :** le radar ne sait pas désigner à l'avance les 10 projets qui vont glisser. Il ne remplace ni la note officielle ni l'avis d'un expert.
- **Avec une liste de 10, on rate forcément beaucoup de retards** : il y en a environ 42 par an. Même une liste parfaite en raterait 128 sur 168.
- **Pourquoi ?** Un rapport public par an donne peu d'indices, et le mélange change : la part de retards est passée de 15 % pendant le réglage à 22 % pendant le test. Ce sont des explications possibles, pas des preuves.

**Conséquence pour le rapport Power BI :** l'historique des promesses et la fourchette passent au premier plan. La liste du radar est affichée avec son résultat réel, comme une aide au tri.

Le radar ne sera plus réglé sur ces années : elles ont été vues.

## Ajout après le test : des dates contestables en 2026

En construisant le rapport Power BI, on a vu que 12 des 49 retards de 2026 sont contredits par le commentaire officiel (« la date n'a pas changé »). Trois des 6 retards trouvés par le radar en 2025 sont concernés : Protector, E7 Wedgetail et Land ISTAR. Le résultat publié suit la colonne officielle, comme prévu par les règles, et le test n'a pas été relancé. Détail : [11_power_bi.md](11_power_bi.md).
