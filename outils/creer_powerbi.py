"""Écrit tout le projet Power BI (modèle TMDL et 5 pages PBIR) à partir de ce fichier.

    python outils/creer_powerbi.py       (Power BI Desktop FERMÉ, sinon il écrasera ces fichiers)

Le modèle lit les fichiers Parquet créés par src/exporter_power_bi.py.
"""
import json
import uuid
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "powerbi"
NOM = "Projet Clair"
RAPPORT, MODELE = DOSSIER / f"{NOM}.Report", DOSSIER / f"{NOM}.SemanticModel"
SCHEMAS = "https://developer.microsoft.com/json-schemas/fabric"
THEME = "Fluent2-CY26SU12"
SOURCE = "C:\\Users\\Public\\projet-clair"
EXEMPLE = "EMERGENCY SERVICES MOBILE COMMUNICATIONS"
NOTE = "Source : rapports annuels GMPP, gov.uk (Open Government Licence v3.0). Projet personnel, sans lien officiel avec le gouvernement britannique."
BLEU, ROUGE, GRIS, VERT, ORANGE = "#1F4E79", "#C0392B", "#8A94A3", "#3C8D5A", "#E07B39"


def identifiant(*morceaux: str) -> str:
    """Toujours le même pour le même objet : Git ne montre que les vrais changements."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "projet-clair/" + "/".join(morceaux)))


# ------------------------------------------------------------ Le modèle

T, E, D, J, B = "string", "int64", "double", "dateTime", "boolean"
ENTIER, UN, POURCENT, DATE = "#,0", "#,0.0", "0 %;-0 %;0 %", "mm/yyyy"
UN_PROJET = "HASONEVALUE ( Projets[projet_id] )"
DERNIER = "LASTNONBLANKVALUE ( 'Éditions'[edition], {} )"
FOURCHETTE = """IF ( COUNTROWS ( 'Prévisions' ) > 0, FORMAT ( MAX ( 'Prévisions'[date_basse] ), "mm/yyyy" ) & " à " & FORMAT ( MAX ( 'Prévisions'[date_haute] ), "mm/yyyy" ) )"""

# table Power BI : (fichier, {colonne: type}, [(mesure, DAX, format, explication)])
TABLES = {
    "Éditions": ("edition", {"edition": E, "date_releve": J}, []),
    "Projets": ("projet", {"projet_id": T, "projet": T, "statut": T, "premiere_edition": E, "derniere_edition": E, "nb_editions": E}, []),
    "Ministères": ("ministere", {"ministere": T, "nom_complet": T}, []),
    "Catégories": ("categorie", {"categorie": T, "ordre": E}, []),
    "Notes": ("note", {"note": T, "ordre": E, "definition": T}, []),
    "Promesses": ("promesse", {"projet_id": T, "edition": E, "ministere": T, "categorie": T, "note": T, "date_fin": J, "fin_annee": D, "ecart_mois": D,
                               "retard_important": E, "retard_grave": E, "premiere_date_fin": J, "ecart_total_mois": D, "definition_douteuse": B,
                               "annees_restantes": D, "budget_annee_m": D, "prevision_annee_m": D, "commentaire_planning": T, "commentaire_note": T, "date_fin_precedente": J, "contradiction": B}, [
        ("Projets suivis", "DISTINCTCOUNT ( Promesses[projet_id] )", ENTIER, "Projets présents dans le rapport choisi."),
        ("Projets comparés", "COUNT ( Promesses[retard_important] )", ENTIER, "Projets dont la date de fin est connue dans ce rapport et dans le précédent."),
        ("Retards importants", "SUM ( Promesses[retard_important] ) + 0", ENTIER, "La date de fin a reculé d'au moins 6 mois depuis le rapport précédent (R4)."),
        ("Retards graves", "SUM ( Promesses[retard_grave] ) + 0", ENTIER, "La date de fin a reculé de plus de 12 mois (R5)."),
        ("Part en retard", "DIVIDE ( SUM ( Promesses[retard_important] ), [Projets comparés] )", POURCENT, "Retards importants divisés par projets comparés, jamais par tous les projets."),
        ("Projets notés rouge", 'CALCULATE ( [Projets suivis], KEEPFILTERS ( Notes[note] = "rouge" ) ) + 0', ENTIER, "Rouge ne veut pas dire échec (R18)."),
        ("Fin promise", f"IF ( {UN_PROJET}, AVERAGE ( Promesses[fin_annee] ) )", "0.0", "Date de fin en années : 2027,5 = milieu de 2027. Un seul projet à la fois."),
        ("Première promesse", f"IF ( {UN_PROJET}, MIN ( Promesses[premiere_date_fin] ) )", DATE, "Première date de fin connue."),
        ("Dernière promesse", f"IF ( {UN_PROJET}, {DERNIER.format('MAX ( Promesses[date_fin] )')} )", DATE, "Date de fin du rapport le plus récent."),
        ("Recul total en années", f"IF ( {UN_PROJET}, DIVIDE ( {DERNIER.format('MAX ( Promesses[ecart_total_mois] )')}, 12 ) )", UN, "Entre la première et la dernière promesse."),
        ("Contradictions", "CALCULATE ( COUNTROWS ( Promesses ), KEEPFILTERS ( Promesses[contradiction] = TRUE () ) ) + 0", ENTIER,
         "Le commentaire dit que la date de fin n'a pas changé, mais la date publiée a reculé d'au moins 6 mois."),
        ("Contradictions, tous rapports", "CALCULATE ( [Contradictions], REMOVEFILTERS () )", ENTIER, "Depuis 2013. Seuls les commentaires récents ont une phrase type facile à reconnaître."),
        ("Part des retards contredits", "DIVIDE ( [Contradictions], [Retards importants] )", POURCENT, "Parmi les retards importants du rapport choisi."),
        ("Rapports lus", "COUNTROWS ( Promesses )", ENTIER, "Nombre de rapports annuels où le projet apparaît."),
    ]),
    "Prévisions": ("prevision", {"projet_id": T, "edition": E, "ministere": T, "categorie": T, "note": T, "rang": E, "dans_la_liste": B, "risque": D, "cas_compares": E,
                                 "cas_en_retard": E, "cas_semblables": T, "passe": T, "mois_bas": D, "mois_haut": D, "date_promise": J, "date_basse": J, "date_haute": J,
                                 "fin_basse_annee": D, "fin_haute_annee": D, "issue": T, "ecart_reel_mois": D, "dans_la_fourchette": E}, [
        ("Fin au plus tôt", f"IF ( {UN_PROJET}, AVERAGE ( 'Prévisions'[fin_basse_annee] ) )", "0.0", "Bas de la fourchette à 80 %."),
        ("Fin au plus tard", f"IF ( {UN_PROJET}, AVERAGE ( 'Prévisions'[fin_haute_annee] ) )", "0.0", "Haut de la fourchette à 80 %."),
        ("Risque estimé", f"IF ( {UN_PROJET}, {DERNIER.format("MAX ( 'Prévisions'[risque] )")} )", POURCENT, "Risque d'un retard d'au moins 6 mois dans le rapport suivant."),
        ("Fourchette de fin", f"IF ( {UN_PROJET}, {DERNIER.format(FOURCHETTE)} )", None, "Fourchette à 80 % calculée sur les projets semblables."),
        ("Cas semblables", f"IF ( {UN_PROJET}, {DERNIER.format("MAX ( 'Prévisions'[cas_semblables] )")} )", None, "Cas passés du même groupe qui ont eu un retard important."),
        ("Fourchettes justes au test final", "CALCULATE ( DIVIDE ( SUM ( 'Prévisions'[dans_la_fourchette] ), COUNT ( 'Prévisions'[dans_la_fourchette] ) ), REMOVEFILTERS (), "
         "'Prévisions'[edition] >= 2022, 'Prévisions'[edition] <= 2025 )", POURCENT, "Éditions 2022 à 2025. Cible : de 70 à 90 %."),
    ]),
    "Preuve": ("preuve", {"edition": E, "methode": T, "ordre": E, "retards_trouves": D}, [
        ("Retards trouvés", "SUM ( Preuve[retards_trouves] )", UN, "Vrais retards dans une liste de 10 projets par édition."),
        ("Radar, sur 40 signalés", 'CALCULATE ( [Retards trouvés], REMOVEFILTERS (), Preuve[methode] = "Radar" )', UN, "Test final. Cible : 24."),
        ("Note officielle, sur 40", 'CALCULATE ( [Retards trouvés], REMOVEFILTERS (), Preuve[methode] = "Note officielle" )', UN, "Même règle que le radar ; égalités comptées en moyenne."),
        ("Au hasard, sur 40", 'CALCULATE ( [Retards trouvés], REMOVEFILTERS (), Preuve[methode] = "Au hasard" )', UN, "Ce que donnerait un tirage au sort."),
    ]),
}
RELATIONS = [(f"{t}.{c}", v) for t in ("Promesses", "Prévisions") for c, v in (
    ("projet_id", "Projets.projet_id"), ("edition", "Éditions.edition"), ("ministere", "Ministères.ministere"), ("categorie", "Catégories.categorie"), ("note", "Notes.note"))]
CLES = {"Éditions": "edition", "Projets": "projet_id", "Ministères": "ministere", "Catégories": "categorie", "Notes": "note"}
TRI = {("Catégories", "categorie"): "ordre", ("Notes", "note"): "ordre", ("Preuve", "methode"): "ordre"}


def nom_tmdl(nom: str) -> str:
    return nom if nom.isidentifier() and nom.isascii() else "'" + nom.replace("'", "''") + "'"


def table_tmdl(nom: str) -> str:
    source, colonnes, mesures = TABLES[nom]
    l = [f"table {nom_tmdl(nom)}", f"\tlineageTag: {identifiant(nom)}", ""]
    for m, dax, forme, aide in mesures:
        l += [f"\t/// {aide}", f"\tmeasure {nom_tmdl(m)} = {dax}"] + ([f"\t\tformatString: {forme}"] if forme else []) + [f"\t\tlineageTag: {identifiant(nom, 'mesure', m)}", ""]
    for c, type_ in colonnes.items():
        l += [f"\tcolumn {c}", f"\t\tdataType: {type_}"] + (["\t\tisKey"] if CLES.get(nom) == c else [])
        l += {E: ["\t\tformatString: 0"], J: [f"\t\tformatString: {DATE}"], D: [f"\t\tformatString: {POURCENT if c == 'risque' else '#,0.0'}"]}.get(type_, [])
        l += [f"\t\tlineageTag: {identifiant(nom, c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        l += [f"\t\tsortByColumn: {TRI[nom, c]}"] if (nom, c) in TRI else []
        l += ["", "\t\tannotation SummarizationSetBy = User"] + (["", "\t\tannotation UnderlyingDateTimeDataType = Date"] if type_ == J else []) + [""]
    l += [f"\tpartition {source} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
          f'\t\t\t\t    Source = Parquet.Document(File.Contents(Dossier & "\\{source}.parquet"))', "\t\t\t\tin", "\t\t\t\t    Source", "",
          "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(l)


def ecrire(chemin: Path, contenu) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    texte = contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False, indent=2) + "\n"
    chemin.write_text(texte, encoding="utf-8", newline="\n")


def plateforme(genre: str) -> dict:
    return {"$schema": f"{SCHEMAS}/gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": genre, "displayName": NOM},
            "config": {"version": "2.0", "logicalId": identifiant(genre)}}


def ecrire_modele() -> None:
    d = MODELE / "definition"
    ecrire(MODELE / ".platform", plateforme("SemanticModel"))
    ecrire(MODELE / "definition.pbism", {"version": "4.2", "settings": {}})
    ecrire(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
    ordre = json.dumps(["Dossier", *(t[0] for t in TABLES.values())], ensure_ascii=False)
    ecrire(d / "model.tmdl", "\n".join([
        "model Model", "\tculture: fr-FR", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: fr-FR", "\tdataAccessOptions",
        "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "", f"annotation PBI_QueryOrder = {ordre}", "",
        *(f"ref table {nom_tmdl(t)}" for t in TABLES), ""]))
    ecrire(d / "expressions.tmdl", "\n".join([
        "/// Dossier des fichiers Parquet. À changer ici si le rapport est ouvert sur un autre PC.",
        f'expression Dossier = "{SOURCE}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {identifiant('Dossier')}", "", "\tannotation PBI_ResultType = Text", ""]))
    for t in TABLES:
        ecrire(d / "tables" / f"{t}.tmdl", table_tmdl(t))
    cle = lambda x: ".".join(nom_tmdl(m) for m in x.split("."))
    ecrire(d / "relationships.tmdl", "\n".join(f"relationship {identifiant(a, b)}\n\tfromColumn: {cle(a)}\n\ttoColumn: {cle(b)}\n" for a, b in RELATIONS))


# ------------------------------------------------------------ Les visuels

def lit(v: str) -> dict:
    return {"expr": {"Literal": {"Value": v}}}


def txt(v: str) -> dict:
    return lit("'" + v.replace("'", "''") + "'")


def couleur(c: str) -> dict:
    return {"solid": {"color": txt(c)}}


def champ(genre: str, table: str, nom: str, affiche: str | None) -> dict:
    connus = [m[0] for m in TABLES[table][2]] if genre == "Measure" else TABLES[table][1]
    assert nom in connus, f"{table}[{nom}] n'existe pas"
    return {"field": {genre: {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}},
            "queryRef": f"{table}.{nom}", "nativeQueryRef": nom} | ({"displayName": affiche} if affiche else {})


def mes(table: str, nom: str, affiche: str | None = None) -> dict:
    return champ("Measure", table, nom, affiche)


def col(table: str, nom: str, affiche: str | None = None) -> dict:
    return champ("Column", table, nom, affiche)


def visuel(genre: str, roles: dict, titre: str | None = None, tri: tuple | None = None, objets: dict | None = None) -> dict:
    q = {"queryState": {r: {"projections": [p | ({"active": True} if "Column" in p["field"] and r in ("Category", "Values") and genre != "tableEx" else {})
                                            for p in ps]} for r, ps in roles.items()}}
    if tri:
        q["sortDefinition"] = {"sort": [{"field": tri[0]["field"], "direction": tri[1]}], "isDefaultSort": False}
    v = {"visualType": genre, "query": q, "drillFilterOtherVisuals": True} | ({"objects": objets} if objets else {})
    if titre:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": txt(titre)}}], "subTitle": [{"properties": {"show": lit("false")}}]}
    return v


def carte(table: str, mesure: str, affiche: str | None = None) -> dict:
    return visuel("cardVisual", {"Data": [mes(table, mesure, affiche)]})


def condition(table: str, nom: str, valeurs: list[str]) -> dict:
    return {"Version": 2, "From": [{"Name": "f", "Entity": table, "Type": 0}], "Where": [{"Condition": {"In": {
        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": nom}}], "Values": [[{"Literal": {"Value": v}}] for v in valeurs]}}}]}


def filtre(table: str, nom: str, valeurs: list[str]) -> dict:
    return {"name": identifiant("filtre", table, nom, *valeurs).replace("-", "")[:20], "type": "Categorical",
            "field": col(table, nom)["field"], "filter": condition(table, nom, valeurs)}


def liste(table: str, nom: str, entete: str, choix: str | None = None, deroulante: bool = False, recherche: bool = False, groupe: str | None = None) -> dict:
    """Avec `choix`, une seule valeur à la fois, et celle-ci est choisie à l'ouverture."""
    objets = {"data": [{"properties": {"mode": txt("Dropdown" if deroulante else "Basic")}}], "header": [{"properties": {"text": txt(entete)}}]}
    general = {}
    if choix:
        objets["selection"] = [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}]
        general["filter"] = {"filter": condition(table, nom, [choix])}
    if recherche:
        general["selfFilterEnabled"] = lit("true")
    if general:
        objets["general"] = [{"properties": general}]
    v = visuel("slicer", {"Values": [col(table, nom)]}, objets=objets)
    return v | ({"syncGroup": {"groupName": groupe, "fieldChanges": True, "filterChanges": True}} if groupe else {})


