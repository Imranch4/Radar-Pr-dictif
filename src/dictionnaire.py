"""Dictionnaire des données de Gold : {table: (contenu, {colonne: (sens, unité ou valeurs, origine)})}.

Il sert deux fois : commentaires dans Databricks, et docs/dictionnaire.md
(python src/dictionnaire.py). Le notebook Gold échoue si une colonne manque ici.
"""
from pathlib import Path

DICTIONNAIRE = {
    "dim_edition": ("Une ligne par rapport annuel", {
        "edition": ("Année de l'édition, clé", "2013 à 2026", "Page gov.uk"),
        "date_releve": ("Date à laquelle les ministères ont déclaré les données", "date", "Règle R1"),
        "mois_depuis_precedente": ("Temps écoulé depuis le relevé précédent", "mois ; 18 pour 2021, vide pour 2013", "Calcul"),
        "passage_exclu": ("Vrai si l'écart avec l'édition précédente n'est pas de 12 mois", "vrai ou faux", "Règle R6"),
    }),
    "dim_projet": ("Une ligne par projet suivi", {
        "projet_id": ("Identifiant stable, clé", "identifiant officiel ; sinon SANS-ID_nom_édition", "Règle R10"),
        "nom": ("Nom le plus récent", "texte", "Fichiers officiels"),
        "premiere_edition": ("Premier rapport où le projet apparaît", "année", "Calcul"),
        "derniere_edition": ("Dernier rapport où le projet apparaît", "année", "Calcul"),
        "nb_editions": ("Nombre de rapports contenant le projet", "nombre", "Calcul"),
        "statut": ("Présence dans la dernière édition", "présent ; sorti du portefeuille (ne veut pas dire terminé)", "Règle R11"),
    }),
    "dim_ministere": ("Une ligne par ministère publié", {
        "ministere": ("Sigle, clé", "texte", "Fichiers officiels"),
        "nom_complet": ("Nom anglais du ministère", "texte", "Ajouté pour le projet"),
    }),
    "dim_categorie": ("Une ligne par catégorie de projet", {
        "categorie": ("Catégorie traduite, clé", "4 catégories, ou inconnue", "Fichiers officiels, règle R15"),
        "ordre": ("Ordre d'affichage", "nombre", "Ajouté pour le projet"),
    }),
    "dim_note": ("Une ligne par note de confiance", {
        "note": ("Note, clé", "rouge, ambre/rouge, ambre, ambre/vert, vert, sans note", "Règle R17"),
        "ordre": ("De la plus mauvaise à la meilleure", "1 à 5 ; 6 = sans note", "Ajouté pour le projet"),
        "definition": ("Sens officiel, résumé en français", "texte", "Annexe A du rapport 2024-25"),
        "couleur": ("Couleur pour les graphiques", "code hexadécimal", "Ajouté pour le projet"),
    }),
    "fait_promesse": ("Un projet dans une édition : ce qui était promis cette année-là", {
        "projet_id": ("Projet", "clé vers dim_projet", "Règle R10"),
        "edition": ("Édition", "clé vers dim_edition", "Fichiers officiels"),
        "ministere": ("Ministère cette année-là", "clé vers dim_ministere", "Fichiers officiels"),
        "categorie": ("Catégorie", "clé vers dim_categorie", "Fichiers officiels, règle R15"),
        "categorie_deduite": ("Vrai si la catégorie vient d'une autre édition du même projet", "vrai ou faux", "Règle R15"),
        "note": ("Note de confiance retenue", "clé vers dim_note", "Règle R16"),
        "note_origine": ("Qui a donné la note", "autorité centrale ; responsable du projet ; vide", "Règle R16"),
        "nom_publie": ("Nom du projet cette année-là", "texte", "Fichiers officiels"),
        "date_debut": ("Date de début", "date", "Fichiers officiels"),
        "date_fin": ("Date de fin promise ; date centrale s'il y a une fourchette", "date", "Règle R2"),
        "date_fin_basse": ("Date de fin la plus tôt", "date", "Fichiers officiels"),
        "date_fin_haute": ("Date de fin la plus tard", "date", "Fichiers officiels"),
        "date_fin_absence": ("Pourquoi la date de fin manque", "exempté ; vide ; ...", "Règle R3"),
        "date_fin_precedente": ("Date promise dans l'édition précédente ; vide si le projet n'y était pas", "date", "Calcul"),
        "ecart_mois": ("Décalage de la promesse depuis l'édition précédente", "mois ; négatif = date avancée", "Calcul"),
        "retard_important": ("Vrai si la date recule d'au moins 6 mois de calendrier", "vrai, faux, ou vide si non calculable", "Règle R4"),
        "retard_grave": ("Vrai si la date recule de plus de 12 mois", "vrai, faux, ou vide si non calculable", "Règle R5"),
        "definition_a_verifier": ("Vrai si la date bouge de plus de 10 ans : la définition de la fin a peut-être changé", "vrai, faux, ou vide", "Règle R4 bis"),
        "premiere_date_fin": ("Première date de fin connue pour ce projet", "date", "Calcul"),
        "ecart_total_mois": ("Décalage depuis la première promesse connue", "mois", "Calcul"),
        "annees_restantes": ("Temps entre le relevé et la fin promise", "années ; négatif si la date est passée", "Calcul"),
        "tranche_restante": ("Temps restant, en groupe", "moins de 2 ans ; 2 à 5 ans ; plus de 5 ans", "Règle R13"),
        "eligible_radar": ("Vrai si la date de fin est connue et postérieure au relevé", "vrai ou faux", "Règle R12"),
        "budget_annee_m": ("Budget de l'année", "millions de livres", "Fichiers officiels"),
        "prevision_annee_m": ("Dépense prévue de l'année", "millions de livres", "Fichiers officiels"),
        "depassement_annuel": ("Vrai si la prévision dépasse le budget de plus de 5 %", "vrai, faux, ou vide", "Règle R8"),
        "cout_total_m": ("Coût total annoncé ; ne pas comparer deux éditions", "millions de livres", "Règle R9"),
        "base_prix": ("Base de prix écrite dans le fichier", "prix réels 2024/25 ; non précisée", "Règle R9"),
        "commentaire_note": ("Commentaire du ministère sur la note, noms des responsables masqués", "texte anglais", "Fichiers officiels"),
        "commentaire_planning": ("Commentaire du ministère sur le planning, noms des responsables masqués", "texte anglais", "Fichiers officiels"),
    }),
}

