"""Étape 10 : le test final du radar, sur les éditions 2022 à 2025. Il ne se lance qu'une seule fois.

    python src/test_final.py --repetition   répète le calcul sur 2018, 2019 et 2021, sans rien écrire
    python src/test_final.py                le vrai test ; refuse de recommencer si le résultat existe
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from radar import FACTEURS, ORDRE_NOTES, RETENUE, TAILLE_LISTE, classement, connues, prevoir, resultats, trouves
from regler_radar import COLONNES, en_fiche

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "docs" / "resultats" / "10_test_final.json"
TIRAGES, GRAINE = 2000, 10


def charger(derniere: int) -> tuple[list[dict], set]:
    from connexion import client, sql  # ici seulement : les tests GitHub n'ont pas besoin de Databricks

    lignes = sql(client(), f"SELECT {', '.join(COLONNES)}, nom_publie, definition_a_verifier FROM workspace.gold.fait_promesse WHERE edition <= {derniere}")
    fiches = [{**en_fiche(l[:-2]), "nom": l[-2]} for l in lignes]
    return fiches, {(l[0], int(l[1]) - 1) for l in lignes if str(l[-1]).lower() == "true"}


def cas_du_test(fiches: list[dict], editions: tuple) -> list[dict]:
    """Une ligne par projet et par édition : ce que chaque méthode disait, et ce qui est arrivé."""
    issues, noms, lignes = resultats(fiches), {(f["projet_id"], f["edition"]): f["nom"] for f in fiches}, []
    for n in editions:
        previsions = prevoir(fiches, n, FACTEURS[RETENUE])
        assert previsions == prevoir(connues(fiches, n), n, FACTEURS[RETENUE]), "la prévision lit le futur"
        for p in previsions:
            issue, ecart = issues[p["projet_id"], n]
            lignes.append({**p, "nom": noms[p["projet_id"], n], "issue": issue, "ecart": ecart, "score_note": -ORDRE_NOTES[p["note"]]})
    return lignes


def bilan(lignes: list[dict]) -> dict:
    """Vrais retards dans les listes de 10, pour chaque méthode. Égalités : résultat moyen."""
    par_edition = defaultdict(list)
    for l in lignes:
        par_edition[l["edition"]].append(l)
    total = {"places": 0, "radar": 0.0, "note": 0.0, "hasard": 0.0, "suivis_radar": 0.0, "suivis_note": 0.0}
    for ls in par_edition.values():
        vrai, suivi = [l["issue"] == "retard" for l in ls], [l["issue"] != "non confirmé" for l in ls]
        radar, note = [-l["rang"] for l in ls], [l["score_note"] for l in ls]
        total["places"] += TAILLE_LISTE
        total["radar"] += trouves(radar, vrai)
        total["note"] += trouves(note, vrai)
        total["hasard"] += TAILLE_LISTE * sum(vrai) / len(vrai)
        total["suivis_radar"] += trouves(radar, suivi)
        total["suivis_note"] += trouves(note, suivi)
    return total


def intervalle(lignes: list[dict]) -> list[float]:
    """Intervalle à 95 % de l'écart radar - note : on retire au sort les projets, avec toutes leurs éditions."""
    alea, projets = random.Random(GRAINE), defaultdict(list)
    for l in lignes:
        projets[l["projet_id"]].append(l)
    noms, ecarts = sorted(projets), []
    for _ in range(TIRAGES):
        b = bilan([l for p in alea.choices(noms, k=len(noms)) for l in projets[p]])
        ecarts.append(b["radar"] - b["note"])
    ecarts.sort()
    return [ecarts[int(0.025 * TIRAGES)], ecarts[int(0.975 * TIRAGES) - 1]]


def rapport(fiches: list[dict], suspects: set, editions: tuple) -> dict:
    lignes = cas_du_test(fiches, editions)
    dates = [l for l in lignes if l["ecart"] is not None]
    retards = [l for l in lignes if l["issue"] == "retard"]
    rates = [l for l in retards if l["rang"] > TAILLE_LISTE]
    moyenne = lambda v: sum(v) / len(v)
    return {
        "editions": list(editions), "previsions": len(lignes), "retards": len(retards),
        "principal": bilan(lignes), "ecart_radar_note_95": intervalle(lignes),
        "sans_definition_a_verifier": bilan([l for l in lignes if (l["projet_id"], l["edition"]) not in suspects]),
        "par_edition": {n: bilan([l for l in lignes if l["edition"] == n]) for n in editions},
        "classement": {m: moyenne([classement([l[c] * s for l in lignes if l["edition"] == n], [l["issue"] == "retard" for l in lignes if l["edition"] == n])
                                   for n in editions]) for m, c, s in (("radar", "rang", -1), ("note", "score_note", 1))},
        "fourchette": {"dedans": sum(l["mois_bas"] <= l["ecart"] <= l["mois_haut"] for l in dates), "sur": len(dates)},
        "erreur_moyenne_mois": {"rien ne change": moyenne([abs(l["ecart"]) for l in dates]), "radar": moyenne([abs(l["ecart"] - l["mois_milieu"]) for l in dates])},
        "retards_rates": len(rates),
        "listes": [{c: l[c] for c in ("edition", "rang", "projet_id", "nom", "note", "risque", "issue", "ecart")} for l in lignes if l["rang"] <= TAILLE_LISTE],
        "plus_gros_rates": [{c: l[c] for c in ("edition", "rang", "nom", "note", "ecart")} for l in sorted(rates, key=lambda l: -l["ecart"])[:10]],
    }


def main() -> None:
    repetition = "--repetition" in sys.argv
    if not repetition and SORTIE.exists():
        raise SystemExit("Le test final a déjà été fait : on ne le relance pas.")
    fiches, suspects = charger(2022 if repetition else 2026)
    r = rapport(fiches, suspects, (2018, 2019, 2021) if repetition else (2022, 2023, 2024, 2025))
    if not repetition:
        SORTIE.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in r.items() if k != "listes"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
