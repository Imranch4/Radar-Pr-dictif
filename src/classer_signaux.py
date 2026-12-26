"""Étape 8 : fait lire les commentaires à Groq, par petits lots, avec reprise automatique.

    python src/classer_signaux.py --preparer      copie les commentaires de Databricks sur le PC
    python src/classer_signaux.py --tirer         tire au sort les 80 commentaires à relire (une seule fois)
    python src/classer_signaux.py --relecture     lit seulement ces 80 commentaires
    python src/classer_signaux.py                 lit tout ; attend quand le quota est fini
    python src/classer_signaux.py --etat          où en est-on ?

Le nom du projet et l'année ne sont pas envoyés à l'IA. Chaque lot est enregistré
tout de suite : on peut arrêter avec Ctrl+C et relancer.
"""
import argparse
import json
import os
import random
import re
import time
from collections import Counter
from datetime import datetime

import requests
from dotenv import load_dotenv

from connexion import RACINE, client, sql
from signaux import CONSIGNE, verifier

FICHES = RACINE / "data" / "interim" / "commentaires.json"
SORTIE = RACINE / "data" / "interim" / "signaux.jsonl"
TIRAGE = RACINE / "donnees_reference" / "relecture_tirage.json"
CARACTERES_MAX = 13000  # par lot : la limite est de 8 000 jetons par minute, réponse comprise
JETONS_REPONSE = 3000
PAR_EDITION, GRAINE = 10, 8  # 8 éditions x 10 = les 80 commentaires de la règle R20
# Éditions de réglage et de test d'abord ; les autres servent à l'apprentissage.
ORDRE = [2021, 2019, 2018, 2025, 2024, 2023, 2022, 2026, 2020, 2017, 2016, 2015, 2014, 2013]


def preparer() -> None:
    lignes = sql(client(), """
        SELECT projet_id, edition, coalesce(commentaire_planning, ''), coalesce(commentaire_note, '')
        FROM workspace.gold.fait_promesse WHERE eligible_radar ORDER BY edition, projet_id""")
    fiches = []
    for projet, edition, planning, note in lignes:
        parties = [f"{titre}: {t}" for titre, t in (("Schedule", planning), ("Confidence", note))
                   if len(t) >= 50 and not t.lower().startswith(("exempt", "section "))]
        if parties:
            fiches.append({"projet_id": projet, "edition": int(edition), "texte": "\n".join(parties)[:CARACTERES_MAX]})
    FICHES.parent.mkdir(parents=True, exist_ok=True)
    FICHES.write_text(json.dumps(fiches, ensure_ascii=False), encoding="utf-8")
    print(len(lignes), "fiches éligibles,", len(fiches), "avec un commentaire,",
          sum(len(f["texte"]) == CARACTERES_MAX for f in fiches), "coupées à", CARACTERES_MAX, "caractères")


def tirer() -> None:
    if TIRAGE.exists():
        raise SystemExit("Le tirage existe déjà : on ne le refait pas.")
    alea, fiches = random.Random(GRAINE), json.loads(FICHES.read_text(encoding="utf-8"))
    choix = [(p, e) for e in sorted(ORDRE[:8]) for p in alea.sample(sorted(f["projet_id"] for f in fiches if f["edition"] == e), PAR_EDITION)]
    alea.shuffle(choix)  # l'ordre de relecture ne suit pas les années
    TIRAGE.write_text(json.dumps({"graine": GRAINE, "tire_le": f"{datetime.now():%Y-%m-%dT%H:%M:%S}", "fiches": choix}, indent=1) + "\n",
                      encoding="utf-8", newline="\n")
    print(len(choix), "commentaires tirés au sort")


def deja_lues() -> dict:
    if not SORTIE.exists():
        return {}
    lues = (json.loads(l) for l in SORTIE.read_text(encoding="utf-8").splitlines())
    return {(f["projet_id"], f["edition"]): f for lot in lues for f in lot["fiches"]}


def lots(fiches: list[dict]) -> list[list[dict]]:
    resultat, lot, taille = [], [], 0
    for f in fiches:
        if lot and taille + len(f["texte"]) > CARACTERES_MAX:
            resultat.append(lot)
            lot, taille = [], 0
        lot.append(f)
        taille += len(f["texte"])
    return resultat + [lot] if lot else resultat


