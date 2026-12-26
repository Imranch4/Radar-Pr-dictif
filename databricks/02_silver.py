# Databricks notebook source
# MAGIC %md
# MAGIC # Silver : une ligne propre par projet et par édition
# MAGIC Les règles R1 à R17 viennent de `regles.py`, testé sur GitHub.
# MAGIC Une valeur illisible n'est jamais devinée : elle va dans `silver.rejet` avec sa raison.

# COMMAND ----------
import json
from functools import reduce

from pyspark import cloudpickle
from pyspark.sql import functions as F
from pyspark.sql import types as T

import regles

# Envoie le contenu de regles.py aux machines de calcul, pas seulement son nom.
cloudpickle.register_pickle_by_value(regles)
CHAMPS = [champ for champ, _ in regles.COLONNES]

# COMMAND ----------
# 1. Redresser : jusqu'en 2020, un projet est une colonne ; ensuite, c'est une ligne.
# Un fichier rangé dans la mauvaise édition par gov.uk est écarté (Defra en 2014, FCO en 2020).
cellules = spark.table("workspace.bronze.cellule")
premiers = (cellules.where("(edition <= 2020 AND colonne = 0) OR (edition > 2020 AND ligne = 0)")
            .groupBy("edition", "fichier").agg(F.collect_list("valeur").alias("libelles")).collect())
mal_ranges = [(l["edition"], l["fichier"]) for l in premiers if not regles.bonne_edition(l["libelles"], l["edition"])]
copies = spark.createDataFrame(mal_ranges, "edition int, fichier string")
cellules = cellules.join(F.broadcast(copies), ["edition", "fichier"], "left_anti")
couche = F.col("edition") <= 2020
droites = cellules.select(
    "edition", "fichier", "valeur",
    F.when(couche, F.col("colonne")).otherwise(F.col("ligne")).alias("projet"),
    F.when(couche, F.col("ligne")).otherwise(F.col("colonne")).alias("position"))

# 2. Traduire les libellés d'origine en noms de champs harmonisés.
libelles = [l.asDict() for l in droites.where("projet = 0").collect()]
correspondance, inconnus, deja = [], [], set()
for l in sorted(libelles, key=lambda l: (l["fichier"], l["position"])):
    champ = regles.nom_colonne(l["valeur"])
    if champ and (l["fichier"], champ) not in deja:
        deja.add((l["fichier"], champ))
        correspondance.append((l["fichier"], l["position"], champ, regles.base_prix(l["valeur"])))
    elif regles.propre(l["valeur"]):
        inconnus.append((l["edition"], None, "libellé de colonne", regles.propre(l["valeur"]), "libellé inconnu ou répété"))
corr = spark.createDataFrame(correspondance, "fichier string, position int, champ string, base_prix string")

large = (droites.where("projet > 0").join(F.broadcast(corr.drop("base_prix")), ["fichier", "position"])
         .groupBy("edition", "fichier", "projet").pivot("champ", CHAMPS).agg(F.first("valeur"))
         .where(" OR ".join(f"trim({c}) <> ''" for c in CHAMPS)))  # colonnes vides ajoutées par Excel
prix = corr.where("champ = 'cout_total'").select("fichier", "base_prix")

# COMMAND ----------
# 3. Un fichier est « à l'américaine » si un deuxième nombre dépasse 12 : ce ne peut pas être un mois.
deuxieme = lambda c: F.expr(f"try_cast(regexp_extract(trim({c}), '^[0-9]{{1,2}}/([0-9]{{1,2}})/[0-9]{{4}}$', 1) as int)")
formats = large.groupBy("fichier").agg(
    F.coalesce(F.max(F.greatest(deuxieme("date_debut"), deuxieme("date_fin"))) > 12, F.lit(False)).alias("americain"))

# 4. Appliquer les règles.
t_date = T.StructType([T.StructField(c, T.DateType()) for c in ("valeur", "basse", "haute")] + [T.StructField("probleme", T.StringType())])
t_montant = T.StructType([T.StructField(c, T.DoubleType()) for c in ("valeur", "bas", "haut")] + [T.StructField("probleme", T.StringType())])
t_note = T.StructType([T.StructField("valeur", T.StringType()), T.StructField("probleme", T.StringType())])
t_retenue = T.StructType([T.StructField("note", T.StringType()), T.StructField("origine", T.StringType())])
u_date, u_montant = F.udf(regles.lire_date, t_date), F.udf(regles.lire_montant, t_montant)
u_note, u_retenue = F.udf(regles.lire_note, t_note), F.udf(regles.note_retenue, t_retenue)
u_propre, u_cle = F.udf(regles.propre), F.udf(regles.cle_projet)
NOMS = regles.noms_responsables([l[0] for l in large.select("responsable").distinct().collect()])
u_masquer = F.udf(lambda texte: regles.masquer(texte, NOMS))

