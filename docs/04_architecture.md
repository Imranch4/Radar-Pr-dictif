# Étape 4 : architecture

## Le schéma

```mermaid
flowchart LR
  subgraph PC["Mon ordinateur"]
    A["Fichiers gov.uk<br/>2013 à 2026"]
    IA["Lecture des commentaires<br/>par le modèle d'IA"]
    C["Contrôle des citations<br/>mot pour mot"]
  end
  subgraph DB["Databricks Free Edition"]
    V["Volume<br/>fichiers déposés"]
    B["BRONZE<br/>données brutes"]
    S["SILVER<br/>données nettoyées"]
    G["GOLD<br/>schéma en étoile"]
    R["Radar et preuve"]
  end
  P["Power BI<br/>4 pages"]
  X["Excel<br/>contrôle"]
  A --> V --> B --> S --> G
  S -->|"commentaires sans noms de responsables"| IA --> C -->|"signaux validés"| G
  G --> R --> G
  G --> P
  G --> X
```

GitHub conserve le code et la documentation. GitHub Actions lance les tests à chaque modification.

## Les trois couches

| Couche | Rôle | Tables prévues |
|---|---|---|
| **Bronze** | Copie fidèle, rien n'est corrigé | `fichier` (nom, année, empreinte), `cellule` (fichier, ligne, colonne, valeur) |
| **Silver** | Une ligne par projet et par édition : dates, notes, montants et identifiant stable | `projet_edition`, `correspondance_nom`, `rejet` (ce qui n'a pas pu être lu, et pourquoi) |
| **Gold** | Schéma en étoile, prêt pour Power BI | Voir ci-dessous |

**Pourquoi une table `cellule` en Bronze ?** Les tableaux sont tantôt couchés, tantôt debout, avec des colonnes qui changent. Enregistrer chaque case avec sa position permet de tout charger de la même façon, sans rien perdre ni interpréter.

**Le nom des responsables** reste dans Bronze, qui n'est pas publiée. Il est supprimé en Silver.

## Le schéma en étoile

| Table | Contenu | Une ligne = |
|---|---|---|
| `fait_promesse` | Date de fin, écart avec l'édition précédente, note, montants de l'année | Un projet dans une édition |
| `fait_signal` | Type de signal et phrase exacte | Un signal dans un commentaire |
| `fait_prevision` | Rang, risque, fourchette de retard, nombre de cas comparés | Un projet, une édition, une méthode |
| `dim_projet` | Nom, premier et dernier rapport | Un projet |
| `dim_edition` | Année, date du relevé, écart en mois | Une édition |
| `dim_ministere`, `dim_categorie`, `dim_note` | Listes de référence | Une valeur |

## Le rôle de chaque outil

| Outil | Rôle | Pourquoi |
|---|---|---|
| Python | Téléchargement, règles de lecture, appel à l'IA | Les règles sont testées automatiquement sur GitHub |
| Databricks, PySpark, Delta | Bronze, Silver, Gold | C'est l'architecture demandée par l'offre |
| SQL | Gold et contrôle des 15 chiffres | Lisible par un analyste |
| Power BI | Rapport de 4 pages, données importées | Le rapport s'ouvre même si Databricks est coupé |
| Excel | Contrôle indépendant avec Power Query | Un deuxième calcul peut révéler une erreur du premier |

**PySpark n'est pas nécessaire ici.** Environ 2 500 lignes tiennent largement dans Python ou Excel. On l'utilise pour pratiquer l'architecture demandée, et on le dit.

## Les contraintes

- **Internet limité dans Databricks.** Le téléchargement et l'IA tournent sur le PC, pas dans Databricks.
- **Quota de Databricks.** S'il est dépassé, le calcul est coupé. Tout le code peut être relancé sans créer de doublons.
- **Connexion de Power BI.** Microsoft documente la connexion avec l'adresse du serveur, le chemin HTTP et un jeton. La documentation de Free Edition n'en parle pas : à tester. Solution de secours : exporter Gold en Parquet.
- **Pas de Java sur le PC.** Les règles de lecture sont en Python simple, testables partout ; seules les étapes Spark se testent dans Databricks.

Sources : [limites de Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), [connexion de Power BI Desktop](https://learn.microsoft.com/en-us/azure/databricks/partners/bi/power-bi-desktop).

## Le modèle d'IA

**Le travail à faire :** 2 376 fiches (un projet dans une édition) ont un commentaire utilisable, soit environ 560 000 jetons à lire. Un jeton est un morceau de mot ; le compte est estimé à partir du nombre de caractères.

| | Groq, `gpt-oss-120b` | Google Gemini Flash | Ollama, `qwen2.5:7b` |
|---|---|---|---|
| Où | En ligne | En ligne | Sur le PC |
| Prix | Gratuit | Gratuit | Gratuit |
| Limite | 100 requêtes et 200 000 jetons par jour (1) | Non vérifiée | La mémoire et la vitesse du PC |
| Durée estimée | 5 à 6 jours, reprise automatique | Inconnue | Plus de 10 heures de calcul (2) |
| Données | Non conservées par défaut ; journaux techniques jusqu'à 30 jours, désactivables | Utilisées pour améliorer les produits Google | Ne quittent pas le PC |

(1) Tableau de la page officielle de Groq. Le texte de la page le rattache à l'offre « Developer » : la limite exacte du compte se lit dans ses réglages.
(2) Extrapolation : `qwen2.5:1.5b` a lu environ 180 à 290 jetons par seconde et en a écrit 20 à 25 sur ce PC, et le modèle 7b est environ 4 à 5 fois plus lourd. Il n'a pas été lancé, faute de mémoire libre (3,8 Go).

Les commentaires sont déjà publics : les envoyer en ligne ne révèle rien. Les noms des responsables sont retirés avant l'envoi.

Sources : [limites de Groq](https://console.groq.com/docs/rate-limits), [données chez Groq](https://console.groq.com/docs/your-data), [tarifs de Gemini](https://ai.google.dev/gemini-api/docs/pricing).

**Choix (26 décembre 2026) : Groq avec `gpt-oss-120b`**, et Ollama en secours. Raisons : un modèle bien plus gros, un PC qui reste utilisable, et des textes déjà publics. La qualité n'est pas supposée : elle sera mesurée sur 80 commentaires relus (par un modèle différent, voir docs/08_signaux.md).
