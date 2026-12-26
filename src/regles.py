"""Règles de nettoyage (docs/03_cahier_des_charges.md, R1 à R3, R8, R9, R16, R17).

Python simple, sans PySpark ni pandas : les mêmes fonctions sont testées sur
GitHub et utilisées dans Databricks.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime

# Champ harmonisé -> motif cherché dans le libellé d'origine (en minuscules).
# L'ordre compte : le premier motif qui correspond gagne.
COLONNES = [
    ("id_officiel", r"^(gmpp id( number)?|major projects id|id numbers?)$"),
    ("nom", r"^project name$"),
    ("ministere", r"^department$"),
    ("categorie", r"^annual report category$"),
    ("description", r"^(description|project description|detailed description)"),
    ("note_autorite", r"^(mpa|ipa) (rag rating|delivery confidence)"),
    ("note_ministere", r"^sro delivery confidence"),
    ("commentaire_note", r"^departmental (commentary on|narrative, actions)"),
    ("date_debut", r"start date"),
    ("date_fin", r"end date"),
    ("commentaire_planning", r"narrative on schedule|^schedule narrative"),
    ("commentaire_budget", r"narrative on budget ?/ ?forecast|^in year variance narrative"),
    ("commentaire_cout", r"narrative on budgeted whole life|^costs narrative"),
    ("commentaire_benefices", r"narrative on budgeted benefits|^benefits narrative"),
    ("ecart_annee_pct", r"variance.*%"),
    ("cout_total", r"whole life cost"),
    ("benefices", r"^(total baseline )?benefits"),
    ("budget_annee", r"^(financial year|\d{4}/\d{2,4}).*(baseline|budget)"),
    ("prevision_annee", r"^(financial year|\d{4}/\d{2,4}).*forecast"),
    ("evaluation", r"evaluation plan"),
    ("responsable", r"senior responsible owner"),  # lu pour être masqué, puis supprimé
]
MONTANTS = ("budget_annee", "prevision_annee", "cout_total", "benefices")
TEXTES = ("description", "commentaire_note", "commentaire_planning", "commentaire_budget",
          "commentaire_cout", "commentaire_benefices")
CATEGORIES = [
    ("infrastruct", "Infrastructure et construction"),
    ("militar", "Capacité militaire"),
    ("transformation", "Transformation et services publics"),
    ("ict", "Informatique (ICT)"),
]
NOTES = {"red": "rouge", "amber/red": "ambre/rouge", "amber": "ambre",
         "amber/green": "ambre/vert", "green": "vert"}
MASQUE = "[nom retiré]"
MONTANT_MAX_M = 1_000_000  # 1 000 milliards de livres : au-delà, le montant n'est pas en millions


def lire_csv(octets: bytes) -> tuple[list[list[str]], str]:
    """Cellules du fichier, sans aucune correction, et encodage utilisé."""
    try:
        texte, encodage = octets.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        texte, encodage = octets.decode("cp1252", errors="replace"), "cp1252"
    return list(csv.reader(io.StringIO(texte, newline=""))), encodage


def propre(texte) -> str:
    """Espaces en trop et caractères invisibles retirés."""
    t = unicodedata.normalize("NFKC", texte or "")
    t = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def nom_colonne(libelle: str):
    l = propre(libelle).lower()
    return next((champ for champ, motif in COLONNES if re.search(motif, l)), None)


def bonne_edition(libelles, edition: int) -> bool:
    """Faux si l'année budgétaire écrite dans le fichier (« 2014/2015 Budget ») n'est pas celle de l'édition."""
    fins = {int(m[1]) + 1 for m in (re.match(r"(20\d\d)/\d{2,4}.*(budget|baseline)", propre(l).lower()) for l in libelles) if m}
    return not fins or edition in fins


def date_releve(edition: int) -> date:
    """R1 : septembre de l'année précédente jusqu'à 2020, puis mars."""
    return date(edition - 1, 9, 30) if edition <= 2020 else date(edition, 3, 31)


def raison_absence(texte: str):
    """R3 : pourquoi il n'y a pas de valeur. None si le texte semble en être une."""
    t = propre(texte).lower()
    if t in ("", "na", "n/a", "#n/a", "not applicable"):
        return "vide"
    if re.search(r"exempt|^section \d+", t):
        return "exempté"
    if re.search(r"planning stage|early planning|not in a position|not yet in a position", t):
        return "projet en préparation"
    if re.search(r"^(-|no|tbd|tbc|reset|no end date|no dca|not available|no departmental narrative"
                 r"|(data )?not provided( by department)?|legal sensitivity .*)$", t):
        return "non fourni"
    if re.search(r"^(inf|>\s*\d+%|cannot calculate .*|either zero or no .*|budget variance less than .*)$", t):
        return "pas de valeur exacte"
    return None


def _une_date(texte: str, americain: bool = False):
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", propre(texte)).replace(".", "/")
    t = re.sub(r"^(\d{4}-\d{2}-\d{2}) [\d:]+$", r"\1", t)
    jour_mois = ("%m/%d/%Y", "%m/%d/%y") if americain else ("%d/%m/%Y", "%d/%m/%y")
    for modele in ("%Y-%m-%d", *jour_mois, "%d %B %Y", "%d %b %Y", "%d-%b-%Y", "%d-%b-%y",
                   "%d-%B-%Y", "%b-%y", "%B %Y", "%b %Y"):
        try:
            return datetime.strptime(t, modele).date()
        except ValueError:
            continue
    return None


