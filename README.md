# Projet Clair, le radar des grands projets

> Projet en cours de construction. Aucun résultat n'est encore publié.

**La question :** peut-on repérer qu'un grand projet va glisser avant que son retard soit annoncé ?

## L'idée

1. **Une machine à remonter le temps** : pour chaque projet, garder la date de fin et le coût promis chaque année, et voir la promesse bouger.
2. **Des signaux faibles** : une IA repère dans les commentaires officiels les phrases qui changent de ton, et cite la phrase exacte.
3. **Une prévision par comparaison** (*reference class forecasting*) : regarder ce qui est arrivé aux projets semblables et donner une fourchette de retard probable, avec le nombre de projets comparés.

## Les données

[Major projects data](https://www.gov.uk/government/collections/major-projects-data), sur gov.uk : les grands projets publics britanniques (Government Major Projects Portfolio). La licence, les colonnes et les années disponibles seront vérifiées à l'étape de faisabilité.

## Les outils prévus

Databricks Free Edition (PySpark, Delta, SQL), Python, Power BI, Excel (Power Query), Git et GitHub Actions.

## À savoir

- Projet personnel de portfolio, **sans aucun lien officiel avec Framatome** ni avec le gouvernement britannique.
- On analyse des projets, pas des personnes : les noms des responsables seront supprimés dès le nettoyage.
