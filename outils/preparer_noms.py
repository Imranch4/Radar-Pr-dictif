"""Prépare les couples de noms proches à relire (règle R10).

Un couple = un projet qui disparaît, et un projet du même ministère qui apparaît
1 ou 2 éditions plus tard avec un nom ressemblant. Écrit
donnees_reference/noms_a_relire.json. Les dates de fin ne sont pas montrées :
la décision ne doit pas dépendre du retard.

Usage : python outils/preparer_noms.py
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from rapidfuzz import fuzz

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
import regles  # noqa: E402
from suivi import suivre  # noqa: E402

SEUIL = 78
# Ministères qui ont repris les projets d'un autre.
SUCCESSEUR = {"DH": "DHSC", "BIS": "BEIS", "DECC": "BEIS", "DCLG": "MHCLG", "DLUHC": "MHCLG", "FCO": "FCDO", "DFID": "FCDO"}


def lire_fiches() -> list[dict]:
    fiches, vues = [], set()
    for edition in range(2013, 2027):
        for f in sorted((RACINE / "data" / "raw" / str(edition)).glob("*.csv")):
            tableau, _ = regles.lire_csv(f.read_bytes())
            if edition <= 2020:
                tableau = [list(c) for c in zip(*[l + [""] * (max(map(len, tableau)) - len(l)) for l in tableau])]
            if not regles.bonne_edition(tableau[0], edition):
                continue
            champs = [regles.nom_colonne(c) for c in tableau[0]]
            for ligne in tableau[1:]:
                p = {c: regles.propre(v) for c, v in reversed(list(zip(champs, ligne))) if c}
                if not p.get("nom"):
                    continue
                cle = regles.cle_projet(p.get("id_officiel", ""), p["nom"])
                if (edition, cle) not in vues:
                    vues.add((edition, cle))
                    fiches.append({"edition": edition, "cle_projet": cle, "nom": p["nom"],
                                   "id_officiel": regles.lire_id(p.get("id_officiel", "")),
                                   "ministere": regles.lire_ministere(p["ministere"]),
                                   "debut": p.get("date_debut", ""), "description": p.get("description", "")})
    return fiches


def main() -> None:
    fiches = lire_fiches()
    (RACINE / "donnees_reference").mkdir(exist_ok=True)
    suivi, chaines = suivre(fiches), defaultdict(list)
    for f in sorted(fiches, key=lambda f: f["edition"]):
        chaines[suivi[(f["edition"], f["cle_projet"])][0]].append(f)
    extremes = [(c[0], c[-1], any(f["id_officiel"] for f in c)) for c in chaines.values()]
    famille = lambda f: SUCCESSEUR.get(f["ministere"], f["ministere"])
    simple = lambda n: regles.nom_simple(re.sub(r"\(.*?\)", " ", n))

    couples = []
    for debut, _, id_apres in extremes:
        meilleurs = []
        for _, fin, id_avant in extremes:
            if not 1 <= debut["edition"] - fin["edition"] <= 2 or (id_avant and id_apres) or famille(fin) != famille(debut):
                continue
            a, b = regles.nom_simple(fin["nom"]), regles.nom_simple(debut["nom"])
            note = max(fuzz.token_sort_ratio(a, b), fuzz.token_set_ratio(a, b) - 5, fuzz.ratio(simple(fin["nom"]), simple(debut["nom"])))
            if note >= SEUIL:
                meilleurs.append((note + fuzz.token_sort_ratio(a, b) / 1000, fin))
        if meilleurs:
            note, fin = max(meilleurs, key=lambda m: m[0])
            couples.append({"ressemblance": round(note), **{
                f"{k}_{quand}": (f[k][:420] if k == "description" else f[k])
                for quand, f in (("avant", fin), ("apres", debut)) for k in ("edition", "ministere", "nom", "debut", "description")}})
    couples.sort(key=lambda c: (-c["ressemblance"], c["nom_avant"]))
    (RACINE / "donnees_reference" / "noms_a_relire.json").write_text(json.dumps(couples, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(chaines), "projets avant relecture ;", len(couples), "couples à relire")
    for c in couples:
        print(c["ressemblance"], c["edition_avant"], c["nom_avant"][:60], "||", c["edition_apres"], c["nom_apres"][:60])


if __name__ == "__main__":
    main()
