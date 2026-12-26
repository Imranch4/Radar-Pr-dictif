# Databricks notebook source
# MAGIC %md
# MAGIC # Gold : schéma en étoile et historique des promesses
# MAGIC Au centre, `fait_promesse`. Autour, les listes : édition, projet, ministère, catégorie, note.

# COMMAND ----------
import json
from pathlib import Path

import regles
from dictionnaire import DICTIONNAIRE
from suivi import lire_paires, suivre

# COMMAND ----------
# 1. R10 : reconnaître le même projet d'une édition à l'autre.
relus = Path("noms_relus.csv")
paires = lire_paires(relus) if relus.exists() else set()
fiches = [l.asDict() for l in spark.sql(
    "SELECT edition, cle_projet, coalesce(id_officiel, '') AS id_officiel, nom FROM workspace.silver.projet_edition").collect()]
suivi = [(e, c, p, m) for (e, c), (p, m) in suivre(fiches, paires).items()]
(spark.createDataFrame(suivi, "edition int, cle_projet string, projet_id string, methode string")
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("workspace.silver.correspondance_nom"))

# COMMAND ----------
# 2. Les listes de référence.
MINISTERES = {
    "BEIS": "Business, Energy and Industrial Strategy", "BIS": "Business, Innovation and Skills", "CO": "Cabinet Office",
    "DBT": "Business and Trade", "DCLG": "Communities and Local Government", "DCMS": "Culture, Media and Sport",
    "DECC": "Energy and Climate Change", "DEFRA": "Environment, Food and Rural Affairs",
    "DESNZ": "Energy Security and Net Zero", "DFE": "Education", "DFID": "International Development", "DFT": "Transport",
    "DH": "Health", "DHSC": "Health and Social Care", "DLUHC": "Levelling Up, Housing and Communities",
    "DSIT": "Science, Innovation and Technology", "DWP": "Work and Pensions", "FCDO": "Foreign, Commonwealth and Development Office",
    "FCO": "Foreign and Commonwealth Office", "HMLR": "HM Land Registry", "HMRC": "HM Revenue and Customs", "HMT": "HM Treasury",
    "HO": "Home Office", "MHCLG": "Housing, Communities and Local Government", "MOD": "Defence", "MOJ": "Justice",
    "NCA": "National Crime Agency", "ONS": "Office for National Statistics", "VOA": "Valuation Office Agency"}
NOTES = [
    ("rouge", 1, "Livraison réussie semblant hors d'atteinte à ce stade : problèmes majeurs non maîtrisés", "#C0392B"),
    ("ambre/rouge", 2, "Livraison réussie incertaine : risques majeurs (jusqu'à l'édition 2021)", "#E07B39"),
    ("ambre", 3, "Livraison réussie possible, mais problèmes importants à traiter", "#E8B23A"),
    ("ambre/vert", 4, "Livraison réussie probable, avec une attention constante (jusqu'à l'édition 2021)", "#A8B84B"),
    ("vert", 5, "Livraison réussie très probable, sans problème majeur connu", "#3C8D5A"),
    ("sans note", 6, "Note exemptée ou non publiée", "#8A8F98")]
CATEGORIES = [("Infrastructure et construction", 1), ("Transformation et services publics", 2), ("Capacité militaire", 3),
              ("Informatique (ICT)", 4), ("inconnue", 5)]


def ecrire(df, table):
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"workspace.gold.{table}")


ecrire(spark.createDataFrame(list(MINISTERES.items()), "ministere string, nom_complet string"), "dim_ministere")
ecrire(spark.createDataFrame(NOTES, "note string, ordre int, definition string, couleur string"), "dim_note")
ecrire(spark.createDataFrame(CATEGORIES, "categorie string, ordre int"), "dim_categorie")
ecrire(spark.sql("""
    WITH e AS (SELECT DISTINCT edition, date_releve FROM workspace.silver.projet_edition),
         m AS (SELECT *, cast(round(months_between(date_releve, lag(date_releve) OVER (ORDER BY edition))) AS int) AS mois FROM e)
    SELECT edition, date_releve, mois AS mois_depuis_precedente, coalesce(mois <> 12, false) AS passage_exclu FROM m"""), "dim_edition")

