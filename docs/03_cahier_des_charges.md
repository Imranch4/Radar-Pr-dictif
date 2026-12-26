# Étape 3 : cahier des charges

Ces règles sont fixées **avant** de construire le radar. Toute modification ultérieure sera datée et expliquée en bas de page.

## 1. Ce que fait la version 1

| # | Fonction | Besoin couvert |
|---|---|---|
| F1 | Garder, pour chaque projet, la date de fin promise dans chaque rapport de 2013 à 2026 | Conserver l'historique |
| F2 | Montrer la promesse qui bouge, et revenir à une année passée | Repérer les dérives progressives |
| F3 | Repérer dans les commentaires les phrases qui changent de ton, avec la citation exacte | Vérifier l'intuition de la directrice |
| F4 | Classer les projets par risque de retard important et en signaler 10 | Choisir les projets à examiner |
| F5 | Donner une fourchette de retard et le nombre de projets comparés | Expliquer chaque alerte |
| F6 | Rejouer le passé et publier la réussite comme les ratés | Prouver que le radar est utile, ou non |

## 2. Ce qu'elle ne fait pas

- Pas de prévision de coût, ni d'écart de coût d'une année à l'autre.
- Pas de certitude sur un projet, pas de décision automatique.
- Pas d'analyse de personnes : les noms des responsables sont supprimés en Silver.
- Pas de mise à jour en direct : les données paraissent une fois par an.
- Pas d'explication des causes : le radar signale un risque, il ne dit pas pourquoi le projet glisse.

**Plus tard, peut-être (version 2) :** les coûts, d'autres pays, Microsoft Fabric.

## 3. Les règles de gestion

### Dates

- **R1. Date du relevé.** 30 septembre de l'année précédente pour les éditions 2013 à 2020, 31 mars de l'année même à partir de 2021.
- **R2. Fourchette Low / Mid / High.** On retient la date centrale (Mid). Sans Mid, la date est absente : on ne calcule pas de moyenne. Low et High sont conservées.
- **R3. Date absente.** Exemptée, illisible ou « à définir » : la case reste vide, avec sa raison. Jamais de zéro ni de date inventée.

### Retard

- **R4. Retard important.** La nouvelle date de fin est au moins **6 mois de calendrier** après l'ancienne, entre deux rapports qui se suivent.
- **R5. Retard grave.** Même calcul, avec plus de 12 mois.
- **R6. Passage 2020 → 2021.** Il couvre 18 mois au lieu de 12. Il est affiché dans l'historique, mais exclu de l'apprentissage et des tests.
- **R7. Date avancée.** Un projet qui avance sa date n'est pas en retard. L'écart négatif est conservé.

### Coût

- **R8. Dépassement annuel.** La prévision de l'année dépasse le budget de l'année de plus de 5 %. C'est le seuil à partir duquel les fichiers officiels demandent une explication. Les deux montants viennent du même fichier.
- **R9. Coût total.** Il est affiché avec son année. Aucun écart n'est calculé entre deux éditions, car la base de prix n'est pas garantie identique.

### Projets

- **R10. Même projet d'une année à l'autre.** Dans l'ordre : identifiant officiel, puis nom identique, puis nom proche **vérifié** (voir « Modifications »). Deux identifiants officiels différents ne sont jamais fusionnés à cause d'un nom proche.
- **R11. Projet disparu.** Statut « sorti du portefeuille », jamais « terminé ».
- **R12. Projet éligible au radar.** Il a une date de fin lisible, et cette date est après le relevé. Les autres sont listés à part, avec la raison.

### Projet comparable

- **R13. Temps restant** avant la fin promise : moins de 2 ans, de 2 à 5 ans, plus de 5 ans.
- **R14. Groupe de comparaison.** On prend le premier niveau qui contient au moins **30 cas passés** :
  1. même catégorie officielle et même temps restant ;
  2. même temps restant ;
  3. tous les projets.

  Le niveau utilisé et le nombre de cas sont toujours affichés.
- **R15. Catégorie manquante.** Elle n'est publiée pour tous les projets que depuis 2019. Avant, on reprend celle du même projet dans une autre édition, si elle est toujours la même. Sinon elle reste « inconnue ».

*Pourquoi ces critères ?* Un projet informatique et un sous-marin n'ont pas les mêmes aléas, et un projet proche de sa fin n'a pas le même risque qu'un projet qui a encore dix ans. Les seuils ont été choisis d'après la **taille** des groupes, sans regarder lesquels glissent le plus. Les groupes militaires proches de la fin sont trop petits : le niveau 2 sera utilisé.

### Note officielle