def tableau(colonnes: list[tuple[dict, int]], titre: str, tri: tuple | None = None, taille: int = 12) -> dict:
    """Chaque colonne a sa largeur : les textes longs passent à la ligne au lieu d'être coupés."""
    police = lambda: {"fontSize": lit(f"{taille}D"), "wordWrap": lit("true")}
    return visuel("tableEx", {"Values": [c for c, _ in colonnes]}, titre, tri, {
        "values": [{"properties": police()}], "columnHeaders": [{"properties": police() | {"autoSizeColumnWidth": lit("false")}}],
        "total": [{"properties": {"totals": lit("false")}}],
        "columnWidth": [{"properties": {"value": lit(f"{largeur}D")}, "selector": {"metadata": c["queryRef"]}} for c, largeur in colonnes]})


def note(t: str, taille: int = 11, gras: bool = False) -> dict:
    style = {"fontSize": f"{taille}pt", "color": BLEU if gras else "#4A5564"} | ({"fontWeight": "bold"} if gras else {})
    cache = {"visualContainerObjects": {"background": [{"properties": {"show": lit("false")}}], "border": [{"properties": {"show": lit("false")}}]}}
    return {"visualType": "textbox", "drillFilterOtherVisuals": True, "objects": {"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": x, "textStyle": style}]} for x in t.split("\n")]}}]}} | cache