# COMMAND ----------
# 3. La table de faits. L'écart n'est calculé qu'entre deux éditions qui se suivent.
ecrire(spark.sql("""
WITH base AS (
  SELECT p.*, c.projet_id, nullif(p.categorie, 'inconnue') AS cat
  FROM workspace.silver.projet_edition p JOIN workspace.silver.correspondance_nom c USING (edition, cle_projet)
), autre_categorie AS (            -- R15 : seulement si elle est toujours la même
  SELECT projet_id, max(cat) AS cat_unique FROM base GROUP BY projet_id HAVING count(DISTINCT cat) = 1
), avant AS (
  SELECT b.*, a.cat_unique, q.date_fin AS date_fin_precedente,
         first_value(b.date_fin, true) OVER (PARTITION BY b.projet_id ORDER BY b.edition
                                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS premiere_date_fin,
         months_between(b.date_fin, b.date_releve) / 12 AS restant
  FROM base b
  LEFT JOIN autre_categorie a ON a.projet_id = b.projet_id
  LEFT JOIN base q ON q.projet_id = b.projet_id AND q.edition = b.edition - 1
)
SELECT projet_id, edition, ministere,
       coalesce(cat, cat_unique, 'inconnue') AS categorie,
       cat IS NULL AND cat_unique IS NOT NULL AS categorie_deduite,
       coalesce(note, 'sans note') AS note, note_origine, nom AS nom_publie,
       date_debut, date_fin, date_fin_basse, date_fin_haute, date_fin_absence, date_fin_precedente,
       round(months_between(date_fin, date_fin_precedente), 1) AS ecart_mois,
       date_fin >= add_months(date_fin_precedente, 6) AS retard_important,
       date_fin > add_months(date_fin_precedente, 12) AS retard_grave,
       abs(months_between(date_fin, date_fin_precedente)) > 120 AS definition_a_verifier,
       premiere_date_fin,
       round(months_between(date_fin, premiere_date_fin), 1) AS ecart_total_mois,
       round(restant, 2) AS annees_restantes,
       CASE WHEN date_fin <= date_releve OR date_fin IS NULL THEN NULL
            WHEN date_fin < add_months(date_releve, 24) THEN 'moins de 2 ans'
            WHEN date_fin <= add_months(date_releve, 60) THEN '2 à 5 ans'
            ELSE 'plus de 5 ans' END AS tranche_restante,
       coalesce(date_fin > date_releve, false) AS eligible_radar,
       budget_annee_m, prevision_annee_m,
       CASE WHEN budget_annee_m > 0 THEN prevision_annee_m > budget_annee_m * 1.05 END AS depassement_annuel,
       cout_total_m, base_prix, commentaire_note, commentaire_planning
FROM avant"""), "fait_promesse")

ecrire(spark.sql("""
    SELECT projet_id, max_by(nom_publie, edition) AS nom, min(edition) AS premiere_edition, max(edition) AS derniere_edition,
           cast(count(*) AS int) AS nb_editions,
           CASE WHEN max(edition) = (SELECT max(edition) FROM workspace.gold.dim_edition)
                THEN 'présent' ELSE 'sorti du portefeuille' END AS statut
    FROM workspace.gold.fait_promesse GROUP BY projet_id"""), "dim_projet")

# COMMAND ----------
# 4. Le dictionnaire devient le commentaire de chaque colonne. Une colonne oubliée bloque le traitement.
for table, (contenu, colonnes) in DICTIONNAIRE.items():
    presentes = spark.table(f"workspace.gold.{table}").columns
    assert presentes == list(colonnes), f"{table} : colonnes différentes du dictionnaire {set(presentes) ^ set(colonnes)}"
    texte = lambda t: t.replace("'", "’")
    spark.sql(f"COMMENT ON TABLE workspace.gold.{table} IS '{texte(contenu)}'")
    spark.sql(f"ALTER TABLE workspace.gold.{table} ALTER COLUMN " + ", ".join(
        f"{c} COMMENT '{texte(sens)} ({texte(valeurs)})'" for c, (sens, valeurs, _) in colonnes.items()))
dbutils.notebook.exit(json.dumps({"paires_relues": len(paires), "projets": spark.table("workspace.gold.dim_projet").count(),
                                  "fiches": spark.table("workspace.gold.fait_promesse").count()}))
