"""Liste des tâches du projet : (étape, titre, description, déjà faite)."""

ETAPES = {
    0: "préparation", 1: "besoin", 2: "faisabilité", 3: "cahier des charges",
    4: "architecture", 5: "organisation", 6: "bronze et silver", 7: "gold",
    8: "signaux faibles", 9: "radar", 10: "preuve", 11: "power bi et mise en ligne",
    99: "plus tard",
}

_R = "Règles : docs/03_cahier_des_charges.md, "

TACHES = [
    (0, "Préparer le dépôt et protéger les secrets", "Voir docs/00_preparation.md.", True),
    (1, "Écrire l'expression du besoin en une page", "Voir docs/01_besoin.md.", True),
    (2, "Télécharger les 14 éditions et mesurer la faisabilité", "Voir docs/02_faisabilite.md.", True),
    (3, "Fixer le périmètre, les règles et le protocole de preuve", "Voir docs/03_cahier_des_charges.md.", True),
    (4, "Dessiner l'architecture et choisir le modèle d'IA", "Voir docs/04_architecture.md.", True),
    (5, "Créer le tableau et la liste des tâches", "Voir docs/05_organisation.md.", True),

    (6, "Créer le compte Databricks et connecter le PC", "À faire par une personne.\n\nTerminé quand : une requête simple lancée depuis le PC répond.", False),
    (6, "Bronze : déposer les fichiers et charger chaque cellule", "Copie fidèle, aucune correction. Commencer par 2025 et 2026.\n\nTerminé quand : le nombre de fichiers et leurs empreintes sont identiques au catalogue.", False),
    (6, "Silver : harmoniser les colonnes, les dates, les notes et les montants", _R + "R1 à R3, R8, R9, R16, R17.\n\nTerminé quand : chaque valeur illisible est dans la table des rejets, avec sa raison.", False),
    (6, "Silver : identifiant stable d'une édition à l'autre", _R + "R10, R11.\n\nTerminé quand : aucun projet n'est en double dans une édition.", False),
    (6, "Relire à la main les noms de projets rapprochés", "À faire par une personne : les noms proches ne sont acceptés qu'après relecture (R10).", False),
    (6, "Supprimer les noms des responsables en Silver", "Terminé quand : un test vérifie que la colonne n'existe ni en Silver ni en Gold.", False),

    (7, "Gold : construire le schéma en étoile", "Tables décrites dans docs/04_architecture.md.\n\nTerminé quand : chaque ligne de fait trouve sa ligne dans chaque dimension.", False),
    (7, "Gold : calculer l'historique des promesses et les retards", _R + "R4 à R7. Fonctions F1 et F2.", False),
    (7, "Tests de qualité automatiques", "Doublons, dates impossibles, notes inconnues, totaux 2025 et 2026 identiques aux rapports officiels.", False),
    (7, "Dictionnaire des données", "Chaque colonne de Gold : sens, unité, origine, valeurs possibles.", False),
    (7, "Ajouter les éditions 2013 à 2024", "Remonter année par année, avec les mêmes tests.", False),

    (8, "Écrire la consigne de l'IA et la liste des signaux", "À écrire avant toute relecture, puis ne plus la modifier.", False),
    (8, "Classer les commentaires avec Groq", "2 376 fiches, avec reprise automatique quand le quota du jour est atteint. Fonction F3.", False),
    (8, "Contrôler que chaque citation existe mot pour mot", _R + "R19. Cible : 100 % des citations conservées existent dans le texte d'origine.", False),
    (8, "Relire 80 commentaires", "À faire par une personne, jamais par une IA (R20). Le taux d'accord est publié.", False),

    (9, "Former les groupes de projets comparables", _R + "R12 à R15.", False),
    (9, "Calculer le risque, la fourchette et la liste des 10", "Fonctions F4 et F5. Réglage sur les éditions 2018, 2019 et 2021 seulement.", False),
    (9, "Comparer le radar avec et sans les signaux faibles", _R + "R21. Sur les éditions de réglage seulement.", False),

    (10, "Vérifier qu'aucune donnée du futur n'est utilisée", "Un test échoue si une prévision de l'édition N lit une édition suivante.", False),
    (10, "Lancer le test final sur les éditions 2022 à 2025", "Une seule fois. Cibles : au moins 24 vrais retards sur 40 ; fourchette à 80 % juste dans 70 à 90 % des cas.", False),
    (10, "Comparer avec « rien ne change » et avec la note officielle", "Écart publié avec un intervalle à 95 %. Si l'avantage n'est pas démontré, l'écrire.", False),
    (10, "Publier les retards que le radar a ratés", "Fonction F6. Pas de cible, mais le chiffre est obligatoire.", False),

    (11, "Power BI : connexion, relations et mesures DAX", "Connexion à Databricks, ou fichiers Parquet en secours.", False),
    (11, "Power BI : les 4 pages", "Portefeuille, machine à remonter le temps, radar, fiche projet.", False),
    (11, "Excel : fichier de contrôle avec Power Query", "Refait les totaux depuis les fichiers d'origine, sans passer par Databricks. Il faut une version d'Excel.", False),
    (11, "Vérifier 15 chiffres de Power BI en SQL", "Cible : 15 sur 15 identiques.", False),
    (11, "README en français et en anglais", "Résultats, limites, licence des données, aucun lien officiel avec le gouvernement britannique, raison d'utiliser PySpark.", False),
    (11, "Vidéo de démonstration de 90 secondes", "Choisir un projet, reculer de 3 ans, montrer l'avertissement, puis ce qui s'est passé.", False),
    (11, "Vérifier l'historique et rendre le dépôt public", "Décision à prendre par une personne, après contrôle des secrets et des données.", False),

    (99, "Version 2 : coûts et Microsoft Fabric", "Seulement si la version 1 fonctionne. L'essai de Fabric dure 60 jours.", False),
]