# Tables remplies par 05_signaux, après la lecture des commentaires par l'IA.
DICTIONNAIRE_SIGNAUX = {
    "dim_signal": ("Une ligne par type de signal", {
        "signal": ("Type de signal, clé", "6 types", "Liste écrite avant les résultats"),
        "libelle": ("Nom affiché", "texte", "Ajouté pour le projet"),
        "faible": ("Faux pour un retard déjà annoncé, qui n'est plus un signal faible", "vrai ou faux", "Ajouté pour le projet"),
        "ordre": ("Ordre d'affichage", "nombre", "Ajouté pour le projet"),
    }),
    "fait_lecture": ("Un commentaire lu par l'IA : un projet dans une édition", {
        "projet_id": ("Projet", "clé vers dim_projet", "Règle R10"),
        "edition": ("Édition", "clé vers dim_edition", "Fichiers officiels"),
        "ton": ("Ton général du commentaire", "rassurant ; prudent ; inquiet ; vide", "IA"),
        "signaux_faibles": ("Nombre de signaux faibles gardés", "0 à 3", "IA, règle R19"),
        "retard_annonce": ("Vrai si le commentaire dit que la date a déjà reculé", "vrai ou faux", "IA, règle R19"),
        "modele": ("Modèle d'IA utilisé", "texte", "Groq"),
    }),
    "fait_signal": ("Un signal trouvé par l'IA, avec sa preuve", {
        "projet_id": ("Projet", "clé vers dim_projet", "Règle R10"),
        "edition": ("Édition", "clé vers dim_edition", "Fichiers officiels"),
        "signal": ("Type de signal", "clé vers dim_signal", "IA"),
        "citation": ("Phrase copiée mot pour mot du commentaire", "texte anglais", "Fichiers officiels, règle R19"),
    }),
}

