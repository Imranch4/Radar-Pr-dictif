"""Étape 9 : le radar. Risque de retard important d'ici l'édition suivante, à partir des projets comparables.

Une fiche est un dictionnaire : un projet dans une édition (table gold.fait_promesse).
Règle absolue : pour l'édition N, seules les fiches des éditions <= N sont lues (fonction `connues`).
"""
from collections import Counter, defaultdict

PASSAGE_EXCLU = 2021      # R6 : 2020 -> 2021 couvre 18 mois, on n'apprend rien dessus
CAS_MIN = 30              # R14
TAILLE_LISTE = 10
FACTEURS = {              # les versions à comparer, de la plus simple à la plus complète
    "V1 groupes": (),
    "V2 + passé du projet": ("passe",),
    "V3 + passé et note": ("passe", "note"),
    "V4 + passé, note et budget": ("passe", "note", "budget"),
}
RETENUE = "V3 + passé et note"  # choisie sur 2018, 2019 et 2021 : voir docs/09_radar.md
NIVEAUX = {1: ("categorie", "tranche"), 2: ("tranche",), 3: ()}
ORDRE_NOTES = {"rouge": 1, "ambre/rouge": 2, "ambre": 3, "ambre/vert": 4, "vert": 5, "sans note": 6}


def connues(fiches: list[dict], n: int) -> list[dict]:
    return [f for f in fiches if f["edition"] <= n]


def decrire(fiches: list[dict]) -> dict:
    """Pour chaque (projet, édition) éligible : ce qu'on savait ce jour-là.

    La catégorie manquante est reprise d'une autre édition (R15), mais seulement parmi les fiches reçues.
    """
    categories, histoire = defaultdict(set), defaultdict(list)
    for f in fiches:
        if not f["categorie_deduite"] and f["categorie"] != "inconnue":
            categories[f["projet_id"]].add(f["categorie"])
        if f["retard_important"] is not None and f["edition"] != PASSAGE_EXCLU:
            histoire[f["projet_id"]].append((f["edition"], f["retard_important"]))
    cas = {}
    for f in fiches:
        if not f["eligible_radar"]:
            continue
        p, e = f["projet_id"], f["edition"]
        categorie = f["categorie"]
        if f["categorie_deduite"] or categorie == "inconnue":
            categorie = next(iter(categories[p])) if len(categories[p]) == 1 else "inconnue"
        passe = [r for annee, r in histoire[p] if annee <= e]
        cas[p, e] = {"projet_id": p, "edition": e, "categorie": categorie, "tranche": f["tranche_restante"], "note": f["note"],
                     "passe": "pas d'historique" if not passe else "déjà en retard" if any(passe) else "jamais en retard",
                     "budget": {True: "dépassement", False: "pas de dépassement", None: "inconnu"}[f["depassement_annuel"]]}
    return cas


def resultats(fiches: list[dict]) -> dict:
    """(projet, édition) -> (issue, écart en mois) constatés dans l'édition suivante, si elle est dans les fiches reçues."""
    index = {(f["projet_id"], f["edition"]): f for f in fiches}
    editions = {f["edition"] for f in fiches}
    issues = {}
    for (p, e), f in index.items():
        if not f["eligible_radar"] or e + 1 not in editions or e + 1 == PASSAGE_EXCLU:
            continue
        apres = index.get((p, e + 1))
        if apres is None or apres["retard_important"] is None:
            issues[p, e] = ("non confirmé", None)
        else:
            issues[p, e] = ("retard" if apres["retard_important"] else "pas de retard", apres["ecart_mois"])
    return issues


def groupe(cas: dict, passes: list[dict]) -> tuple[int, list[dict]]:
    """R14 : le premier niveau qui contient au moins 30 cas passés."""
    for niveau, champs in NIVEAUX.items():
        if "inconnue" in [cas[c] for c in champs]:
            continue
        semblables = [x for x in passes if all(x[c] == cas[c] for c in champs)]
        if len(semblables) >= CAS_MIN or niveau == 3:
            return niveau, semblables


def quantile(valeurs: list[float], q: float) -> float:
    v = sorted(valeurs)
    i = q * (len(v) - 1)
    bas = int(i)
    return v[bas] + (v[min(bas + 1, len(v) - 1)] - v[bas]) * (i - bas)


def poids(passes: list[dict], facteur: str) -> dict:
    """Combien de fois une valeur est plus fréquente chez les projets en retard que chez les autres (+1 : évite les zéros)."""
    oui = Counter(x[facteur] for x in passes if x["issue"] == "retard")
    non = Counter(x[facteur] for x in passes if x["issue"] != "retard")
    valeurs = set(oui) | set(non)
    return {v: ((oui[v] + 1) / (oui.total() + len(valeurs))) / ((non[v] + 1) / (non.total() + len(valeurs))) for v in valeurs}


def prevoir(fiches: list[dict], n: int, facteurs: tuple = ()) -> list[dict]:
    """La liste classée des projets de l'édition n. Ne lit rien après n."""
    fiches = connues(fiches, n)
    cas, issues = decrire(fiches), resultats(fiches)
    passes = [{**cas[c], "issue": i, "ecart": m} for c, (i, m) in issues.items()]
    table = {f: poids(passes, f) for f in facteurs}
    previsions = []
    for (p, e), c in cas.items():
        if e != n:
            continue
        niveau, semblables = groupe(c, passes)
        retards = sum(x["issue"] == "retard" for x in semblables)
        taux = (retards + 1) / (len(semblables) + 2)
        cote = taux / (1 - taux)
        for f in facteurs:
            cote *= table[f].get(c[f], 1)
        ecarts = [x["ecart"] for x in semblables if x["ecart"] is not None]
        previsions.append({**c, "risque": cote / (1 + cote), "niveau": niveau, "cas_compares": len(semblables), "cas_en_retard": retards,
                           "mois_bas": quantile(ecarts, 0.1), "mois_milieu": quantile(ecarts, 0.5), "mois_haut": quantile(ecarts, 0.9)})
    previsions.sort(key=lambda x: (-x["risque"], -x["mois_haut"], x["projet_id"]))
    return [{**x, "rang": r} for r, x in enumerate(previsions, 1)]


def classement(scores: list[float], retards: list[bool]) -> float:
    """Chance qu'un projet en retard soit classé avant un projet sans retard : 0,5 = hasard, 1 = parfait."""
    oui, non = [s for s, r in zip(scores, retards) if r], [s for s, r in zip(scores, retards) if not r]
    return sum((a > b) + 0.5 * (a == b) for a in oui for b in non) / (len(oui) * len(non))


def trouves(scores: list[float], retards: list[bool], k: int = TAILLE_LISTE) -> float:
    """Retards trouvés dans les k premiers. En cas d'égalité, résultat moyen de tous les choix possibles."""
    total, reste = 0.0, k
    for s in sorted(set(scores), reverse=True):
        egaux = [r for x, r in zip(scores, retards) if x == s]
        pris = min(reste, len(egaux))
        total += pris * sum(egaux) / len(egaux)
        reste -= pris
        if not reste:
            break
    return total