def _fourchette(texte: str) -> dict:
    return {cle.lower(): valeur.strip()
            for cle, valeur in re.findall(r"(Low|Mid|High):\s*(.*?)(?=,\s*(?:Low|Mid|High):|$)", texte)}


def lire_date(texte: str, americain: bool = False) -> tuple:
    """(date, basse, haute, problème). R2 : on retient Mid ; sans Mid, pas de date."""
    t = propre(texte)
    f = _fourchette(t)
    if f:
        basse, milieu, haute = (_une_date(f[c], americain) if c in f else None for c in ("low", "mid", "high"))
        return milieu, basse, haute, None if milieu else "fourchette sans date centrale"
    raison = raison_absence(t)
    if raison:
        return None, None, None, raison
    d = _une_date(t, americain)
    return d, None, None, None if d else "illisible"


def _un_montant(texte: str):
    # « œ » et « $ » sont des « £ » mal enregistrés (vérifié dans les fichiers Excel d'origine).
    t = re.sub(r"[£œ$ÿ%\s]", "", re.sub(r"\(as of .*\)$", "", propre(texte)))
    if t == "-" and re.search(r"[£œ]", texte):
        return 0.0  # affichage comptable d'un zéro
    t = re.sub(r"(?<=\d)m$", "", t)
    # Une virgule n'est acceptée que comme séparateur de milliers : 1,234.5
    if re.fullmatch(r"-?(\d+|\d{1,3}(,\d{3})+)(\.\d+)?", t):
        return float(t.replace(",", ""))
    return None


def lire_montant(texte: str) -> tuple:
    """(montant, bas, haut, problème), en millions de livres ou en pourcentage."""
    t = propre(texte)
    f = _fourchette(t)
    if f:
        bas, milieu, haut = (_un_montant(f[c]) if c in f else None for c in ("low", "mid", "high"))
        return milieu, bas, haut, None if milieu is not None else "fourchette sans valeur centrale"
    raison = raison_absence(t)
    if raison:
        return None, None, None, raison
    m = _un_montant(t)
    if m is not None and abs(m) > MONTANT_MAX_M:
        return None, None, None, "unité douteuse"
    return m, None, None, None if m is not None else "illisible"


def lire_note(texte: str) -> tuple:
    """(note, problème). R17 : les cinq niveaux sont conservés, jamais convertis."""
    t = re.sub(r"\s*/\s*", "/", propre(texte).lower())
    if t in NOTES:
        return NOTES[t], None
    return None, raison_absence(t) or "illisible"


def note_retenue(note_autorite, note_ministere) -> tuple:
    """R16 : la note de l'autorité centrale, sinon celle du responsable."""
    if note_autorite:
        return note_autorite, "autorité centrale"
    if note_ministere:
        return note_ministere, "responsable du projet"
    return None, None


def lire_categorie(texte: str) -> str:
    t = propre(texte).lower()
    if "government transformation" in t:
        return "Transformation et services publics"
    if "information and communication" in t:
        return "Informatique (ICT)"
    return next((nom for motif, nom in CATEGORIES if re.search(rf"\b{motif}", t)), "inconnue")


def lire_ministere(texte: str) -> str:
    """Sigle publié. Seules les écritures d'un même ministère à la même date sont réunies."""
    t = propre(texte).upper()
    if t.startswith("DOH"):
        return "DH"
    return {"DEFRA & DFT": "DEFRA", "DISCLOSURE AND BARRING SERVICE": "HO"}.get(t, t)


def nom_simple(nom: str) -> str:
    """Nom sans majuscules, ponctuation ni mots passe-partout. Les parenthèses sont gardées."""
    n = re.sub(r"\b(programme|program|project|the)\b", " ", propre(nom).lower().replace("&", " and "))
    return re.sub(r"[^a-z0-9]+", " ", n).strip() or propre(nom).lower()


def lire_id(id_officiel: str) -> str:
    """Le ministère de la Santé écrit DOH_ ou DH_ devant le même numéro, selon les années."""
    return re.sub(r"^DOH_", "DH_", propre(id_officiel).upper())


def cle_projet(id_officiel: str, nom: str) -> str:
    """R10 : identifiant officiel, sinon une clé provisoire faite avec le nom."""
    i = lire_id(id_officiel)
    if i:
        return i
    return "SANS-ID_" + re.sub(r"[^A-Z0-9]+", "-", propre(nom).upper()).strip("-")


def noms_responsables(valeurs) -> list[str]:
    """Noms de personnes tirés de la colonne des responsables (un ou plusieurs par case)."""
    noms = set()
    for valeur in valeurs:
        t = re.sub(r"\(.*?\)", " ", propre(valeur))
        if raison_absence(t):
            continue
        for nom in re.split(r"\s*(?:,|;|/|&|\band\b)\s*", t):
            if len(nom.split()) >= 2:
                noms.add(propre(nom))
    return sorted(noms, key=lambda n: (-len(n), n))


def masquer(texte: str, noms: list[str]) -> str:
    """Retire tous les noms connus : un commentaire peut citer le responsable d'un autre projet."""
    t = propre(texte)
    for nom in noms:
        if nom.lower() in t.lower():
            t = re.sub(rf"(?<!\w){re.escape(nom)}(?!\w)", MASQUE, t, flags=re.IGNORECASE)
    return t


def base_prix(libelle: str):
    """R9 : base de prix écrite dans le libellé (« Presented in 2024/25 Real Prices »)."""
    trouve = re.search(r"(\d{4}/\d{2}) real prices", propre(libelle).lower())
    return f"prix réels {trouve[1]}" if trouve else "non précisée"
