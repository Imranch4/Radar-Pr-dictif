"""R10 : reconnaître le même projet d'une édition à l'autre.

Dans l'ordre : identifiant officiel, nom identique, puis nom proche validé à la
main dans donnees_reference/noms_relus.csv. Python simple, testé sur GitHub.
"""
import csv
from pathlib import Path

from regles import nom_simple


def suivre(fiches: list[dict], paires_validees: set[tuple[str, str]] = frozenset()) -> dict:
    """Renvoie {(édition, cle_projet): (projet_id, méthode)}.

    fiches : dictionnaires avec edition, cle_projet, id_officiel, nom.
    paires_validees : couples (nom simplifié avant, nom simplifié après).
    """
    projets, resultat = [], {}
    for edition in sorted({f["edition"] for f in fiches}):
        du_jour = sorted((f for f in fiches if f["edition"] == edition), key=lambda f: f["cle_projet"])
        pris = set()

        def associer(fiche, projet, methode):
            pris.add(id(projet))
            projet["noms"].add(nom_simple(fiche["nom"]))
            projet["dernier_nom"] = nom_simple(fiche["nom"])
            projet["officiel"] = projet["officiel"] or fiche["id_officiel"]
            projet["fiches"].append((edition, fiche["cle_projet"], methode))

        def compatible(fiche, projet):
            """Deux identifiants officiels différents = deux projets."""
            return id(projet) not in pris and not (
                fiche["id_officiel"] and projet["officiel"] and fiche["id_officiel"] != projet["officiel"])

        regles = [
            ("identifiant", lambda f, p: f["id_officiel"] and f["id_officiel"] == p["officiel"]),
            ("nom identique", lambda f, p: nom_simple(f["nom"]) in p["noms"]),
            ("nom relu à la main", lambda f, p: (p["dernier_nom"], nom_simple(f["nom"])) in paires_validees),
        ]
        restantes, connus = du_jour, list(projets)
        for methode, convient in regles:
            encore = []
            for fiche in restantes:
                projet = next((p for p in connus if compatible(fiche, p) and convient(fiche, p)), None)
                if projet:
                    associer(fiche, projet, methode)
                else:
                    encore.append(fiche)
            restantes = encore
        for fiche in restantes:
            projet = {"officiel": "", "noms": set(), "dernier_nom": "", "fiches": []}
            projets.append(projet)
            associer(fiche, projet, "première apparition")

    for p in projets:
        premiere = p["fiches"][0]
        # L'identifiant officiel s'il existe ; sinon la première clé, avec son édition.
        projet_id = p["officiel"] or f"{premiere[1]}_{premiere[0]}"
        for edition, cle, methode in p["fiches"]:
            resultat[(edition, cle)] = (projet_id, methode)
    return resultat


def lire_paires(chemin: Path) -> set[tuple[str, str]]:
    """Les couples de noms dont la décision est « oui »."""
    with Path(chemin).open(encoding="utf-8-sig", newline="") as f:
        return {(nom_simple(l["nom_avant"]), nom_simple(l["nom_apres"]))
                for l in csv.DictReader(f) if l["meme_projet"].strip().lower() == "oui"}
