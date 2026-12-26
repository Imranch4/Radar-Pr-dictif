# Étape 0 : préparation

| Élément | Choix | Pourquoi |
|---|---|---|
| Données | Jamais sur GitHub | Lourdes, retéléchargeables, et elles contiennent des noms de responsables |
| Secrets | Fichier `.env` local, modèle dans `.env.example` | Une clé publiée doit être considérée comme volée |
| Calcul | Databricks Free Edition | Gratuit, avec PySpark, Delta et SQL |
| Rapport | Power BI au format `.pbip` | Fichiers texte, donc modifications visibles dans Git |

## Limites de Databricks Free Edition

D'après la [documentation officielle](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), consultée le 26 décembre 2026 :

- calcul *serverless* seulement : Databricks gère les machines, on ne crée pas de cluster ;
- quota d'usage : s'il est dépassé, le calcul est coupé pour le reste de la journée, ou du mois dans les cas extrêmes ;
- un seul SQL Warehouse, de taille 2X-Small ;
- accès à Internet limité à quelques domaines : les fichiers sont téléchargés sur le PC, puis déposés dans Databricks ;
- usage non commercial uniquement.
