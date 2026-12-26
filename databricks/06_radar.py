# Databricks notebook source
# MAGIC %md
# MAGIC # Le radar
# MAGIC Pour chaque édition : le risque d'un retard d'au moins 6 mois dans le rapport suivant, le rang et la fourchette.
# MAGIC Le calcul est dans `radar.py`, testé sur GitHub. Il ne lit jamais une édition postérieure à la prévision.
# MAGIC La colonne `issue` dit ce qui est arrivé ensuite. Les éditions 2022 à 2025 sont celles du test final (docs/10_preuve.md).

# COMMAND ----------
import json
import sys

sys.dont_write_bytecode = True
from dictionnaire import DICTIONNAIRE_RADAR
from radar import FACTEURS, RETENUE, prevoir, resultats
from pyspark.sql import functions as F

EDITIONS = [2018, 2019, 2021, 2022, 2023, 2024, 2025, 2026]
CHAMPS = ["projet_id", "edition", "categorie", "categorie_deduite", "tranche_restante", "note", "eligible_radar", "retard_important", "ecart_mois", "depassement_annuel"]
fiches = [l.asDict() for l in spark.table("workspace.gold.fait_promesse").select(*CHAMPS).withColumn("ecart_mois", F.col("ecart_mois").cast("double")).collect()]

# COMMAND ----------
issues = resultats(fiches)
lignes = [(p["projet_id"], p["edition"], RETENUE, p["rang"], p["risque"], p["categorie"], p["passe"], p["niveau"], p["cas_compares"], p["cas_en_retard"],
           float(p["mois_bas"]), float(p["mois_milieu"]), float(p["mois_haut"]),
           *issues.get((p["projet_id"], n), ("pas encore connu", None))) for n in EDITIONS for p in prevoir(fiches, n, FACTEURS[RETENUE])]
spark.createDataFrame(lignes, """projet_id string, edition int, methode string, rang int, risque double, categorie_connue string, passe string,
    niveau_groupe int, cas_compares int, cas_en_retard int, mois_bas double, mois_milieu double, mois_haut double, issue string, ecart_reel_mois double""").createOrReplaceTempView("p")
table, (contenu, colonnes) = next(iter(DICTIONNAIRE_RADAR.items()))
df = spark.sql("""SELECT p.*, f.date_fin AS date_promise, add_months(f.date_fin, cast(round(mois_bas) AS int)) AS date_basse,
                         add_months(f.date_fin, cast(round(mois_haut) AS int)) AS date_haute
                  FROM p JOIN workspace.gold.fait_promesse f USING (projet_id, edition)""")
assert df.columns == list(colonnes), set(df.columns) ^ set(colonnes)
df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"workspace.gold.{table}")
texte = lambda t: t.replace("'", "’")
spark.sql(f"COMMENT ON TABLE workspace.gold.{table} IS '{texte(contenu)}'")
spark.sql(f"ALTER TABLE workspace.gold.{table} ALTER COLUMN " + ", ".join(f"{c} COMMENT '{texte(s)} ({texte(v)})'" for c, (s, v, _) in colonnes.items()))

# COMMAND ----------
eligibles = spark.table("workspace.gold.fait_promesse").where(F.col("eligible_radar") & F.col("edition").isin(EDITIONS)).count()
g = spark.table(f"workspace.gold.{table}")
assert g.count() == eligibles, "un projet éligible manque dans le radar"
assert g.groupBy("edition", "rang").count().where("count > 1").count() == 0, "deux projets au même rang"
assert g.where("cas_compares < 30 OR risque <= 0 OR risque >= 1 OR mois_bas > mois_haut").count() == 0, "valeur impossible"
dbutils.notebook.exit(json.dumps({"previsions": eligibles, "editions": EDITIONS}))