def teintes(paires: list[tuple[dict, str]], etiquettes: bool = False, depart: str | None = None) -> dict:
    """Couleur de chaque courbe ou barre, et axe des dates resserré."""
    o = {"dataPoint": [{"properties": {"fill": couleur(c)}, "selector": {"metadata": p["queryRef"]}} for p, c in paires]}
    if etiquettes:
        o["labels"] = [{"properties": {"show": lit("true")}}]
    if depart:
        o["valueAxis"] = [{"properties": {"start": lit(depart)}}]
    return o


# ------------------------------------------------------------ Les pages : (nom, x, y, largeur, hauteur, visuel, filtres)

def bandeau(titre: str) -> tuple:
    return ("titre", 24, 14, 1500, 62, note(titre, 24, True))


def bas(t: str) -> tuple:
    return ("bas", 24, 1008, 1872, 66, note(f"{t}\n{NOTE}"))


def cartes(x: int, largeur: int, contenu: list[tuple]) -> list:
    pas = largeur / len(contenu)
    return [(f"carte{i}", round(x + i * pas), 90, round(pas) - 14, 124, carte(*c)) for i, c in enumerate(contenu)]


def page_machine() -> list:
    fin = mes("Promesses", "Fin promise")
    return [
        bandeau("Machine à remonter le temps : que promettait-on chaque année ?"),
        ("projets", 24, 90, 470, 904, liste("Projets", "projet", "Choisis un projet", f"'{EXEMPLE}'", recherche=True, groupe="projet"),
         [filtre("Projets", "nb_editions", [f"{n}L" for n in range(3, 15)])]),
        *cartes(510, 1400, [("Promesses", "Première promesse"), ("Promesses", "Dernière promesse"), ("Promesses", "Recul total en années"),
                            ("Promesses", "Retards importants"), ("Promesses", "Rapports lus")]),
        ("courbe", 510, 228, 1386, 420, visuel("lineChart", {"Category": [col("Éditions", "edition", "Rapport")], "Y": [fin]},
                                              "Date de fin promise dans chaque rapport : une ligne plate = promesse tenue", (col("Éditions", "edition"), "Ascending"),
                                              teintes([(fin, BLEU)], True) | {"lineStyles": [{"properties": {"showMarker": lit("true"), "strokeWidth": lit("4L"), "lineChartType": txt("linear")}}]})),
        ("histoire", 510, 662, 1386, 332, tableau([
            (col("Promesses", "edition", "Rapport"), 130), (col("Promesses", "date_fin", "Fin promise"), 170), (col("Promesses", "ecart_mois", "Décalage depuis le rapport précédent (mois)"), 350),
            (col("Promesses", "ecart_total_mois", "Décalage total (mois)"), 250), (col("Promesses", "note", "Note officielle"), 200), (col("Promesses", "annees_restantes", "Années restantes"), 200)],
            "L'histoire du projet, rapport par rapport", (col("Promesses", "edition"), "Descending"))),
        bas("Projets présents dans au moins 3 rapports. Entre les rapports 2020 et 2021, il s'est passé 18 mois au lieu de 12. Un trou = date non publiée."),
    ]


