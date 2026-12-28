# Étape 11 : le rapport Power BI

![Machine à remonter le temps](images/machine.png)

## Les 5 pages

| Page | Question | Contenu |
|---|---|---|
| Machine à remonter le temps | Que promettait-on chaque année ? | La date de fin annoncée dans chaque rapport, de 2013 à 2026 |
| Portefeuille | Où sont les retards ? | Part de projets en retard, par ministère, et les plus grands reculs |
| À vérifier | Où le rapport officiel se contredit-il ? | Le texte dit « inchangé », la date publiée a reculé |
| Fiche projet | Que valent les dates de ce projet ? | Fourchette, cas semblables, commentaires officiels |
| Radar | Lesquels regarder en premier ? | La liste de 10, avec son vrai résultat au test final |

Le cahier des charges prévoyait 4 pages. La page « À vérifier » a été ajoutée après une découverte faite en construisant le rapport.

## La découverte : 12 contradictions en 2026

Dans 12 projets du rapport 2026, le commentaire dit que la date de fin n'a pas changé, alors que la date publiée dans la colonne d'à côté a reculé d'au moins 6 mois. Exemple, le drone Protector : la colonne dit 30/06/2030, le commentaire dit « remained the same at 30/06/2026 ». Vérifié dans le fichier officiel brut : il n'y a qu'une seule colonne de date de fin.

- Cela concerne 12 des 49 retards importants de 2026, dont 9 au ministère de la Défense. Il y en a 2 en 2024.
- **On ne sait pas lequel des deux est juste.** Pour Protector, le commentaire ajoute qu'une révision des dates attend une approbation.
- **Conséquence sur nos chiffres :** les retards de 2026 suivent la colonne officielle. Si les 12 commentaires avaient raison, il resterait 37 retards sur 138 (27 % au lieu de 36 %). Dans le test final, 3 des 12 retards trouvés par le radar sont dans ce cas. Le test n'a pas été relancé.
- Le repérage cherche une phrase type. D'autres contradictions, écrites autrement, peuvent exister.

![À vérifier](images/a_verifier.png)

## Le modèle

8 tables, 10 relations, 24 mesures. `Promesses` et `Prévisions` sont au centre, entourées des mêmes listes (projets, rapports, ministères, catégories, notes). Chaque mesure a une description.

- **Données importées depuis des fichiers Parquet**, exportés de Gold : le rapport s'ouvre sans Databricks et sans clé.
- **Le modèle et les pages sont écrits par un programme**, [outils/creer_powerbi.py](../outils/creer_powerbi.py), puis enregistrés par Power BI Desktop au format projet (`.pbip`), lisible dans Git.
- **Le serveur MCP officiel de Microsoft** « Power BI Modeling » contrôle le modèle, recharge les données et lit les chiffres.

## Le contrôle

**15 chiffres sur 15 sont identiques** entre Power BI et le SQL lancé dans Databricks. Dix partent de Silver, et non de Gold. Détail : [11_powerbi.json](resultats/11_powerbi.json).

## Refaire le rapport

1. `python src/exporter_power_bi.py` copie Gold dans `C:/Users/Public/projet-clair`.
2. Ouvrir `powerbi/Projet Clair.pbip`, puis cliquer sur « Actualiser ». Sur un autre PC, changer le paramètre `Dossier`.
3. `python outils/verifier_powerbi.py` compare les 15 chiffres.

## La vidéo

[projet-clair.mp4](video/projet-clair.mp4) : 1 minute 19, sous-titrée, lisible sans le son. Elle est fabriquée par [outils/creer_video.py](../outils/creer_video.py) : la courbe est dessinée avec les vraies données, et le programme s'arrête si les principaux chiffres dits à l'oral ne correspondent plus aux données. La voix est une voix de synthèse (Piper, voix SIWIS, CC-BY 4.0), et la vidéo le dit.

## Le contrôle dans Excel

[controle.xlsx](../excel/controle.xlsx) recalcule les retards avec **Power Query**, sans Databricks, puis met les deux résultats côte à côte. **Les 14 rapports sont identiques** : projets, projets comparés, retards importants et retards graves. Si on change exprès un total de Databricks, la ligne passe bien à « DIFFERENT ».

- Le code est lisible dans [controle.m](../excel/controle.m). Dans Excel : Données, puis « Actualiser tout ».
- **Limite :** Excel part des dates déjà nettoyées. Il vérifie le calcul des retards, pas la lecture des dates, contrôlée à part avec les fichiers officiels (étapes 6 et 7).
- Pour refaire le classeur : `python outils/creer_excel.py`, puis `powershell -ExecutionPolicy Bypass -File outils/remplir_excel.ps1` (Windows avec Excel).
