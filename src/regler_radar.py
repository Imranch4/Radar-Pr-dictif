"""Étape 9 : compare les versions du radar sur les éditions de réglage, et seulement elles.

    python src/regler_radar.py --copier   copie les éditions 2013 à 2022 de Gold (2022 = résultat des prévisions de 2021)
    python src/regler_radar.py            compare et écrit docs/resultats/09_reglage.json
"""
import json
import sys
from pathlib import Path

from radar import FACTEURS, ORDRE_NOTES, classement, prevoir, resultats, trouves

RACINE = Path(__file__).resolve().parent.parent
REGLAGE, DERNIERE = (2018, 2019, 2021), 2022
FICHES = RACINE / "data" / "interim" / "fiches_reglage.json"
COLONNES = ["projet_id", "edition", "categorie", "categorie_deduite", "tranche_restante", "note", "eligible_radar",
            "retard_important", "ecart_mois", "depassement_annuel"]
GAIN_MIN = 0.02


def en_fiche(ligne: list) -> dict:
    f = dict(zip(COLONNES, ligne))
    for c in ("categorie_deduite", "eligible_radar", "retard_important", "depassement_annuel"):
        f[c] = None if f[c] is None else str(f[c]).lower() == "true"
    f["edition"] = int(f["edition"])
    f["ecart_mois"] = None if f["ecart_mois"] is None else float(f["ecart_mois"])
    return f


def copier(derniere: int, chemin) -> None:
    from connexion import client, sql  # ici seulement : les tests GitHub n'ont pas besoin de Databricks

    lignes = sql(client(), f"SELECT {', '.join(COLONNES)} FROM workspace.gold.fait_promesse WHERE edition <= {derniere}")
    chemin.write_text(json.dumps([en_fiche(l) for l in lignes], ensure_ascii=False), encoding="utf-8")
    print(len(lignes), "fiches, jusqu'à l'édition", derniere)


def mesurer(fiches: list[dict], editions: tuple, facteurs: tuple) -> dict:
    issues, details = resultats(fiches), []
    for n in editions:
        previsions = prevoir(fiches, n, facteurs)
        vrai = [issues[p["projet_id"], n][0] == "retard" for p in previsions]
        ecarts = [(p, issues[p["projet_id"], n][1]) for p in previsions if issues[p["projet_id"], n][1] is not None]
        details.append({"edition": n, "projets": len(vrai), "retards": sum(vrai), "classement": classement([p["risque"] for p in previsions], vrai),
                        "trouves_sur_10": trouves([p["risque"] for p in previsions], vrai), "hasard_sur_10": 10 * sum(vrai) / len(vrai),
                        "note_sur_10": trouves([-ORDRE_NOTES[p["note"]] for p in previsions], vrai),
                        "note_classement": classement([-ORDRE_NOTES[p["note"]] for p in previsions], vrai),
                        "risque_moyen": sum(p["risque"] for p in previsions) / len(previsions),
                        "dans_fourchette": sum(p["mois_bas"] <= e <= p["mois_haut"] for p, e in ecarts), "avec_date": len(ecarts)})
    return {"classement_moyen": sum(d["classement"] for d in details) / len(details), "editions": details}


def choisir(mesures: dict) -> str:
    """Une version plus complète ne remplace la précédente que si elle classe mieux d'au moins 0,02."""
    retenue = None
    for nom, m in mesures.items():
        if retenue is None or m["classement_moyen"] >= mesures[retenue]["classement_moyen"] + GAIN_MIN:
            retenue = nom
    return retenue


def main() -> None:
    if "--copier" in sys.argv:
        return copier(DERNIERE, FICHES)
    fiches = json.loads(FICHES.read_text(encoding="utf-8"))
    assert max(f["edition"] for f in fiches) == DERNIERE, "le réglage ne doit pas voir les résultats du test final"
    mesures = {nom: mesurer(fiches, REGLAGE, facteurs) for nom, facteurs in FACTEURS.items()}
    for nom, m in mesures.items():
        print(f"\n{nom} : classement moyen {m['classement_moyen']:.3f}")
        for d in m["editions"]:
            print("  ", {k: round(v, 3) for k, v in d.items()})
    retenue = choisir(mesures)
    print("\nVersion retenue :", retenue)
    (RACINE / "docs" / "resultats" / "09_reglage.json").write_text(
        json.dumps({"retenue": retenue, "mesures": mesures}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