def page_portefeuille() -> list:
    part, retards = mes("Promesses", "Part en retard"), mes("Promesses", "Retards importants")
    return [
        bandeau("Portefeuille : où sont les retards ?"),
        ("edition", 1540, 14, 356, 70, liste("Éditions", "edition", "Rapport", "2026L", deroulante=True)),
        *cartes(24, 1886, [("Promesses", "Projets suivis"), ("Promesses", "Projets comparés"), ("Promesses", "Retards importants"), ("Promesses", "Part en retard"), ("Promesses", "Projets notés rouge")]),
        ("annees", 24, 228, 920, 330, visuel("clusteredColumnChart", {"Category": [col("Éditions", "edition", "Rapport")], "Y": [part]},
                                             "Part des projets qui reculent d'au moins 6 mois (tous les rapports)", (col("Éditions", "edition"), "Ascending"), teintes([(part, BLEU)], True))),
        ("ministeres", 960, 228, 460, 330, visuel("clusteredBarChart", {"Category": [col("Ministères", "ministere", "Ministère")], "Y": [retards]},
                                                 "Retards importants par ministère", (retards, "Descending"), teintes([(retards, BLEU)], True))),
        ("notes", 1436, 228, 460, 330, visuel("clusteredBarChart", {"Category": [col("Notes", "note", "Note")], "Y": [mes("Promesses", "Projets suivis")]},
                                             "Projets par note officielle", (mes("Promesses", "Projets suivis"), "Descending"), teintes([(mes("Promesses", "Projets suivis"), BLEU)], True))),
        ("reculs", 24, 572, 1872, 422, tableau([
            (col("Projets", "projet", "Projet"), 640), (col("Promesses", "ministere", "Ministère"), 130), (col("Promesses", "categorie", "Catégorie"), 330),
            (col("Promesses", "premiere_date_fin", "Première promesse"), 180), (col("Promesses", "date_fin", "Promesse actuelle"), 180),
            (col("Promesses", "ecart_total_mois", "Recul total (mois)"), 190), (col("Promesses", "note", "Note officielle"), 160)],
            "Les projets qui ont le plus reculé depuis leur première promesse", (col("Promesses", "ecart_total_mois"), "Descending")),
         [filtre("Promesses", "definition_douteuse", ["false"])]),
        bas("La part en retard divise par les projets comparés (date connue dans deux rapports). 2021 couvre 18 mois. Le tableau écarte les projets dont une date a bougé de plus de 10 ans en un rapport."),
    ]


