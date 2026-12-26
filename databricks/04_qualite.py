# Databricks notebook source
# MAGIC %md
# MAGIC # Tests de qualité de Gold
# MAGIC Chaque test compte des lignes en erreur. Le résultat est gardé dans `gold.controle`.
# MAGIC Un test bloquant qui trouve une erreur arrête le traitement.

# COMMAND ----------
import json

G, S = "workspace.gold", "workspace.silver"
BLOQUANTS = {
    "projet en double dans une édition": f"SELECT projet_id FROM {G}.fait_promesse GROUP BY projet_id, edition HAVING count(*) > 1",
    "fiche Silver perdue ou ajoutée en Gold": f"SELECT 1 WHERE (SELECT count(*) FROM {G}.fait_promesse) <> (SELECT count(*) FROM {S}.projet_edition)",
    **{f"clé absente de dim_{d}": f"SELECT 1 FROM {G}.fait_promesse f LEFT ANTI JOIN {G}.dim_{d} d ON f.{c} = d.{c}"
       for d, c in [("projet", "projet_id"), ("edition", "edition"), ("ministere", "ministere"), ("categorie", "categorie"), ("note", "note")]},
    **{f"clé en double dans dim_{d}": f"SELECT 1 FROM {G}.dim_{d} GROUP BY {c} HAVING count(*) > 1"
       for d, c in [("projet", "projet_id"), ("edition", "edition"), ("ministere", "ministere"), ("categorie", "categorie"), ("note", "note")]},
    "date de fin hors de 2005-2125": f"SELECT 1 FROM {G}.fait_promesse WHERE year(date_fin) NOT BETWEEN 2005 AND 2125",
    "date absente sans raison": f"SELECT 1 FROM {G}.fait_promesse WHERE date_fin IS NULL AND date_fin_absence IS NULL",
    "retard calculé sans les deux dates": f"SELECT 1 FROM {G}.fait_promesse WHERE retard_important IS NOT NULL AND (date_fin IS NULL OR date_fin_precedente IS NULL)",
    "retard grave sans retard important": f"SELECT 1 FROM {G}.fait_promesse WHERE retard_grave AND NOT retard_important",
    "note intermédiaire après 2021": f"SELECT 1 FROM {G}.fait_promesse WHERE edition > 2021 AND note IN ('ambre/rouge', 'ambre/vert')",
    "colonne des responsables en Gold": "SELECT 1 FROM workspace.information_schema.columns WHERE table_schema IN ('silver', 'gold') AND column_name LIKE '%responsable%'",
    "totaux 2025 différents du rapport officiel": f"SELECT 1 WHERE (SELECT (count(*), count_if(note='rouge'), count_if(note='ambre'), count_if(note='vert')) FROM {G}.fait_promesse WHERE edition = 2025) <> (213L, 31L, 135L, 30L)",
    "totaux 2026 différents du rapport officiel": f"SELECT 1 WHERE (SELECT (count(*), count_if(note='rouge'), count_if(note='ambre'), count_if(note='vert')) FROM {G}.fait_promesse WHERE edition = 2026) <> (189L, 34L, 109L, 29L)",
}
A_SURVEILLER = {
    "date de début après la date de fin": f"SELECT 1 FROM {G}.fait_promesse WHERE date_debut > date_fin",
    "date de fin déjà passée au relevé": f"SELECT 1 FROM {G}.fait_promesse WHERE date_fin <= (SELECT max(date_releve) FROM {G}.dim_edition e WHERE e.edition = fait_promesse.edition)",
    "décalage de plus de 10 ans en une édition": f"SELECT 1 FROM {G}.fait_promesse WHERE abs(ecart_mois) > 120",
    "catégorie inconnue": f"SELECT 1 FROM {G}.fait_promesse WHERE categorie = 'inconnue'",
}

# COMMAND ----------
resultats = [(nom, "bloquant" if groupe is BLOQUANTS else "à surveiller", spark.sql(requete).count())
             for groupe in (BLOQUANTS, A_SURVEILLER) for nom, requete in groupe.items()]
(spark.createDataFrame(resultats, "controle string, niveau string, lignes_en_erreur long")
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{G}.controle"))
echecs = [r for r in resultats if r[1] == "bloquant" and r[2] > 0]
assert not echecs, f"Tests bloquants en échec : {echecs}"
dbutils.notebook.exit(json.dumps({"bloquants_reussis": len(BLOQUANTS), "a_surveiller": {r[0]: r[2] for r in resultats if r[1] != "bloquant"}}, ensure_ascii=False))
