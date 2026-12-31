# Étape 8 : les signaux faibles

## Règles écrites avant de voir un résultat (26 décembre 2026)

- La liste des signaux et la consigne sont dans [src/signaux.py](../src/signaux.py). Elles ne changent plus après le premier résultat.
- 80 commentaires sont tirés au sort : 10 par édition (2018, 2019, 2021 à 2026). L'IA les lit en premier, puis ils sont relus.
- Pour chaque phrase citée, la relecture dit si elle correspond bien au signal. Pour chaque commentaire, elle dit si l'IA a oublié un signe d'alerte.
- **Seuil : si moins de 80 % des phrases relues sont jugées justes, les signaux n'entrent pas dans le calcul du radar.** Ils restent affichés comme aide à la lecture.
- La relecture se fait sans montrer si le projet a glissé ensuite.

## Comment ça marche

1. `python src/classer_signaux.py --preparer` copie les commentaires de Gold sur le PC : 2 080 fiches sur 2 134 en ont un.
2. L'IA (Groq, `gpt-oss-120b`) les lit par lots. Le nom du projet et l'année ne sont pas ajoutés au texte envoyé, mais un commentaire peut les citer lui-même.
3. Le programme cherche chaque citation dans le texte d'origine. Seuls les espaces, les guillemets et les tirets peuvent changer de forme. Une citation introuvable est rejetée et comptée.
4. `python outils/relire_signaux.py` ouvre la page de relecture ; `--bilan` calcule le taux d'accord.
5. `python src/executer.py --sans-depot --depuis 05_signaux` range le tout dans `dim_signal`, `fait_lecture` et `fait_signal`, après une deuxième vérification des citations.

Une citation exacte prouve que la phrase existe. Elle ne prouve pas que l'IA l'a bien comprise : c'est le rôle de la relecture.

## Limites

- Les signaux n'ont pas eu de relecture humaine. Deux modèles peuvent se tromper de la même façon : le taux d'accord n'est pas une preuve de justesse.
- Le relecteur a vu la réponse de la première IA avant de juger. Il a pu être influencé.
- Le quota gratuit de Groq est de 100 requêtes et 200 000 jetons par jour. La lecture complète a pris du 26 au 30 décembre 2026.

## Relecture par un deuxième modèle (26 décembre 2026)

Les 80 commentaires ont été relus par un deuxième modèle d'IA, différent de celui qui les a lus. Ses avis sont dans [signaux_relus_ia.json](../donnees_reference/signaux_relus_ia.json). La règle R20 prévoyait une relecture humaine : ce changement est écrit dans le [cahier des charges](03_cahier_des_charges.md).

| | Justes | Faux | Je ne sais pas | Taux |
|---|---|---|---|---|
| Toutes les phrases | 58 | 14 | 2 | 81 % |
| Retard déjà annoncé | 20 | 0 | 0 | 100 % |
| **Signaux faibles seuls** | 38 | 14 | 2 | **73 %** |

- Le total passe le seuil de 80 % de justesse, grâce aux retards déjà annoncés, faciles à trouver. Les signaux faibles seuls ne l'atteignent pas.
- L'IA oublie un signe d'alerte dans 27 commentaires sur 80.
- Avant ce contrôle, le programme avait déjà rejeté 11 signaux sur 85, dont 10 citations introuvables.
- La consigne n'a pas été changée après ces résultats.
- **Décision :** le radar principal n'utilise pas les signaux. Une version avec signaux est calculée à côté, pour voir s'ils apportent quelque chose (règle R21).

## Lecture complète : terminée (30 décembre 2026)

- **2 080 commentaires lus sur 2 080**, en 189 appels à l'IA.
- **1 825 signaux gardés, 264 rejetés** par le programme, dont 242 parce que la citation n'existe pas dans le texte.
- Signaux gardés : 439 « dépend d'un tiers », 331 « retard déjà annoncé », 296 « planning tendu », 272 « date incertaine », 249 « manque de moyens », 238 « difficulté non résolue ».
- Ton : 1 011 prudents, 824 rassurants, 245 inquiets.
- Dans Databricks, chaque citation gardée a été cherchée une deuxième fois dans le texte : aucune ne manque.

Les signaux aident-ils le radar ? Réponse dans [09_radar.md](09_radar.md) : pas assez pour les utiliser.