def page_fiche() -> list:
    fin, tot, tard = mes("Promesses", "Fin promise"), mes("Prévisions", "Fin au plus tôt"), mes("Prévisions", "Fin au plus tard")
    return [
        bandeau("Fiche projet : la promesse face aux projets semblables"),
        ("projets", 1240, 14, 656, 70, liste("Projets", "projet", "Projet", f"'{EXEMPLE}'", deroulante=True, recherche=True, groupe="projet"),
         [filtre("Projets", "nb_editions", [f"{n}L" for n in range(3, 15)])]),
        *cartes(24, 1886, [("Promesses", "Dernière promesse"), ("Prévisions", "Fourchette de fin", "Fourchette à 80 %"), ("Prévisions", "Cas semblables", "Retards chez les semblables"),
                           ("Prévisions", "Risque estimé"), ("Prévisions", "Fourchettes justes au test final")]),
        ("fourchette", 24, 228, 1872, 370, visuel("lineChart", {"Category": [col("Éditions", "edition", "Rapport")], "Y": [fin, tard]},
                                                  "Date promise et date au plus tard d'après les projets semblables", (col("Éditions", "edition"), "Ascending"),
                                                  teintes([(fin, BLEU), (tard, ORANGE)]) | {"lineStyles": [{"properties": {"showMarker": lit("true"), "strokeWidth": lit("4L"), "lineChartType": txt("linear")}}]})),
        ("commentaires", 24, 612, 1872, 382, tableau([
            (col("Promesses", "edition", "Rapport"), 90), (col("Promesses", "note", "Note"), 120), (col("Promesses", "commentaire_planning", "Commentaire officiel sur le planning (anglais)"), 800),
            (col("Promesses", "commentaire_note", "Commentaire officiel sur la note (anglais)"), 800)], "Ce que le ministère écrivait", (col("Promesses", "edition"), "Descending"), 11)),
        bas("Fourchette = du 10e au 90e centile des décalages d'un rapport au suivant, chez les projets de même catégorie et de même temps restant. Pas de prévision avant 2018, ni en 2020."),
    ]