# Table remplie par 06_radar.
DICTIONNAIRE_RADAR = {
    "fait_prevision": ("Le radar : ce qu'on pouvait prévoir pour un projet, avec les seules éditions déjà parues", {
        "projet_id": ("Projet", "clé vers dim_projet", "Règle R10"),
        "edition": ("Édition d'où part la prévision", "clé vers dim_edition", "Fichiers officiels"),
        "methode": ("Version du radar", "texte", "docs/09_radar.md"),
        "rang": ("Place dans la liste de l'édition", "1 = risque le plus haut", "Calcul"),
        "risque": ("Risque estimé d'un retard d'au moins 6 mois dans le rapport suivant", "0 à 1", "Calcul"),
        "categorie_connue": ("Catégorie connue au moment de la prévision", "4 catégories, ou inconnue", "Règle R15"),
        "passe": ("Retards importants déjà vus pour ce projet", "déjà en retard ; jamais en retard ; pas d'historique", "Calcul"),
        "niveau_groupe": ("Niveau du groupe de comparaison", "1 = catégorie et temps restant ; 2 = temps restant ; 3 = tous", "Règle R14"),
        "cas_compares": ("Nombre de cas passés dans le groupe", "au moins 30", "Règle R14"),
        "cas_en_retard": ("Cas du groupe avec un retard important confirmé", "nombre", "Calcul"),
        "mois_bas": ("Bas de la fourchette à 80 %", "mois de décalage", "10e centile du groupe"),
        "mois_milieu": ("Décalage du milieu", "mois de décalage", "Médiane du groupe"),
        "mois_haut": ("Haut de la fourchette à 80 %", "mois de décalage", "90e centile du groupe"),
        "issue": ("Ce que dit le rapport suivant", "retard ; pas de retard ; non confirmé ; pas encore connu", "Calcul"),
        "ecart_reel_mois": ("Décalage constaté dans le rapport suivant", "mois ; vide si non confirmé", "Calcul"),
        "date_promise": ("Date de fin promise dans l'édition", "date", "Fichiers officiels"),
        "date_basse": ("Date de fin, bas de la fourchette", "date", "Calcul"),
        "date_haute": ("Date de fin, haut de la fourchette", "date", "Calcul"),
    }),
}


def main() -> None:
    tout = {**DICTIONNAIRE, **DICTIONNAIRE_SIGNAUX, **DICTIONNAIRE_RADAR}
    lignes = ["# Dictionnaire des données (couche Gold)", "",
              "Fichier créé par `python src/dictionnaire.py`. Les règles R1 à R21 sont dans le "
              "[cahier des charges](03_cahier_des_charges.md).", ""]
    for table, (contenu, colonnes) in tout.items():
        lignes += [f"## `{table}`", "", contenu + ".", "", "| Colonne | Sens | Unité ou valeurs | Origine |", "|---|---|---|---|"]
        lignes += [f"| `{c}` | {sens} | {valeurs} | {origine} |" for c, (sens, valeurs, origine) in colonnes.items()] + [""]
    chemin = Path(__file__).resolve().parent.parent / "docs" / "dictionnaire.md"
    chemin.write_text("\n".join(lignes), encoding="utf-8")
    print(f"{chemin.name} : {sum(len(c) for _, c in tout.values())} colonnes")


if __name__ == "__main__":
    main()