- **R16. Note retenue.** Celle de l'autorité centrale ; si elle est absente, celle du responsable du projet.
- **R17. Échelle.** Rouge, ambre/rouge, ambre, ambre/vert, vert. Les deux notes intermédiaires n'existent que jusqu'à l'édition 2021 : elles sont conservées, pas converties.
- **R18. Sens.** La note mesure la confiance dans la livraison à une date donnée. Une note rouge ne veut pas dire que le projet a échoué.

### Signaux faibles

- **R19. Citation.** Toute phrase citée par l'IA doit exister mot pour mot dans le commentaire d'origine. Sinon, le signal est rejeté par le programme.
- **R20. Relecture.** 80 commentaires sont relus par une personne (changé, voir « Modifications »). Le taux d'accord est publié.
- **R21. Utilité.** Le radar est calculé avec et sans les signaux. S'ils n'apportent rien, on l'écrit.

## 4. Comment on prouvera le résultat

**Aucun regard vers le futur.** Pour faire une prévision avec l'édition N, le radar n'utilise que les données publiées jusqu'à l'édition N.

| Période | Éditions servant à prévoir | Usage |
|---|---|---|
| Réglage | 2018, 2019 et 2021 | Choisir les paramètres |
| Test final | 2022, 2023, 2024 et 2025 | Une seule mesure, à la fin : 4 listes de 10 projets |

*Limite à dire :* le taux général de retard de toutes les années a déjà été vu à l'étape 2. En revanche, le lien entre la note officielle et les retards n'a pas été regardé.

**Les deux méthodes à battre :**

- **« Rien ne change »** : la date promise sera tenue. Cette méthode ne classe pas les projets. On compare donc son erreur de date à celle du radar, et la liste du radar à un tirage au hasard.
- **La note officielle** : les 10 projets les moins bien notés, en commençant par les rouges. En cas d'égalité, on prend le résultat moyen de tous les choix possibles.

**Les cibles :**

| Mesure | Cible |
|---|---|
| Projets signalés qui ont ensuite un retard important | Au moins 24 sur 40 (6 sur 10) |
| Comparaison avec la note officielle | Plus de vrais retards trouvés, avec la même règle |
| Fourchette de retard à 80 % | Contient la réalité dans 70 à 90 % des cas |
| Retards importants ratés | Pas de cible : le chiffre est publié |

- **Projet signalé puis disparu ou sans date :** il compte comme **non confirmé** dans le résultat principal. Le résultat sans ces projets est aussi publié. La même règle vaut pour toutes les méthodes.
- **« Mieux que la note » :** l'écart est publié avec un intervalle à 95 %. Si cet intervalle contient zéro, on écrit que l'avantage n'est pas démontré.

## 5. Les livrables

Base Databricks (Bronze, Silver, Gold), rapport Power BI de 4 pages, fichier Excel de contrôle, 15 chiffres vérifiés en SQL, dictionnaire des données, README en français et en anglais, vidéo de 90 secondes.

## Modifications

Toutes datent du 26 décembre 2026 (étapes 7 et 8), avant la construction du radar.

- **R1 bis. Fichier rangé dans la mauvaise édition.** L'année budgétaire écrite dans le fichier doit correspondre à l'édition. Deux fichiers sont écartés : Environnement (Defra) sur la page 2014, qui contient les données de 2015, et Affaires étrangères (FCO) sur la page 2020, qui contient celles de 2019.
- **R4 bis. Décalage de plus de 10 ans en une édition.** Certains projets, surtout militaires, passent d'une date de livraison à une date de retrait du service, ou l'inverse. Ce n'est pas un vrai retard. La règle R4 **ne change pas**, mais ces cas portent un drapeau, et les résultats seront publiés avec et sans eux.
- **R10, précision.** Les identifiants `DOH_` et `DH_` suivis du même numéro désignent le même projet du ministère de la Santé. Le nom est comparé avec ses parenthèses : « BT LSP (South) » et « BT LSP (London) » sont deux projets.
- **R10, relecture.** La règle prévoyait une validation à la main des noms proches. Les 85 couples ont finalement été examinés par un **assistant IA**, et non par une personne, à partir du nom, de la date de début et de la description, sans regarder les dates de fin. Un couple a été ajouté. Chaque décision et sa raison sont dans [noms_relus.csv](../donnees_reference/noms_relus.csv). Quand le périmètre change (une étude devient un chantier, un programme se sépare en deux), les projets restent séparés.
- **R20, relecture (étape 8).** Les 80 commentaires ont été relus par un **assistant IA** (Claude), différent du modèle qui les a lus, et non par une personne. Le taux publié mesure donc l'accord entre deux IA. En contrepartie, le radar principal est calculé **sans** les signaux ; la version avec signaux est publiée à côté, comme un essai.
