"""Étape 11 : copie les tables Gold en fichiers Parquet, lus ensuite par Power BI.

    python src/exporter_power_bi.py

Les fichiers vont dans C:/Users/Public/projet-clair : le chemin écrit dans le rapport ne contient aucun nom de personne.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from connexion import RACINE, client, sql

DOSSIER = Path("C:/Users/Public/projet-clair")
# Le début du commentaire dit que la date de fin n'a pas changé, sans dire aussi qu'elle a augmenté.
INCHANGE = r"""(lower(left(commentaire_planning, 260)) RLIKE 'end.?date.{0,40}(remained|remains) (the same|unchanged|schedule|at )'
              AND NOT lower(left(commentaire_planning, 260)) RLIKE '(increased| changed) from')"""
ANNEE = "round(year({0}) + (month({0}) - 1) / 12, 2)"
# table -> (requête, {colonne: type})
E, D, T, J, B = "Int64", "float64", "str", "date", "bool"
TABLES = {
    "edition": ("SELECT edition, date_releve FROM dim_edition ORDER BY edition", {"edition": E, "date_releve": J}),
    "projet": ("""SELECT projet_id, CASE WHEN count(*) OVER (PARTITION BY upper(trim(nom))) > 1 THEN concat(nom, ' (', projet_id, ')') ELSE nom END,
                  statut, premiere_edition, derniere_edition, nb_editions FROM dim_projet ORDER BY 2""",
               {"projet_id": T, "projet": T, "statut": T, "premiere_edition": E, "derniere_edition": E, "nb_editions": E}),
    "ministere": ("SELECT ministere, nom_complet FROM dim_ministere ORDER BY 1", {"ministere": T, "nom_complet": T}),
    "categorie": ("SELECT categorie, ordre FROM dim_categorie ORDER BY ordre", {"categorie": T, "ordre": E}),
    "note": ("SELECT note, ordre, definition FROM dim_note ORDER BY ordre", {"note": T, "ordre": E, "definition": T}),
    "promesse": (f"""SELECT projet_id, edition, ministere, categorie, note, date_fin, {ANNEE.format('date_fin')}, ecart_mois, int(retard_important), int(retard_grave),
                     premiere_date_fin, ecart_total_mois, max(coalesce(definition_a_verifier, false)) OVER (PARTITION BY projet_id ORDER BY edition),
                     annees_restantes, budget_annee_m, prevision_annee_m, commentaire_planning, commentaire_note, date_fin_precedente,
                     coalesce(ecart_mois >= 6 AND {INCHANGE}, false) FROM fait_promesse ORDER BY edition, projet_id""",
                 {"projet_id": T, "edition": E, "ministere": T, "categorie": T, "note": T, "date_fin": J, "fin_annee": D, "ecart_mois": D, "retard_important": E,
                  "retard_grave": E, "premiere_date_fin": J, "ecart_total_mois": D, "definition_douteuse": B, "annees_restantes": D, "budget_annee_m": D,
                  "prevision_annee_m": D, "commentaire_planning": T, "commentaire_note": T, "date_fin_precedente": J, "contradiction": B}),
    "prevision": (f"""SELECT p.projet_id, p.edition, f.ministere, f.categorie, f.note, p.rang, p.rang <= 10, p.risque, p.cas_compares, p.cas_en_retard,
                      concat(p.cas_en_retard, ' cas sur ', p.cas_compares), p.passe, p.mois_bas, p.mois_haut, p.date_promise, p.date_basse, p.date_haute,
                      {ANNEE.format('p.date_basse')}, {ANNEE.format('p.date_haute')}, p.issue, p.ecart_reel_mois,
                      int(p.ecart_reel_mois BETWEEN p.mois_bas AND p.mois_haut)
                      FROM fait_prevision p JOIN fait_promesse f USING (projet_id, edition) ORDER BY p.edition, p.rang""",
                  {"projet_id": T, "edition": E, "ministere": T, "categorie": T, "note": T, "rang": E, "dans_la_liste": B, "risque": D, "cas_compares": E,
                   "cas_en_retard": E, "cas_semblables": T, "passe": T, "mois_bas": D, "mois_haut": D, "date_promise": J, "date_basse": J, "date_haute": J,
                   "fin_basse_annee": D, "fin_haute_annee": D, "issue": T, "ecart_reel_mois": D, "dans_la_fourchette": E}),
}


def en_table(lignes: list, colonnes: dict) -> pd.DataFrame:
    df = pd.DataFrame(lignes, columns=list(colonnes))
    for c, t in colonnes.items():
        if t in (E, D):
            df[c] = pd.to_numeric(df[c]).astype(t)
        elif t == J:
            df[c] = pd.to_datetime(df[c]).dt.date
        elif t == B:
            df[c] = df[c].map(lambda v: str(v).lower() == "true")
    return df


def preuve() -> pd.DataFrame:
    """Résultat publié du test final : un nombre de retards trouvés par édition et par méthode."""
    r = json.loads((RACINE / "docs" / "resultats" / "10_test_final.json").read_text(encoding="utf-8"))["par_edition"]
    noms = [("radar", "Radar"), ("note", "Note officielle"), ("hasard", "Au hasard")]
    return pd.DataFrame([(int(e), nom, n, float(v[cle])) for e, v in r.items() for n, (cle, nom) in enumerate(noms, 1)],
                        columns=["edition", "methode", "ordre", "retards_trouves"])


def main() -> None:
    w = client()
    w.current_user.me()  # une seule connexion avant de travailler en parallèle
    lire = lambda t: sql(w, TABLES[t][0].replace("FROM ", "FROM workspace.gold.").replace("JOIN ", "JOIN workspace.gold."))
    with ThreadPoolExecutor(4) as equipe:
        resultats = dict(zip(TABLES, equipe.map(lire, TABLES)))
    DOSSIER.mkdir(exist_ok=True)
    tables = {t: en_table(l, TABLES[t][1]) for t, l in resultats.items()} | {"preuve": preuve()}
    for nom, df in tables.items():
        df.to_parquet(DOSSIER / f"{nom}.parquet", index=False)
        print(f"{nom:12}{len(df):6} lignes")
    assert tables["projet"]["projet"].str.upper().is_unique, "deux projets auraient le même nom à l'écran"


if __name__ == "__main__":
    main()
