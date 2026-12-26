"""15 chiffres du rapport Power BI, comparés au SQL lancé dans Databricks. Cible : 15 sur 15.

    python outils/verifier_powerbi.py       (Power BI Desktop ouvert et actualisé)

Quand c'est possible, le SQL part de Silver, pas de Gold : une erreur de Gold se verrait aussi.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "outils")]

from client_powerbi import PowerBI  # noqa: E402
from connexion import client, sql  # noqa: E402

BILAN = RACINE / "docs" / "resultats" / "11_powerbi.json"
S = "workspace.silver.projet_edition"
SUITE = f"""(SELECT b.edition, b.ministere, c.projet_id, b.date_fin, a.date_fin AS avant FROM {S} b JOIN workspace.silver.correspondance_nom c USING (edition, cle_projet)
    JOIN (SELECT x.edition, y.projet_id, x.date_fin FROM {S} x JOIN workspace.silver.correspondance_nom y USING (edition, cle_projet)) a
    ON a.projet_id = c.projet_id AND a.edition = b.edition - 1 WHERE b.date_fin IS NOT NULL AND a.date_fin IS NOT NULL)"""
SMC = 'Projets[projet] = "EMERGENCY SERVICES MOBILE COMMUNICATIONS"'
P = "workspace.gold.fait_prevision"
SMC_SQL = f"FROM {S} JOIN workspace.silver.correspondance_nom c USING (edition, cle_projet) WHERE c.projet_id = 'HO_0016_1213-Q1'"
# (page, ce qu'on lit, DAX, SQL)
CHIFFRES = [
    ("Portefeuille", "Projets suivis, 2026", "CALCULATE([Projets suivis], 'Éditions'[edition] = 2026)", f"SELECT count(*) FROM {S} WHERE edition = 2026"),
    ("Portefeuille", "Projets comparés, 2026", "CALCULATE([Projets comparés], 'Éditions'[edition] = 2026)", f"SELECT count(*) FROM {SUITE} WHERE edition = 2026"),
    ("Portefeuille", "Retards importants, 2026", "CALCULATE([Retards importants], 'Éditions'[edition] = 2026)", f"SELECT count(*) FROM {SUITE} WHERE edition = 2026 AND date_fin >= add_months(avant, 6)"),
    ("Portefeuille", "Part en retard, 2019", "CALCULATE([Part en retard], 'Éditions'[edition] = 2019)", f"SELECT avg(int(date_fin >= add_months(avant, 6))) FROM {SUITE} WHERE edition = 2019"),
    ("Portefeuille", "Retards graves, 2025", "CALCULATE([Retards graves], 'Éditions'[edition] = 2025)", f"SELECT count(*) FROM {SUITE} WHERE edition = 2025 AND date_fin > add_months(avant, 12)"),
    ("Portefeuille", "Projets notés rouge, 2025", "CALCULATE([Projets notés rouge], 'Éditions'[edition] = 2025)", f"SELECT count(*) FROM {S} WHERE edition = 2025 AND note = 'rouge'"),
    ("Portefeuille", "Retards importants, Défense, 2026", "CALCULATE([Retards importants], 'Éditions'[edition] = 2026, 'Ministères'[ministere] = \"MOD\")",
     f"SELECT count(*) FROM {SUITE} WHERE edition = 2026 AND ministere = 'MOD' AND date_fin >= add_months(avant, 6)"),
    ("Machine", "Rapports lus, projet d'ouverture", f"CALCULATE([Rapports lus], {SMC})", f"SELECT count(*) {SMC_SQL}"),
    ("Machine", "Année de la dernière promesse", f"CALCULATE(YEAR([Dernière promesse]), {SMC})", f"SELECT year(max_by(date_fin, edition)) {SMC_SQL}"),
    ("Machine", "Recul total en années", f"CALCULATE([Recul total en années], {SMC})", f"SELECT round(months_between(max_by(date_fin, edition), min_by(date_fin, edition)), 1) / 12 {SMC_SQL}"),
    ("Fiche", "Risque estimé, projet d'ouverture", f"CALCULATE([Risque estimé], {SMC})", f"SELECT risque FROM {P} WHERE projet_id = 'HO_0016_1213-Q1' AND edition = 2026"),
    ("Fiche", "Fourchettes justes au test final", "[Fourchettes justes au test final]",
     f"SELECT count_if(ecart_reel_mois BETWEEN mois_bas AND mois_haut) / count(ecart_reel_mois) FROM {P} WHERE edition BETWEEN 2022 AND 2025"),
    ("Radar", "Radar, sur 40 signalés", "[Radar, sur 40 signalés]", f"SELECT count(*) FROM {P} WHERE edition BETWEEN 2022 AND 2025 AND rang <= 10 AND issue = 'retard'"),
    ("Radar", "Au hasard, sur 40", "[Au hasard, sur 40]", f"SELECT sum(v) FROM (SELECT 10 * avg(int(issue = 'retard')) AS v FROM {P} WHERE edition BETWEEN 2022 AND 2025 GROUP BY edition)"),
    ("À vérifier", "Contradictions, 2026", "CALCULATE([Contradictions], 'Éditions'[edition] = 2026)",
     "SELECT count(*) FROM workspace.gold.fait_promesse WHERE edition = 2026 AND date_fin >= add_months(date_fin_precedente, 6) AND instr(replace(lower(commentaire_planning), 'remains', 'remained'), 'at 25/26-q4 remained the same') > 0"),
]


def main() -> None:
    pbi = PowerBI()
    try:
        ports = re.findall(r'"port"\s*:\s*(\d+)[^{]*?"parentWindowTitle"\s*:\s*"Projet Clair', pbi.outil("connection_operations", operation="ListLocalInstances"))
        if not ports:
            raise SystemExit("Ouvre d'abord powerbi/Projet Clair.pbip dans Power BI Desktop.")
        pbi.outil("connection_operations", operation="Connect", dataSource=f"localhost:{ports[0]}")
        lignes = ", ".join(f'ROW("n", {n}, "v", {dax})' for n, (_, _, dax, _) in enumerate(CHIFFRES))
        brut = pbi.outil("dax_query_operations", operation="Execute", query=f"EVALUATE UNION({lignes})")
    finally:
        pbi.fermer()
    lu = {int(n): float(v) for n, v in re.findall(r"^(\d+),(-?[\d.]+(?:E[-+]?\d+)?)\s*$", brut, re.M | re.I)}  # réponse en CSV
    if not lu:
        raise SystemExit("Réponse de Power BI non comprise :\n" + brut[:1500])
    w = client()
    w.current_user.me()
    with ThreadPoolExecutor(4) as equipe:
        attendus = [float(r[0][0]) for r in equipe.map(lambda c: sql(w, c[3]), CHIFFRES)]
    bilan = [{"page": page, "chiffre": nom, "sql": a, "power_bi": lu.get(n), "identiques": n in lu and abs(a - lu[n]) <= 1e-6 * max(1.0, abs(a))}
             for n, ((page, nom, _, _), a) in enumerate(zip(CHIFFRES, attendus))]
    for b in bilan:
        print("OK   " if b["identiques"] else "ÉCART", b)
    ok = sum(b["identiques"] for b in bilan)
    BILAN.write_text(json.dumps({"identiques": ok, "total": len(bilan), "chiffres": bilan}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{ok} chiffres identiques sur {len(bilan)}")


if __name__ == "__main__":
    main()
