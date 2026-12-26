"""Contrôle indépendant des éditions 2013 à 2024 : Silver (lue dans les CSV) contre les Excel officiels.

Dans Excel, une vraie date et un vrai nombre ne dépendent ni de l'ordre jour/mois ni
du symbole monétaire : c'est ce qui permet de vérifier les règles de lecture.
Usage : python outils/verifier_anciennes.py
"""
import io
import json
import re
import sys
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime
from pathlib import Path

import openpyxl
import xlrd

RACINE = Path(__file__).resolve().parent.parent
LIBELLES = {"nom": r"^project name", "id": r"^(gmpp id|id number)", "fin": r"end date", "cout": r"^(whole life|total b).*whole life|^whole life cost"}


def valeur_xls(c, base):
    return xlrd.xldate_as_datetime(c.value, base) if c.ctype == 3 else c.value


def lire(chemin: Path) -> tuple[int, str, list]:
    """Projets d'un fichier Excel : (nom, identifiant, date de fin, coût total), valeurs typées seulement."""
    warnings.simplefilter("ignore")
    edition = int(chemin.parent.name)
    # Certains fichiers « .xls » sont en réalité des « .xlsx » (archives zip, qui commencent par PK).
    if chemin.read_bytes()[:2] != b"PK":
        livre = xlrd.open_workbook(chemin)
        feuilles = [[[valeur_xls(c, livre.datemode) for c in f.row(i)[:400]] for i in range(min(f.nrows, 400))] for f in livre.sheets()]
    else:
        livre = openpyxl.load_workbook(io.BytesIO(chemin.read_bytes()), data_only=True, read_only=True)
        feuilles = [[list(l) for l in f.iter_rows(max_row=400, max_col=400, values_only=True)] for f in livre.worksheets]
    texte = lambda v: re.sub(r"\s+", " ", str(v if v is not None else "")).strip()
    for t in feuilles:
        if edition <= 2020 and t:
            n = max(map(len, t))
            t = [list(c) for c in zip(*[l + [None] * (n - len(l)) for l in t])]
        if not t:
            continue
        pos = {}
        for i, l in enumerate(t[0]):
            for cle, motif in LIBELLES.items():
                if cle not in pos and re.search(motif, texte(l).lower()):
                    pos[cle] = i
        if "nom" in pos and "fin" in pos:
            return edition, "", [(texte(l[pos["nom"]]), texte(l[pos["id"]]) if "id" in pos else "", l[pos["fin"]],
                                  l[pos["cout"]] if "cout" in pos else None) for l in t[1:] if texte(l[pos["nom"]])]
    return edition, f"{chemin.name[:45]} : tableau non trouvé", []


def main() -> None:
    from_silver = defaultdict(list)
    sys.path.insert(0, str(RACINE / "src"))
    from connexion import client, sql
    w = client()
    simple = lambda n: re.sub(r"[^a-z0-9]", "", n.lower())
    for e, nom, fin, cout in sql(w, "SELECT edition, nom, date_fin, cout_total_m FROM workspace.silver.projet_edition WHERE edition < 2025"):
        from_silver[(int(e), simple(nom))].append((fin, float(cout) if cout is not None else None))
    fichiers = [f for a in range(2013, 2025) for f in sorted((RACINE / "data" / "raw" / str(a)).glob("*.xls*"))
                # Les deux fichiers rangés dans la mauvaise édition par gov.uk
                if not (a == 2020 and "data-2019" in f.name) and not (a == 2014 and "for-defra" in f.name)]
    with ProcessPoolExecutor(4) as equipe:
        lus = list(equipe.map(lire, fichiers))
    bilan, ecarts, problemes = defaultdict(Counter), [], [p for _, p, _ in lus if p]
    for edition, _, projets in lus:
        for nom, _, fin, cout in projets:
            b, s = bilan[edition], from_silver.get((edition, simple(nom)))
            b["projets_excel"] += 1
            if not s:
                b["absents_de_silver"] += 1
                ecarts.append((edition, nom[:50], "absent"))
                continue
            if isinstance(fin, str) and re.match(r"\d{4}-\d\d-\d\d", fin):  # 2021 à 2024 : dates en texte
                fin = date.fromisoformat(fin[:10])
            if isinstance(fin, (date, datetime)):
                b["dates_comparees"] += 1
                if str(fin)[:10] not in {x[0] for x in s}:
                    b["dates_differentes"] += 1
                    ecarts.append((edition, nom[:50], "date", str(fin)[:10], s[0][0]))
            if isinstance(cout, (int, float)) and not isinstance(cout, bool):
                b["couts_compares"] += 1
                # Le CSV affiche souvent 2 décimales ou aucune : tolérance d'un arrondi à l'unité.
                if not any(x[1] is not None and abs(x[1] - cout) <= 0.51 for x in s):
                    b["couts_differents"] += 1
                    ecarts.append((edition, nom[:50], "coût", "absent de Silver" if s[0][1] is None else "différent"))
    total = sum(bilan.values(), Counter())
    sortie = {"par_edition": {a: dict(b) for a, b in sorted(bilan.items())}, "total": dict(total),
              "fichiers_non_lus": problemes, "ecarts": ecarts}
    (RACINE / "docs/resultats/07_controle_anciennes.json").write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    for a, b in sortie["par_edition"].items():
        print(a, b)
    print(sortie["total"], "\nnon lus :", problemes, "\nécarts :", *ecarts[:45], sep="\n ")


if __name__ == "__main__":
    main()