def demander(textes: list[str]) -> tuple[dict, int]:
    message = "\n\n".join(f"### Comment {n}\n{t}" for n, t in enumerate(textes, 1))
    for essai in range(200):
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=120,
                              headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY'].strip()}"},
                              json={"model": os.environ["GROQ_MODELE"], "temperature": 0, "reasoning_effort": "low",
                                    "max_completion_tokens": JETONS_REPONSE, "response_format": {"type": "json_object"},
                                    "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": message}]})
        except requests.ConnectionError:
            time.sleep(30)
            continue
        if r.status_code == 429:
            attente = min(float(r.headers.get("retry-after", 60)) + 2, 3600)
            if attente > 120:
                print(f"{datetime.now():%d/%m %H:%M} quota fini, nouvel essai dans {attente / 60:.0f} min", flush=True)
            time.sleep(attente)
            continue
        if r.status_code >= 500:
            time.sleep(10)
            continue
        if r.status_code == 400 and "json_validate_failed" in r.text:
            raise ValueError("réponse mal formée")
        if r.status_code >= 400:  # sans l'en-tête, donc sans la clé
            raise SystemExit(f"Groq a répondu {r.status_code} : {r.text[:300]}")
        d = r.json()
        return json.loads(d["choices"][0]["message"]["content"]), d["usage"]["total_tokens"]
    raise SystemExit("Groq ne répond pas.")


def sans_titres(texte: str) -> str:
    """Enlève les titres ajoutés par --preparer : une citation ne doit contenir que des mots du ministère."""
    return re.sub(r"(?m)^(Schedule|Confidence): ", "", texte)


def lire_lot(lot: list[dict]) -> None:
    """Lit un lot ; s'il échoue deux fois, le coupe en deux."""
    for _ in range(2):
        try:
            reponse, jetons = demander([f["texte"] for f in lot])
            fiches, rejets = verifier(reponse, [sans_titres(f["texte"]) for f in lot])
            break
        except (ValueError, KeyError) as erreur:
            print("  lot refusé :", str(erreur)[:80], flush=True)
    else:
        if len(lot) == 1:
            print("  fiche laissée de côté :", lot[0]["projet_id"], lot[0]["edition"], flush=True)
            return
        lire_lot(lot[:len(lot) // 2])
        lire_lot(lot[len(lot) // 2:])
        return
    with SORTIE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"le": f"{datetime.now():%Y-%m-%dT%H:%M:%S}", "modele": os.environ["GROQ_MODELE"], "jetons": jetons,
                            "fiches": [{"projet_id": o["projet_id"], "edition": o["edition"], **v} for o, v in zip(lot, fiches)],
                            "rejets": rejets}, ensure_ascii=False) + "\n")


def etat() -> None:
    fiches, lues = json.loads(FICHES.read_text(encoding="utf-8")), deja_lues()
    lots_lus = [json.loads(l) for l in SORTIE.read_text(encoding="utf-8").splitlines()] if SORTIE.exists() else []
    signaux = [s for f in lues.values() for s in f["signaux"]]
    rejets = Counter(r["raison"] for l in lots_lus for r in l["rejets"])
    print(f"{len(lues)} fiches lues sur {len(fiches)} ; {len(lots_lus)} appels ; {sum(l['jetons'] for l in lots_lus)} jetons")
    print("signaux gardés :", len(signaux), dict(Counter(s["type"] for s in signaux)), "| rejetés :", dict(rejets))
    print("tons :", dict(Counter(f["ton"] for f in lues.values())))
    print("par édition :", dict(sorted(Counter(e for _, e in lues).items())))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preparer", action="store_true")
    parser.add_argument("--etat", action="store_true")
    parser.add_argument("--tirer", action="store_true")
    parser.add_argument("--relecture", action="store_true")
    args = parser.parse_args()
    load_dotenv(RACINE / ".env")
    if args.preparer:
        return preparer()
    if args.tirer:
        return tirer()
    if args.etat:
        return etat()
    lues = deja_lues()
    a_lire = [f for f in json.loads(FICHES.read_text(encoding="utf-8")) if (f["projet_id"], f["edition"]) not in lues]
    if args.relecture:
        rang = {tuple(c): n for n, c in enumerate(json.loads(TIRAGE.read_text(encoding="utf-8"))["fiches"])}
        a_lire = sorted((f for f in a_lire if (f["projet_id"], f["edition"]) in rang), key=lambda f: rang[f["projet_id"], f["edition"]])
    else:
        a_lire.sort(key=lambda f: ORDRE.index(f["edition"]))
    for numero, lot in enumerate(lots(a_lire), 1):
        lire_lot(lot)
        print(f"{datetime.now():%d/%m %H:%M} lot {numero} : {len(lot)} fiches", flush=True)
    etat()


if __name__ == "__main__":
    main()
