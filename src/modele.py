"""Essai d'amélioration du radar : une régression logistique, qui pèse plusieurs indices en même temps.

Comme dans radar.py, une prévision de l'édition N ne lit que les fiches des éditions <= N.
"""
import math
import re
from collections import defaultdict

import numpy as np

from radar import ORDRE_NOTES, PASSAGE_EXCLU, connues, decrire, resultats

PRUDENCE = 10.0  # freine les poids quand il y a peu de cas ; fixé d'avance
MOTS = {
    "tension": r"challenging|ambitious|tight|pressure|at risk|contingency|slippage|slipped|behind schedule|delay",
    "replanification": r"re-?baselin|re-?plan|re-?profil|under review|re-?set|to be confirmed",
    "attente": r"approval|subject to|awaiting|pending|procurement|supplier",
    "moyens": r"resourc|recruit|shortage|affordab|funding|skills",
    "rassurant": r"on track|on schedule|ahead of schedule|on time|successfully",
}
BLOCS = {"temps", "taille", "ministere", "trajectoire", "mots"}


def rang_relatif(valeurs: dict) -> dict:
    """Place de chaque valeur dans son édition, de 0 à 1 : évite de comparer des prix d'années différentes."""
    tri = sorted(v for v in valeurs.values() if v is not None)
    return {k: 0.5 if v is None else sum(x < v for x in tri) / max(1, len(tri) - 1) for k, v in valeurs.items()}


def indices(fiches: list[dict], blocs: set) -> dict:
    """(projet, édition) -> {indice: valeur}, avec ce qui était connu cette année-là."""
    cas, par_projet, par_edition = decrire(fiches), defaultdict(dict), defaultdict(list)
    for f in fiches:
        par_projet[f["projet_id"]][f["edition"]] = f
        par_edition[f["edition"]].append(f)
    rangs = {(champ, e): rang_relatif({f["projet_id"]: f[champ] for f in fs}) for e, fs in par_edition.items() for champ in ("budget_annee_m", "cout_total_m")}
    sortie = {}
    for (p, e), c in cas.items():
        f, avant = par_projet[p][e], par_projet[p].get(e - 1)
        x = {f"categorie={c['categorie']}": 1, f"tranche={c['tranche']}": 1, f"passe={c['passe']}": 1,
             "note": 0 if c["note"] == "sans note" else 3 - ORDRE_NOTES[c["note"]], "sans note": c["note"] == "sans note"}
        if "temps" in blocs:
            debut = f["annees_depuis_debut"]
            x |= {"temps restant": math.log1p(f["annees_restantes"]), "debut inconnu": debut is None or debut < 0,
                  "part ecoulee": 0.5 if debut is None or debut < 0 else debut / (debut + f["annees_restantes"]),
                  "rapports deja parus": sum(a <= e for a in par_projet[p])}
        if "taille" in blocs:
            x |= {"budget": rangs["budget_annee_m", e][p], "cout": rangs["cout_total_m", e][p], "cout absent": f["cout_total_m"] is None,
                  f"budget={c['budget']}": 1}
        if "ministere" in blocs:
            x[f"ministere={f['ministere']}"] = 1
        if "trajectoire" in blocs:
            notes = [0 if g is None or g["note"] == "sans note" else ORDRE_NOTES[g["note"]] for g in (avant, f)]
            retards = [g["retard_important"] for a, g in par_projet[p].items() if a <= e and a != PASSAGE_EXCLU]
            dernier = f["ecart_mois"] if f["ecart_mois"] is not None and e != PASSAGE_EXCLU else 0
            x |= {"note degradee": notes[0] - notes[1] if all(notes) else 0, "nombre de retards": sum(bool(r) for r in retards),
                  "dernier decalage": math.copysign(math.log1p(abs(dernier)), dernier), "nouveau projet": avant is None}
        if "mots" in blocs:
            texte = f["texte"].lower()
            x |= {f"mots {m}": bool(re.search(motif, texte)) for m, motif in MOTS.items()}
            x["longueur du texte"] = math.log1p(len(texte))
        sortie[p, e] = {k: float(v) for k, v in x.items()}
    return sortie


def apprendre(lignes: list[dict], retards: list[bool]) -> dict:
    """Régression logistique freinée. Rend les poids, sur des indices ramenés à la même échelle."""
    noms = sorted({k for l in lignes for k in l})
    X = np.array([[l.get(k, 0.0) for k in noms] for l in lignes])
    y = np.array(retards, dtype=float)
    moyenne, ecart = X.mean(0), X.std(0)
    ecart[ecart == 0] = 1
    Z = np.hstack([np.ones((len(X), 1)), (X - moyenne) / ecart])
    frein = np.diag([0.0] + [PRUDENCE] * len(noms))
    w = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-Z @ w))
        pas = np.linalg.solve(Z.T @ (Z * (p * (1 - p))[:, None]) + frein, Z.T @ (y - p) - frein @ w)
        w += pas
        if abs(pas).max() < 1e-9:
            break
    return {"noms": noms, "moyenne": moyenne, "ecart": ecart, "poids": w}


def estimer(modele: dict, ligne: dict) -> float:
    x = (np.array([ligne.get(k, 0.0) for k in modele["noms"]]) - modele["moyenne"]) / modele["ecart"]
    return float(1 / (1 + math.exp(-(modele["poids"][0] + x @ modele["poids"][1:]))))


def risques(fiches: list[dict], n: int, blocs: set) -> tuple[dict, dict]:
    """({projet: risque}, modèle) pour l'édition n."""
    fiches = connues(fiches, n)
    x, issues = indices(fiches, blocs), resultats(fiches)
    modele = apprendre([x[c] for c in issues], [i == "retard" for i, _ in issues.values()])
    return {p: estimer(modele, v) for (p, e), v in x.items() if e == n}, modele
