"""Télécharge les données officielles des grands projets (GMPP) depuis gov.uk.

Source : https://www.gov.uk/government/collections/major-projects-data
Les fichiers vont dans data/raw/<année>/ et ne sont jamais envoyés sur GitHub.
Un catalogue (adresse, licence, empreinte SHA-256) est écrit dans docs/resultats/.
Un fichier déjà présent n'est pas retéléchargé.

Usage : python src/telecharger_donnees.py
"""
import csv
import hashlib
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlparse

RACINE = Path(__file__).resolve().parent.parent
BRUT = RACINE / "data" / "raw"
CATALOGUE = RACINE / "docs" / "resultats" / "02_catalogue_fichiers.csv"
API = "https://www.gov.uk/api/content"
COLLECTION = "/government/collections/major-projects-data"
TELECHARGEMENTS_PARALLELES = 5  # volontairement bas, pour ménager le site
EXTENSIONS = {".csv", ".xls", ".xlsx", ".xlsm", ".ods"}


def lire(url: str) -> bytes:
    for essai in range(3):
        try:
            requete = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
            with urllib.request.urlopen(requete, timeout=30) as reponse:
                return reponse.read()
        except OSError:
            if essai == 2:
                raise
            time.sleep(2 * (essai + 1))


def publications() -> list[dict]:
    page = json.loads(lire(API + COLLECTION))
    documents = {d["content_id"]: d for d in page["links"]["documents"]}
    resultat = []
    for groupe in page["details"]["collection_groups"]:
        annee = re.match(r"(\d{4}) data", groupe["title"])
        if not annee:
            continue
        for identifiant in groupe["documents"]:
            if identifiant in documents:
                resultat.append({"annee": int(annee[1]), "page": documents[identifiant]["base_path"]})
    return resultat


def traiter(publication: dict) -> list[dict]:
    page = json.loads(lire(API + publication["page"]))
    lignes = []
    for piece in page["details"].get("attachments", []):
        url = piece.get("url", "")
        nom = unquote(Path(urlparse(url).path).name)
        if Path(nom).suffix.lower() not in EXTENSIONS:
            continue
        slug = publication["page"].rsplit("/", 1)[-1]
        # Identifiant du fichier sur gov.uk : évite que deux fichiers de même nom s'écrasent.
        cible = BRUT / str(publication["annee"]) / f"{slug[:60]}__{Path(url).parent.name[-6:]}__{nom[-60:]}"
        cible.parent.mkdir(parents=True, exist_ok=True)
        if not cible.exists():
            cible.write_bytes(lire(url))
        contenu = cible.read_bytes()
        lignes.append({
            "annee": publication["annee"], "publication": slug,
            "titre_fichier": piece.get("title", ""), "fichier": cible.name,
            "octets": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest(),
            "url": url, "page": "https://www.gov.uk" + publication["page"],
        })
    if not lignes:
        print("Aucun tableau dans :", publication["annee"], publication["page"])
    return lignes


def main() -> None:
    liste = publications()
    with ThreadPoolExecutor(TELECHARGEMENTS_PARALLELES) as executeur:
        lignes = [ligne for groupe in executeur.map(traiter, liste) for ligne in groupe]
    lignes.sort(key=lambda l: (l["annee"], l["publication"], l["fichier"]))
    CATALOGUE.parent.mkdir(parents=True, exist_ok=True)
    with CATALOGUE.open("w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"{len(liste)} publications, {len(lignes)} fichiers, {sum(l['octets'] for l in lignes) / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
