"""Règle R21 : le radar classe-t-il mieux les projets avec les signaux lus par l'IA ? Ne charge rien après l'édition 2022.

    python src/comparer_signaux.py --copier   copie les fiches et les lectures de Gold
    python src/comparer_signaux.py            compare et écrit docs/resultats/09_signaux.json
"""
import json
import sys

from radar import FACTEURS, RETENUE, classement, connues, decrire, poids, prevoir, resultats, trouves
from regler_radar import DERNIERE, FICHES, GAIN_MIN, RACINE, copier

EDITIONS = (2015, 2016, 2017, 2018, 2019, 2021)
LECTURES = RACINE / "data" / "interim" / "lectures_reglage.json"
SANS = "Radar sans signaux"
VERSIONS = {
    SANS: (),
    "+ signaux faibles": ("signaux",),
    "+ retard annoncé": ("annonce",),
    "+ ton": ("ton",),
    "+ les trois": ("signaux", "annonce", "ton"),
}
NON_LU = {"signaux": "sans commentaire", "annonce": "sans commentaire", "ton": "sans commentaire"}


def en_indices(ton: str | None, faibles: int, annonce: bool) -> dict:
    return {"signaux": "2 ou 3" if faibles >= 2 else str(faibles), "annonce": "oui" if annonce else "non", "ton": ton or "inconnu"}


def copier_lectures() -> None:
    from connexion import client, sql  # ici seulement : les tests GitHub n'ont pas besoin de Databricks

    lignes = sql(client(), f"SELECT projet_id, edition, ton, signaux_faibles, retard_annonce FROM workspace.gold.fait_lecture WHERE edition < {DERNIERE}")
    LECTURES.write_text(json.dumps([[p, int(e), t, int(s), str(a).lower() == "true"] for p, e, t, s, a in lignes], ensure_ascii=False), encoding="utf-8")
    print(len(lignes), "lectures, avant l'édition", DERNIERE)


def scores(fiches: list[dict], lectures: dict, n: int, indices: tuple) -> dict:
    """Le risque du radar retenu, corrigé par les signaux avec la même méthode que la note et le passé. Ne lit rien après n."""
    fiches = connues(fiches, n)
    passes = [{**lectures.get(c, NON_LU), "issue": i} for c, (i, _) in resultats(fiches).items()]
    table = {x: poids(passes, x) for x in indices}
    sortie = {}
    for p in prevoir(fiches, n, FACTEURS[RETENUE]):
        cote, lu = p["risque"] / (1 - p["risque"]), lectures.get((p["projet_id"], n), NON_LU)
        for x in indices:
            cote *= table[x].get(lu[x], 1)
        sortie[p["projet_id"]] = cote / (1 + cote)
    return sortie


def mesurer(fiches: list[dict], lectures: dict, indices: tuple) -> list[dict]:
    issues, details = resultats(fiches), []
    for n in EDITIONS:
        s = scores(fiches, lectures, n, indices)
        vrai = [issues[p, n][0] == "retard" for p in s]
        details.append({"edition": n, "projets": len(s), "retards": sum(vrai), "classement": classement(list(s.values()), vrai), "trouves": trouves(list(s.values()), vrai)})
    return details


def frequences(fiches: list[dict], lectures: dict) -> dict:
    """Pour chaque réponse de l'IA : combien de projets, et combien ont annoncé un retard important dans le rapport suivant."""
    issues, table = resultats(fiches), {}
    for x in NON_LU:
        compte = {}
        for c, (issue, _) in issues.items():
            if c[1] < DERNIERE:
                cas = compte.setdefault(lectures.get(c, NON_LU)[x], [0, 0])
                cas[0] += 1
                cas[1] += issue == "retard"
        table[x] = {v: {"projets": t, "retards": r} for v, (t, r) in sorted(compte.items())}
    return table


def moyenne(details: list[dict]) -> float:
    return sum(d["classement"] for d in details) / len(details)


def aident(mesures: dict) -> list[str]:
    """Les versions qui gagnent 0,02 en moyenne, dans 4 éditions sur 6 au moins, sans trouver moins de retards."""
    base = mesures[SANS]
    return [n for n, m in mesures.items() if n != SANS and moyenne(m) >= moyenne(base) + GAIN_MIN
            and sum(d["trouves"] for d in m) >= sum(d["trouves"] for d in base)
            and sum(a["classement"] > b["classement"] for a, b in zip(m, base)) >= 4]


def main() -> None:
    if "--copier" in sys.argv:
        copier(DERNIERE, FICHES)
        return copier_lectures()
    fiches = json.loads(FICHES.read_text(encoding="utf-8"))
    lectures = {(p, e): en_indices(t, s, a) for p, e, t, s, a in json.loads(LECTURES.read_text(encoding="utf-8"))}
    assert max(f["edition"] for f in fiches) == DERNIERE, "la comparaison ne doit pas voir les résultats du test final"
    assert max(e for _, e in lectures) < DERNIERE, "seules les lectures d'avant 2022 servent"
    mesures = {nom: mesurer(fiches, lectures, indices) for nom, indices in VERSIONS.items()}
    for nom, m in mesures.items():
        print(f"{nom:20}" + "".join(f"{d['classement']:8.3f} ({d['trouves']:3.1f})" for d in m) + f"   {moyenne(m):.3f}   {sum(d['trouves'] for d in m):.1f}")
    print("Versions qui aident :", aident(mesures) or "aucune")
    table = frequences(fiches, lectures)
    for x, valeurs in table.items():
        print(x, {v: f"{c['retards']}/{c['projets']} = {c['retards'] / c['projets']:.0%}" for v, c in valeurs.items()})
    (RACINE / "docs" / "resultats" / "09_signaux.json").write_text(
        json.dumps({"aident": aident(mesures), "mesures": mesures, "frequences": table}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