def page_radar() -> list:
    trouves = mes("Preuve", "Retards trouvés")
    return [
        bandeau("Radar : quels projets regarder en premier ?"),
        ("edition", 1540, 14, 356, 70, liste("Éditions", "edition", "Rapport", "2026L", deroulante=True), [filtre("Éditions", "edition", [f"{e}L" for e in (2018, 2019, 2021, 2022, 2023, 2024, 2025, 2026)])]),
        *cartes(24, 1886, [("Preuve", "Radar, sur 40 signalés"), ("Preuve", "Note officielle, sur 40"), ("Preuve", "Au hasard, sur 40"), ("Prévisions", "Fourchettes justes au test final")]),
        ("liste", 24, 228, 1872, 430, tableau([
            (col("Prévisions", "rang", "Rang"), 70), (col("Projets", "projet", "Projet"), 480), (col("Prévisions", "ministere", "Ministère"), 110), (col("Prévisions", "note", "Note"), 90),
            (col("Prévisions", "risque", "Risque estimé"), 130), (col("Prévisions", "cas_semblables", "Retards chez les semblables"), 230), (col("Prévisions", "passe", "Passé du projet"), 180),
            (col("Prévisions", "date_promise", "Fin promise"), 130), (col("Prévisions", "date_haute", "Au plus tard (80 %)"), 180), (col("Prévisions", "issue", "Rapport suivant"), 190)],
            "Les 10 projets signalés dans le rapport choisi, et ce qui est arrivé ensuite", (col("Prévisions", "rang"), "Ascending")), [filtre("Prévisions", "dans_la_liste", ["true"])]),
        ("preuve", 24, 672, 1100, 322, visuel("clusteredColumnChart", {"Category": [col("Preuve", "edition", "Rapport")], "Series": [col("Preuve", "methode", "Méthode")], "Y": [trouves]},
                                              "Test final : vrais retards trouvés dans une liste de 10", (col("Preuve", "edition"), "Ascending"), {"labels": [{"properties": {"show": lit("true")}}]})),
        ("lecture", 1140, 672, 756, 322, note(
            "Comment lire cette page\n"
            "• La liste aide à choisir par où commencer. Elle ne prédit pas : au test final, 12 projets signalés sur 40 ont vraiment eu un retard important.\n"
            "• La cible était de 24 : elle est ratée. Le radar ne fait pas mieux que la note officielle.\n"
            "• La fourchette de dates, elle, a été juste 8 fois sur 10 (cible : de 7 à 9).\n"
            "• « Non confirmé » : le projet a disparu du rapport suivant, ou sa date n'est plus publiée.", 14)),
        bas("Les règles et les cibles ont été écrites avant le test, lancé une seule fois. Le radar a été réglé sur 2018, 2019 et 2021 : leurs listes sont plutôt optimistes."),
    ]


