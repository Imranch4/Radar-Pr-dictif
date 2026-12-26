# Databricks notebook source
# MAGIC %md
# MAGIC # Signaux faibles
# MAGIC L'IA a lu les commentaires sur le PC. Ici, on range ses réponses en Gold.
# MAGIC Chaque citation est vérifiée une deuxième fois, sur le texte de Gold : une seule citation introuvable arrête tout.

# COMMAND ----------
import json
import sys

sys.dont_write_bytecode = True
from dictionnaire import DICTIONNAIRE_SIGNAUX
from signaux import FAIBLES, LIBELLES, normaliser

with open("/Volumes/workspace/bronze/fichiers/signaux/signaux.jsonl", encoding="utf-8") as f:
    lectures = {(x["projet_id"], x["edition"]): {**x, "modele": lot["modele"]} for lot in map(json.loads, f) for x in lot["fiches"]}
textes = {(l.projet_id, l.edition): normaliser(f"{l.commentaire_planning or ''}\n{l.commentaire_note or ''}")
          for l in spark.sql("SELECT projet_id, edition, commentaire_planning, commentaire_note FROM workspace.gold.fait_promesse WHERE eligible_radar").collect()}

# COMMAND ----------
inconnues = [c for c in lectures if c not in textes]
introuvables = [(c, s["citation"]) for c, x in lectures.items() if c in textes for s in x["signaux"] if s["citation"] not in textes[c]]
assert not inconnues, f"{len(inconnues)} fiches lues absentes de Gold : {inconnues[:3]}"
assert not introuvables, f"{len(introuvables)} citations introuvables : {introuvables[:3]}"


def ecrire(table, lignes, schema):
    df = spark.createDataFrame(lignes, schema)
    contenu, colonnes = DICTIONNAIRE_SIGNAUX[table]
    assert set(df.columns) == set(colonnes), f"{table} : colonnes différentes du dictionnaire"
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"workspace.gold.{table}")
    texte = lambda t: t.replace("'", "’")
    spark.sql(f"COMMENT ON TABLE workspace.gold.{table} IS '{texte(contenu)}'")
    spark.sql(f"ALTER TABLE workspace.gold.{table} ALTER COLUMN " + ", ".join(
        f"{c} COMMENT '{texte(sens)} ({texte(valeurs)})'" for c, (sens, valeurs, _) in colonnes.items()))


ecrire("dim_signal", [(t, l, t in FAIBLES, n) for n, (t, l) in enumerate(LIBELLES.items(), 1)], "signal string, libelle string, faible boolean, ordre int")
ecrire("fait_lecture", [(p, e, x["ton"], sum(s["type"] in FAIBLES for s in x["signaux"]),
                         any(s["type"] == "retard_annonce" for s in x["signaux"]), x["modele"]) for (p, e), x in lectures.items()],
       "projet_id string, edition int, ton string, signaux_faibles int, retard_annonce boolean, modele string")
ecrire("fait_signal", [(p, e, s["type"], s["citation"]) for (p, e), x in lectures.items() for s in x["signaux"]],
       "projet_id string, edition int, signal string, citation string")

# COMMAND ----------
dbutils.notebook.exit(json.dumps({"fiches_lues": len(lectures), "signaux": sum(len(x["signaux"]) for x in lectures.values()), "citations_introuvables": 0}))
