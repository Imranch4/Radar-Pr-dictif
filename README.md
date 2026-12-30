# Projet Clair, le radar des grands projets

[![Tests](https://github.com/Imranch4/Radar-Pr-dictif/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/Radar-Pr-dictif/actions/workflows/tests.yml) · [English version](README.en.md) · [**Vidéo (1 min 19)**](docs/video/projet-clair.mp4)

**Quand un grand projet annonce une date de fin, que vaut cette date ?** Projet Clair rassemble 14 rapports annuels officiels sur les grands projets publics britanniques (2013 à 2026, 699 projets) et montre comment les promesses ont bougé.

![Machine à remonter le temps](docs/images/machine.png)

*Le réseau radio des services d'urgence : sept rapports promettent décembre 2020, le dernier annonce novembre 2030.*

## Ce qu'on découvre

- **49 projets sur 138 (36 %) ont reculé d'au moins 6 mois dans le rapport 2026.** C'est la part la plus haute depuis le début de la série.
- **Le rapport officiel de 2026 se contredit sur 12 projets.** Le commentaire dit que la date de fin n'a pas changé, mais la date publiée a reculé d'au moins 6 mois. Pour le drone Protector, la colonne dit juin 2030 et le commentaire juin 2026. On ne sait pas laquelle est juste : c'est une question à poser au chef de projet. Si les commentaires avaient raison, la part de retards serait de 27 %.
- **Une fourchette de dates réaliste est possible.** Calculée d'après des projets semblables, elle était juste dans 502 cas sur 630 (80 %) au test final.

## Ce qui n'a pas marché

Le projet cherchait aussi à désigner à l'avance les 10 projets qui allaient glisser. **La cible est ratée.**

| Test final, 4 listes de 10 projets (2022 à 2025) | Vrais retards trouvés |
|---|---|
| Cible fixée avant le test | 24 sur 40 |
| **Radar** | **12 sur 40** |
| Note officielle du gouvernement | 12,8 sur 40 |
| Au hasard | 8,9 sur 40 |

Le radar ne fait pas mieux que la note officielle, et il rate 156 retards sur 168. La liste reste dans le rapport comme aide au tri, avec ce résultat affiché à côté. Les règles étaient écrites avant le test, lancé une seule fois : [la preuve](docs/10_preuve.md).

## Le rapport Power BI

| Page | Question |
|---|---|
| Machine à remonter le temps | Que promettait-on chaque année ? |
| Portefeuille | Où sont les retards ? |
| À vérifier | Où le rapport officiel se contredit-il ? |
| Fiche projet | Jusqu'où la date peut-elle reculer ? |
| Radar | Quels projets regarder en premier ? |

![À vérifier](docs/images/a_verifier.png)

<details>
<summary>Voir les trois autres pages</summary>

![Portefeuille](docs/images/portefeuille.png)
![Fiche projet](docs/images/fiche_projet.png)
![Radar](docs/images/radar.png)

</details>

Le rapport n'est pas publié en ligne : la publication demande une licence Power BI payante. La vidéo et les captures le remplacent.

## Comment ça marche

```mermaid
flowchart LR
  A["Fichiers officiels<br/>gov.uk"] --> B["Bronze<br/>copie exacte"]
  subgraph Databricks
    B --> S["Silver<br/>nettoyé, sans noms<br/>de responsables"] --> G["Gold<br/>schéma en étoile"]
  end
  G --> P["Power BI<br/>5 pages"]
  G --> X["Excel<br/>contrôle"]
  S --> IA["IA : lecture<br/>des commentaires"] --> G
```

**Outils :** Databricks Free Edition (PySpark, Delta, SQL), Python, Power BI, Excel (Power Query), Groq (`gpt-oss-120b`), GitHub Actions.

**PySpark n'est pas nécessaire pour ce volume.** Environ 2 500 lignes tiennent dans Excel. Il est utilisé pour pratiquer une architecture qui servirait sur de gros volumes.

## Comment les chiffres sont vérifiés

- **Power BI et SQL :** 15 chiffres sur 15 identiques.
- **Excel et Databricks :** les retards sont recalculés avec Power Query, et les 14 rapports donnent les mêmes totaux ([classeur](excel/controle.xlsx)).
- **Fichiers d'origine :** un code séparé relit les fichiers Excel officiels, alors que la chaîne lit les CSV.
- **Dans Databricks :** 20 contrôles bloquent la chaîne en cas d'erreur.
- **Sur GitHub :** 92 tests se lancent à chaque modification.

## Les limites

- **Un recul de date n'est pas un échec**, et une note rouge non plus : c'est une alerte. Un projet qui disparaît du rapport n'est pas forcément terminé.
- **Le radar ne donne jamais une certitude**, mais une fourchette et le nombre de projets comparés.
- **L'IA qui lit les commentaires n'influence pas le radar.** Elle cite toujours la phrase exacte, mais seulement 73 % de ses signaux faibles ont été jugés justes. Après la lecture des 2 080 commentaires, le radar a été comparé avec et sans ces signaux : le gain est trop fragile pour les garder ([détail](docs/09_radar.md)).
- **Des vérifications ont été faites par un assistant IA, pas par une personne :** 80 commentaires et 86 couples de noms de projets proches. C'est indiqué dans les documents.
- **Le rapport 2021 couvre 18 mois** au lieu de 12. Il est exclu des calculs du radar.

## Relancer le projet

Il faut Python 3.13 et un compte Databricks Free Edition. Copier `.env.example` en `.env`, puis le remplir : ce fichier ne va jamais sur GitHub.

```bash
pip install -r requirements.txt -r requirements-databricks.txt
pytest -q                                            # les tests, sans Databricks
python src/telecharger_donnees.py                    # les fichiers officiels
python src/executer.py {2013..2026}                    # Bronze, Silver, Gold et contrôles
python src/executer.py --sans-depot --depuis 06_radar
python src/exporter_power_bi.py                      # les données du rapport
```

Les commandes sont écrites pour Git Bash. Ouvrir ensuite `powerbi/Projet Clair.pbip` dans Power BI Desktop.

## La documentation

[Besoin](docs/01_besoin.md) · [Faisabilité](docs/02_faisabilite.md) · [Règles](docs/03_cahier_des_charges.md) · [Architecture](docs/04_architecture.md) · [Bronze et Silver](docs/06_bronze_silver.md) · [Gold](docs/07_gold.md) · [Signaux](docs/08_signaux.md) · [Radar](docs/09_radar.md) · [Preuve](docs/10_preuve.md) · [Power BI, Excel et vidéo](docs/11_power_bi.md) · [Dictionnaire des données](docs/dictionnaire.md)

## Données et mentions

Source : [Major projects data](https://www.gov.uk/government/collections/major-projects-data), gov.uk, sous [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). On analyse des projets, pas des personnes : le nom des responsables est supprimé dès le nettoyage.

Projet personnel, **sans aucun lien officiel** avec le gouvernement britannique.
