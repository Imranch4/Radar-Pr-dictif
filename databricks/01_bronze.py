# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze : copie fidèle des fichiers officiels
# MAGIC Chaque case devient une ligne (fichier, ligne, colonne, valeur). Aucune correction.
# MAGIC Relancer ce notebook remplace les tables : il ne crée pas de doublons.

# COMMAND ----------
import hashlib
import json
from pathlib import Path

from pyspark.sql import functions as F

import regles

VOLUME = Path("/Volumes/workspace/bronze/fichiers")

# COMMAND ----------
fichiers, cellules = [], []
for chemin in sorted(VOLUME.glob("*/*.csv")):
    edition, octets = int(chemin.parent.name), chemin.read_bytes()
    tableau, encodage = regles.lire_csv(octets)
    fichiers.append((edition, chemin.name, len(octets), hashlib.sha256(octets).hexdigest(), encodage,
                     len(tableau), max(map(len, tableau))))
    cellules += [(edition, chemin.name, i, j, valeur)
                 for i, ligne in enumerate(tableau) for j, valeur in enumerate(ligne) if valeur != ""]

# COMMAND ----------
(spark.createDataFrame(fichiers, "edition int, fichier string, octets long, sha256 string, encodage string, "
                                 "lignes int, colonnes int")
 .withColumn("charge_le", F.current_timestamp())
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("workspace.bronze.fichier"))
(spark.createDataFrame(cellules, "edition int, fichier string, ligne int, colonne int, valeur string")
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("workspace.bronze.cellule"))

spark.sql("COMMENT ON TABLE workspace.bronze.cellule IS "
          "'Copie brute. Contient le nom des responsables : ne pas publier. Les cases vides ne sont pas stockées.'")
dbutils.notebook.exit(json.dumps({"fichiers": len(fichiers), "cellules": len(cellules)}))
