"""Contrôle indépendant de Bronze et Silver, depuis le PC (éditions 2025 et 2026).

- Bronze : mêmes empreintes SHA-256 que le catalogue de l'étape 2.
- Silver : comparée aux fichiers EXCEL officiels, alors que la chaîne lit les CSV,
  avec une lecture écrite à part (sans regles.py).
- Notes : comparées aux totaux écrits dans les rapports officiels.

Usage : python outils/verifier_silver.py
"""
import csv
import json
import sys
import zipfile
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
from connexion import client, sql  # noqa: E402

# Rapports officiels 2024-25 et 2025-26 (« exempt » y comprend toutes les fiches sans note).
OFFICIEL = {2025: {"vert": 30, "rouge": 31, "ambre": 135, None: 17},
            2026: {"vert": 29, "rouge": 34, "ambre": 109, None: 17}}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def lire_xlsx(chemin: Path) -> list[dict]:
    """Lecture directe du XML : la bibliothèque habituelle refuse le fichier 2025."""
    with zipfile.ZipFile(chemin) as z:
        # Le fichier 2025 est au format « Strict » : même contenu, autre adresse de vocabulaire.
        lire = lambda nom: ET.fromstring(z.read(nom).replace(b"http://purl.oclc.org/ooxml/spreadsheetml/main", NS[1:-1].encode()))
        textes = []
        if "xl/sharedStrings.xml" in z.namelist():
            textes = ["".join(t.text or "" for t in si.iter(f"{NS}t")) for si in lire("xl/sharedStrings.xml")]
        feuille = max((i for i in z.infolist() if re.match(r"xl/worksheets/sheet\d+\.xml", i.filename)),
                      key=lambda i: i.file_size).filename  # la plus grande : 2026 commence par une page de notes
        lignes = []
        for rangee in lire(feuille).iter(f"{NS}row"):
            ligne = {}
            for c in rangee.iter(f"{NS}c"):
                v = c.find(f"{NS}v")
                valeur = "".join(t.text or "" for t in c.iter(f"{NS}t")) if c.get("t") == "inlineStr" else (v.text if v is not None else "")
                if c.get("t") == "s" and valeur != "":
                    valeur = textes[int(valeur)]
                ligne[re.match(r"[A-Z]+", c.get("r"))[0]] = " ".join((valeur or "").split())
            lignes.append(ligne)
    entete = lignes[0]
    return [{entete[k]: l.get(k, "") for k in entete} for l in lignes[1:] if any(l.values())]


def en_date(t: str):
    if re.fullmatch(r"\d{4}-\d\d-\d\d.*", t):
        return t[:10]
    m = re.search(r"Mid: (\d\d)/(\d\d)/(\d{4})", t) or re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", t)
    if m:
        return f"{m[3]}-{m[2]}-{m[1]}"
    if re.fullmatch(r"\d{5}(\.0)?", t):  # date enregistrée comme un nombre par Excel
        from datetime import date, timedelta
        return str(date(1899, 12, 30) + timedelta(days=int(float(t))))
    return None


def en_nombre(t: str):
    m = re.search(r"Mid: ([\d,.]+\d)", t)
    try:
        return round(float((m[1] if m else t).replace(",", "").replace("£", "").replace("%", "")), 2)
    except ValueError:
        return None


def main() -> None:
    w, erreurs, bilan = client(), 0, {}
    catalogue = {l["fichier"]: l["sha256"] for l in csv.DictReader((RACINE / "docs/resultats/02_catalogue_fichiers.csv").open(encoding="utf-8"))}
    bronze = sql(w, "SELECT fichier, sha256 FROM workspace.bronze.fichier")
    bilan["empreintes_identiques"] = f"{sum(catalogue.get(f) == s for f, s in bronze)}/{len(bronze)}"
    erreurs += sum(catalogue.get(f) != s for f, s in bronze)

    for edition, attendu in OFFICIEL.items():
        silver = {(l[0], l[1]): l[2:] for l in sql(w, f"""
            SELECT coalesce(id_officiel, ''), upper(nom), date_fin, cout_total_m, budget_annee_m, prevision_annee_m, note
            FROM workspace.silver.projet_edition WHERE edition = {edition}""")}
        excel = lire_xlsx(next((RACINE / "data" / "raw" / str(edition)).glob("*.xlsx")))
        col = lambda mot: next(c for c in excel[0] if c.lower().startswith(mot))
        ecarts, compares = [], 0
        for l in excel:
            cle = (l[col("gmpp id" if edition == 2025 else "major projects id")].upper(), l["Project Name"].upper())
            s = silver.get(cle)
            if s is None:
                ecarts.append((cle, "absent de Silver"))
                continue
            for nom, vu, voulu in [("date_fin", s[0], en_date(l[col("end date")]))] + [
                    (n, round(float(s[k]), 2) if s[k] is not None else None, en_nombre(l[col(n)]))
                    for k, n in ((1, "whole life cost"), (2, "financial year baseline"), (3, "financial year forecast"))]:
                compares += 1
                if vu != voulu and not (isinstance(vu, float) and isinstance(voulu, float) and abs(vu - voulu) <= 0.011):
                    ecarts.append((cle[1][:40], nom, vu, voulu))
        notes = dict(Counter(s[4] for s in silver.values()))
        bilan[edition] = {"projets_silver": len(silver), "projets_excel": len(excel), "valeurs_comparees": compares,
                          "ecarts": len(ecarts), "notes_identiques_au_rapport": notes == attendu}
        erreurs += len(ecarts) + (notes != attendu) + (len(silver) != len(excel))
        print(edition, "écarts :", ecarts[:12], "notes :", notes)
    bilan["rejets"] = {f"{c} : {r}": int(n) for c, r, n in sql(w, "SELECT champ, raison, count(*) FROM workspace.silver.rejet GROUP BY 1, 2 ORDER BY 1, 2")}
    (RACINE / "docs/resultats/06_controle_silver.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(bilan, ensure_ascii=False, indent=1))
    raise SystemExit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
