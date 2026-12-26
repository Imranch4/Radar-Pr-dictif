"""Essai d'amélioration du radar, avant le test final. Ne charge rien après l'édition 2022.

    python src/ameliorer_radar.py --copier
    python src/ameliorer_radar.py            écrit docs/resultats/09_amelioration.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from connexion import RACINE, client, sql
from modele import BLOCS, risques
from radar import FACTEURS, ORDRE_NOTES, RETENUE, classement, prevoir, resultats, trouves
from regler_radar import COLONNES, DERNIERE, GAIN_MIN, en_fiche

EDITIONS = (2015, 2016, 2017, 2018, 2019, 2021)
FICHES = RACINE / "data" / "interim" / "fiches_amelioration.json"
NOMBRES = ["annees_restantes", "annees_depuis_debut", "budget_annee_m", "cout_total_m"]
ACTUELLE = "Radar actuel (V3)"
VERSIONS = {"M0 mêmes indices": set(), **{f"M0 + {b}": {b} for b in sorted(BLOCS)}, "M0 + tout": BLOCS}


def copier(derniere: int, chemin) -> None:
    lignes = sql(client(), f"""SELECT {', '.join('f.' + c for c in COLONNES)}, f.ministere, concat_ws(' ', f.commentaire_planning, f.commentaire_note),
        f.annees_restantes, months_between(e.date_releve, f.date_debut) / 12, f.budget_annee_m, f.cout_total_m
        FROM workspace.gold.fait_promesse f JOIN workspace.gold.dim_edition e USING (edition) WHERE f.edition <= {derniere}""".replace("f.edition,", "edition,", 1))
    n = len(COLONNES)
    fiches = [{**en_fiche(l[:n]), "ministere": l[n], "texte": l[n + 1] or "", **{c: None if v is None else float(v) for c, v in zip(NOMBRES, l[n + 2:])}} for l in lignes]
    chemin.write_text(json.dumps(fiches, ensure_ascii=False), encoding="utf-8")
    print(len(fiches), "fiches, jusqu'à l'édition", derniere)


def mesurer(nom: str) -> tuple[str, list[dict]]:
    fiches = json.loads(FICHES.read_text(encoding="utf-8"))
    assert max(f["edition"] for f in fiches) == DERNIERE, "l'essai ne doit pas voir les résultats du test final"
    issues, details = resultats(fiches), []
    for n in EDITIONS:
        if nom in VERSIONS:
            scores = risques(fiches, n, VERSIONS[nom])[0]
        else:
            v3 = prevoir(fiches, n, FACTEURS[RETENUE])
            scores = {p["projet_id"]: p["risque"] if nom == ACTUELLE else -ORDRE_NOTES[p["note"]] for p in v3}
        vrai = [issues[p, n][0] == "retard" for p in scores]
        s = list(scores.values())
        details.append({"edition": n, "projets": len(s), "retards": sum(vrai), "classement": classement(s, vrai), "trouves": trouves(s, vrai)})
    return nom, details


def choisir(mesures: dict) -> str:
    """La meilleure version, si elle bat le radar actuel de 0,02 en moyenne, dans 4 éditions sur 6 au moins, sans trouver moins de retards."""
    moyenne = lambda n: sum(d["classement"] for d in mesures[n]) / len(EDITIONS)
    total = lambda n: sum(d["trouves"] for d in mesures[n])
    bonnes = [n for n in VERSIONS if moyenne(n) >= moyenne(ACTUELLE) + GAIN_MIN and total(n) >= total(ACTUELLE)
              and sum(a["classement"] > b["classement"] for a, b in zip(mesures[n], mesures[ACTUELLE])) >= 4]
    return max(bonnes, key=moyenne) if bonnes else ACTUELLE


def main() -> None:
    if "--copier" in sys.argv:
        return copier(DERNIERE, FICHES)
    with ProcessPoolExecutor(4) as equipe:
        mesures = dict(equipe.map(mesurer, ["Note officielle", ACTUELLE, *VERSIONS]))
    print(f"{'':22}" + "".join(f"{e:>14}" for e in EDITIONS) + "   moyenne  trouvés/60")
    for nom, m in mesures.items():
        print(f"{nom:22}" + "".join(f"{d['classement']:8.3f} ({d['trouves']:3.1f})" for d in m)
              + f"   {sum(d['classement'] for d in m) / len(m):.3f}   {sum(d['trouves'] for d in m):.1f}")
    retenue = choisir(mesures)
    print("retards par édition :", [(d["retards"], d["projets"]) for d in mesures[ACTUELLE]], "\nVersion retenue :", retenue)
    (RACINE / "docs" / "resultats" / "09_amelioration.json").write_text(
        json.dumps({"retenue": retenue, "mesures": mesures}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