def page_verifier() -> list:
    nombre = mes("Promesses", "Contradictions")
    return [
        bandeau("À vérifier : le texte dit « inchangé », la date dit autre chose"),
        ("edition", 1540, 14, 356, 70, liste("Éditions", "edition", "Rapport", "2026L", deroulante=True)),
        *cartes(24, 1100, [("Promesses", "Contradictions"), ("Promesses", "Part des retards contredits"), ("Promesses", "Contradictions, tous rapports")]),
        ("annees", 24, 228, 1086, 250, visuel("clusteredColumnChart", {"Category": [col("Éditions", "edition", "Rapport")], "Y": [nombre]},
                                              "Contradictions par rapport", (col("Éditions", "edition"), "Ascending"), teintes([(nombre, BLEU)], True))),
        ("lecture", 1140, 96, 756, 382, note(
            "Pourquoi cette page\n"
            "• Dans le même fichier officiel, une colonne donne la date de fin et un commentaire l'explique.\n"
            "• Ici, le commentaire dit que la date n'a pas changé, alors que la colonne montre un recul d'au moins 6 mois depuis le rapport précédent.\n"
            "• On ne peut pas savoir lequel des deux est juste : commentaire pas mis à jour, ou date mal saisie ? C'est une question à poser au chef de projet.\n"
            "• Aucune prédiction ici, et aucune IA : une comparaison de textes et de dates.", 14)),
        ("liste", 24, 492, 1872, 502, tableau([
            (col("Projets", "projet", "Projet"), 470), (col("Promesses", "ministere", "Ministère"), 110), (col("Promesses", "date_fin_precedente", "Date du rapport précédent"), 200),
            (col("Promesses", "date_fin", "Date de ce rapport"), 160), (col("Promesses", "ecart_mois", "Écart (mois)"), 120), (col("Promesses", "commentaire_planning", "Ce que dit le commentaire officiel (anglais)"), 750)],
            "Les projets à vérifier, du plus grand écart au plus petit", (col("Promesses", "ecart_mois"), "Descending"), 11), [filtre("Promesses", "contradiction", ["true"])]),
        bas("Repérage automatique de la phrase « end-date remained the same » et de ses variantes : d'autres contradictions, écrites autrement, peuvent exister."),
    ]