CHIFFRES = [*regles.MONTANTS, "ecart_annee_pct"]
lu = (large.join(formats, "fichier").join(prix, "fichier", "left")
      .withColumn("cle_projet", u_cle("id_officiel", "nom")).withColumn("nom", u_propre("nom"))
      .withColumn("_id", F.udf(regles.lire_id)("id_officiel")))
for c in ("date_debut", "date_fin"):
    lu = lu.withColumn(f"_{c}", u_date(c, "americain"))
for c in CHIFFRES:
    lu = lu.withColumn(f"_{c}", u_montant(c))
for c in ("note_autorite", "note_ministere"):
    lu = lu.withColumn(f"_{c}", u_note(c))
lu = lu.withColumn("_retenue", u_retenue("_note_autorite.valeur", "_note_ministere.valeur"))

# COMMAND ----------
# 5. Table propre. Les noms des responsables servent à masquer les textes, puis disparaissent.
montants = [e for c in regles.MONTANTS for e in (
    F.col(f"_{c}.valeur").alias(f"{c}_m"), F.col(f"_{c}.bas").alias(f"{c}_bas_m"), F.col(f"_{c}.haut").alias(f"{c}_haut_m"))]
projets = lu.where("nom <> ''").select(
    "edition", F.udf(regles.date_releve, T.DateType())("edition").alias("date_releve"),
    "cle_projet", F.expr("nullif(_id, '')").alias("id_officiel"),
    "nom", F.udf(regles.lire_ministere)("ministere").alias("ministere"),
    F.udf(regles.lire_categorie)("categorie").alias("categorie"),
    F.col("_date_debut.valeur").alias("date_debut"), F.col("_date_fin.valeur").alias("date_fin"),
    F.col("_date_fin.basse").alias("date_fin_basse"), F.col("_date_fin.haute").alias("date_fin_haute"),
    F.col("_date_fin.probleme").alias("date_fin_absence"),
    F.col("_note_autorite.valeur").alias("note_autorite"), F.col("_note_ministere.valeur").alias("note_ministere"),
    F.col("_retenue.note").alias("note"), F.col("_retenue.origine").alias("note_origine"),
    *montants, F.col("_ecart_annee_pct.valeur").alias("ecart_annee_pct_publie"), "base_prix",
    *[u_masquer(c).alias(c) for c in regles.TEXTES], "fichier")
# Un projet commun publié par deux ministères avec le même contenu n'est compté qu'une fois.
contenu = [c for c in projets.columns if c not in ("fichier", "ministere")]
projets = projets.orderBy("fichier").dropDuplicates(contenu)
(projets.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("workspace.silver.projet_edition"))

# 6. Tout ce qui n'a pas pu être lu, avec la raison.
rejets = [lu.where(F.col(f"_{c}.probleme").isNotNull()).select(
    "edition", "cle_projet", F.lit(c).alias("champ"), u_propre(c).alias("valeur_origine"), F.col(f"_{c}.probleme").alias("raison"))
    for c in ("date_debut", "date_fin", "note_autorite", "note_ministere", *CHIFFRES)]
schema_rejet = "edition int, cle_projet string, champ string, valeur_origine string, raison string"
rejets.append(spark.createDataFrame(inconnus, schema_rejet))
rejets.append(copies.select("edition", F.lit(None).cast("string").alias("cle_projet"), F.lit("fichier").alias("champ"),
                            F.col("fichier").alias("valeur_origine"), F.lit("fichier rangé dans la mauvaise édition").alias("raison")))
rejets.append(lu.where("nom = ''").select("edition", "cle_projet", F.lit("nom").alias("champ"),
                                         F.lit("").alias("valeur_origine"), F.lit("ligne sans nom de projet").alias("raison")))
(reduce(lambda a, b: a.unionByName(b), rejets)
 .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("workspace.silver.rejet"))

# COMMAND ----------
# 7. Contrôles : le notebook échoue si l'un d'eux n'est pas respecté.
p = spark.table("workspace.silver.projet_edition")
doublons = p.groupBy("edition", "cle_projet").count().where("count > 1").collect()
assert not doublons, f"Projets en double dans une édition : {doublons[:5]}"
assert not [c for c in p.columns if "responsable" in c], "Le nom des responsables ne doit pas être en Silver"
textes = [l[0] for l in p.select(F.lower(F.concat_ws(" ", "nom", *regles.TEXTES))).collect()]
assert not [n for n in NOMS if any(n.lower() in t for t in textes)], "Un nom de responsable reste dans un texte"
# Une seule valeur illisible est connue et acceptée : une faute de frappe d'origine (date de début « 1/012/2014 »).
illisibles = [l.asDict() for l in spark.table("workspace.silver.rejet").where("raison = 'illisible' AND valeur_origine <> '1/012/2014'").collect()]
assert not illisibles, f"Valeurs illisibles : {illisibles[:5]}"
dbutils.notebook.exit(json.dumps({str(l["edition"]): l["count"] for l in p.groupBy("edition").count().collect()}))