# page : (titre, contenu, [(source, cible) sans filtre entre eux])
PAGES = {"machine": ("Machine à remonter le temps", page_machine, []), "portefeuille": ("Portefeuille", page_portefeuille, [("edition", "annees")]),
         "verifier": ("À vérifier", page_verifier, [("edition", "annees")]),
         "fiche": ("Fiche projet", page_fiche, []), "radar": ("Radar", page_radar, [])}


def ecrire_pages() -> None:
    ecrire(DOSSIER / f"{NOM}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NOM}.Report"}}], "settings": {"enableAutoRecovery": True}})
    ecrire(RAPPORT / ".platform", plateforme("Report"))
    ecrire(RAPPORT / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOM}.SemanticModel"}}})
    ecrire(RAPPORT / "StaticResources" / "RegisteredResources" / "Clair.json", {
        "name": "Clair", "dataColors": [BLEU, ORANGE, GRIS, VERT, ROUGE, "#6C5B9E", "#2A9D8F", "#B8860B"], "foreground": "#1C2430", "background": "#FFFFFF", "tableAccent": BLEU,
        "visualStyles": {"page": {"*": {"background": [{"color": {"solid": {"color": "#F1F4F8"}}, "transparency": 0}]}},
                         "*": {"*": {"background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                                     "border": [{"show": True, "color": {"solid": {"color": "#D9E0E9"}}, "radius": 8}],
                                     "title": [{"fontColor": {"solid": {"color": BLEU}}, "bold": True, "fontSize": 13}]}}}})
    d = RAPPORT / "definition"
    versions = {"visual": "2.16.0", "report": "3.5.0", "page": "2.4.0"}
    ecrire(d / "version.json", {"$schema": f"{SCHEMAS}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    ecrire(d / "report.json", {
        "$schema": f"{SCHEMAS}/item/report/definition/report/3.5.0/schema.json",
        "themeCollection": {"baseTheme": {"name": THEME, "reportVersionAtImport": versions, "type": "SharedResources"},
                            "customTheme": {"name": "Clair.json", "reportVersionAtImport": versions, "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": THEME, "path": f"BaseThemes/{THEME}.json", "type": "BaseTheme"}]},
                             {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "Clair.json", "path": "Clair.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    code = lambda *m: identifiant(*m).replace("-", "")[:20]
    for ancien in (d / "pages").glob("*/visuals/*/visual.json"):
        ancien.unlink()
        ancien.parent.rmdir()
    for p, (titre, contenu, separes) in PAGES.items():
        for i, (nom, x, y, w, h, v, *f) in enumerate(contenu()):
            ecrire(d / "pages" / code("page", p) / "visuals" / code("visuel", p, nom) / "visual.json", {
                "$schema": f"{SCHEMAS}/item/report/definition/visualContainer/2.16.0/schema.json", "name": code("visuel", p, nom),
                "position": {"x": x, "y": y, "z": (i + 1) * 1000, "height": h, "width": w, "tabOrder": (i + 1) * 1000}, "visual": v}
                | ({"filterConfig": {"filters": f[0]}} if f else {}))
        ecrire(d / "pages" / code("page", p) / "page.json", {
            "$schema": f"{SCHEMAS}/item/report/definition/page/2.2.0/schema.json", "name": code("page", p), "displayName": titre, "displayOption": "FitToPage", "height": 1080, "width": 1920}
            | ({"visualInteractions": [{"source": code("visuel", p, a), "target": code("visuel", p, b), "type": "NoFilter"} for a, b in separes]} if separes else {}))
    ecrire(d / "pages" / "pages.json", {"$schema": f"{SCHEMAS}/item/report/definition/pagesMetadata/1.1.0/schema.json",
                                        "pageOrder": [code("page", p) for p in PAGES], "activePageName": code("page", "machine")})


def main() -> None:
    ecrire_modele()
    ecrire_pages()
    print(f"{len(TABLES)} tables, {sum(len(t[2]) for t in TABLES.values())} mesures, {len(RELATIONS)} relations, {len(PAGES)} pages")


if __name__ == "__main__":
    main()
