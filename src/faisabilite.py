"""Étape 2 : y a-t-il assez de projets suivis plusieurs années pour prévoir ?

Lecture exploratoire des CSV 2013-2026. Les vraies couches Bronze et Silver
seront construites aux étapes 6 et 7 ; ici on mesure seulement.
Écrit docs/resultats/02_faisabilite.json (chiffres agrégés, aucun nom de personne).

Usage : python src/faisabilite.py
"""
import csv
import io
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

RACINE = Path(__file__).resolve().parent.parent
BRUT = RACINE / "data" / "raw"
SORTIE = RACINE / "docs" / "resultats" / "02_faisabilite.json"
SIX_MOIS, DOUZE_MOIS = 181, 365  # en jours ; 31/08 -> 28/02 = 181 jours
SEUIL_NOM = 90  # ressemblance minimale (sur 100) pour rapprocher deux noms

# Champ -> mots que le libellé doit contenir (testés en minuscules)
CHAMPS = {
    "id": r"^(gmpp id( number)?|major projects id|id numbers?)$",
    "nom": r"^project name$",
    "ministere": r"^department$",
    "note_autorite": r"^(mpa|ipa) (rag rating|delivery confidence)",
    "note_ministere": r"^sro delivery confidence",
    "commentaire_note": r"^departmental (commentary on|narrative, actions)",
    "debut": r"start date",
    "fin": r"end date",
    "commentaire_planning": r"(narrative on schedule|schedule narrative)",
}


def lire_csv(chemin: Path) -> list[list[str]]:
    octets = chemin.read_bytes()
    try:
        texte = octets.decode("utf-8-sig")
    except UnicodeDecodeError:
        texte = octets.decode("cp1252", errors="replace")
    return [[re.sub(r"\s+", " ", c).strip() for c in ligne]
            for ligne in csv.reader(io.StringIO(texte, newline=""))]


def lire_fichier(chemin: Path, annee: int) -> list[dict]:
    tableau = lire_csv(chemin)
    if annee <= 2020:  # tableau couché : un projet par colonne
        largeur = max(map(len, tableau))
        tableau = [[l[i] if i < len(l) else "" for l in tableau] for i in range(largeur)]
    entete = {}
    for champ, motif in CHAMPS.items():
        for i, libelle in enumerate(tableau[0]):
            if re.search(motif, libelle.lower()):
                entete[champ] = i
                break
    projets = []
    for ligne in tableau[1:]:
        projet = {c: (ligne[entete[c]] if c in entete and entete[c] < len(ligne) else "") for c in CHAMPS}
        if projet["nom"]:
            projets.append({"annee": annee, "fichier": chemin.name, **projet})
    return projets


def dates_americaines(textes) -> bool:
    """Vrai si le fichier écrit mois/jour/année : un 2e nombre > 12 ne peut pas être un mois."""
    morceaux = [re.fullmatch(r"(\d{1,2})/(\d{1,2})/\d{4}", t) for t in textes]
    return any(m and int(m[2]) > 12 for m in morceaux)


def lire_date(texte: str, americain: bool = False):
    """Une date, ou None. Pour une fourchette Low/Mid/High, on prend Mid (règle provisoire)."""
    milieu = re.search(r"Mid:\s*(\d{2}/\d{2}/\d{4})", texte)
    if milieu:
        texte = milieu[1]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}( [\d:]+)?", texte):
        return pd.to_datetime(texte[:10], errors="coerce")
    if re.fullmatch(r"\d{1,2}[/.]\d{1,2}[/.]\d{4}", texte):
        return pd.to_datetime(texte.replace(".", "/"), format="%m/%d/%Y" if americain else "%d/%m/%Y", errors="coerce")
    if re.fullmatch(r"\d{1,2}[/.]\d{1,2}[/.]\d{2}", texte):
        return pd.to_datetime(texte.replace(".", "/"), format="%d/%m/%y", errors="coerce")
    propre = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", texte)
    for modele in ("%d %B %Y", "%d %b %Y", "%d-%b-%Y", "%d-%b-%y", "%b-%y", "%B %Y", "%b %Y", "%d-%B-%Y"):
        date = pd.to_datetime(propre, format=modele, errors="coerce")
        if not pd.isna(date):
            return date
    return pd.NaT


def lire_note(texte: str) -> str:
    t = texte.lower().strip()
    for cle in ("amber/red", "amber/green", "amber", "red", "green", "reset"):
        if re.fullmatch(re.escape(cle).replace("/", r"\s*/\s*"), t):
            return cle
    if re.search(r"exempt|section \d+", t):
        return "exempt"
    return "absente" if t in ("", "na", "n/a", "not applicable") else "autre"


def nom_simple(nom: str) -> str:
    n = re.sub(r"\(.*?\)", " ", nom.lower().replace("&", " and "))
    n = re.sub(r"\b(programme|program|project|the)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", " ", n).strip() or nom.lower()


def rapprocher(avant: pd.DataFrame, apres: pd.DataFrame) -> pd.DataFrame:
    """Associe chaque projet au même projet dans le rapport suivant : identifiant, nom exact, nom proche."""
    paires, libres = [], dict(apres["cle_nom"])
    restants = dict(avant["cle_nom"])

    def associer(i, j, methode):
        paires.append((i, j, methode))
        restants.pop(i)
        libres.pop(j)

    ids = {v: j for j, v in apres["id"].items() if v}
    for i in list(restants):
        j = ids.get(avant.at[i, "id"])
        if avant.at[i, "id"] and j in libres:
            associer(i, j, "identifiant")
    for i, nom in list(restants.items()):
        j = next((j for j, autre in libres.items() if autre == nom), None)
        if j is not None:
            associer(i, j, "nom exact")
    for i, nom in list(restants.items()):
        # Deux identifiants officiels différents = deux projets : pas de rapprochement approximatif.
        candidats = {j: n for j, n in libres.items() if not (avant.at[i, "id"] and apres.at[j, "id"])}
        meilleur = process.extractOne(nom, candidats, scorer=fuzz.token_sort_ratio, score_cutoff=SEUIL_NOM)
        if meilleur:
            associer(i, meilleur[2], "nom proche")
    return pd.DataFrame(paires, columns=["i", "j", "methode"])


def main() -> None:
    projets = pd.DataFrame([p for annee in range(2013, 2027)
                            for f in sorted((BRUT / str(annee)).glob("*.csv"))
                            for p in lire_fichier(f, annee)
                            # Page FCO rangée par gov.uk en 2019 ET en 2020 : ce sont les données de 2019.
                            if not (annee == 2020 and "data-2019" in f.name)])
    americains = {f: dates_americaines([*g["debut"], *g["fin"]]) for f, g in projets.groupby("fichier")}
    print("Dates américaines :", sorted(f[:60] for f, oui in americains.items() if oui))
    projets["fin_date"] = pd.to_datetime([lire_date(t, americains[f])
                                          for t, f in zip(projets["fin"], projets["fichier"])])
    # Note de l'autorité ; si elle est absente, celle du responsable (deux colonnes depuis 2022).
    projets["note"] = [lire_note(a) if lire_note(a) != "absente" else lire_note(b)
                       for a, b in zip(projets["note_autorite"], projets["note_ministere"])]
    projets["cle_nom"] = projets["nom"].map(nom_simple)

    par_annee = {}
    for annee, g in projets.groupby("annee"):
        par_annee[int(annee)] = {
            "projets": len(g), "date_fin_lisible": int(g["fin_date"].notna().sum()),
            "avec_identifiant": int((g["id"] != "").sum()),
            "commentaire_planning_50_car": int((g["commentaire_planning"].str.len() >= 50).sum()),
            "notes": dict(Counter(g["note"])),
        }
    paires, transitions = [], {}
    for annee in range(2013, 2026):
        avant, apres = (projets[projets["annee"] == a] for a in (annee, annee + 1))
        p = rapprocher(avant, apres)
        p["jours"] = [(projets.at[j, "fin_date"] - projets.at[i, "fin_date"]).days
                      if pd.notna(projets.at[i, "fin_date"]) and pd.notna(projets.at[j, "fin_date"]) else None
                      for i, j in zip(p["i"], p["j"])]
        p["annee"] = annee
        paires.append(p)
        d = p["jours"].dropna()
        transitions[f"{annee}->{annee + 1}"] = {
            "projets_avant": len(avant), "retrouves": len(p), **{k: int(v) for k, v in Counter(p["methode"]).items()},
            "deux_dates_lisibles": len(d), "recul_6_mois": int((d >= SIX_MOIS).sum()),
            "part_recul_6_mois_pct": round(100 * float((d >= SIX_MOIS).mean()), 1) if len(d) else None,
            "recul_plus_12_mois": int((d > DOUZE_MOIS).sum()), "date_avancee_6_mois": int((d <= -SIX_MOIS).sum()),
        }
    paires = pd.concat(paires, ignore_index=True)

    # Chaînes : un même projet suivi d'année en année
    parent = {i: i for i in projets.index}
    for i, j in zip(paires["i"], paires["j"]):
        parent[j] = parent[i]
    longueurs = Counter(Counter(parent.values()).values())
    d = paires["jours"].dropna()
    resultat = {
        "par_annee": par_annee, "transitions": transitions,
        "total": {
            "lignes": len(projets), "projets_distincts_estimes": len(set(parent.values())),
            "projets_vus_au_moins_3_rapports": sum(n for l, n in longueurs.items() if l >= 3),
            "projets_vus_au_moins_5_rapports": sum(n for l, n in longueurs.items() if l >= 5),
            "observations_avant_apres": len(d), "recul_6_mois": int((d >= SIX_MOIS).sum()),
            "part_recul_6_mois_pct": round(100 * float((d >= SIX_MOIS).mean()), 1),
            "part_recul_plus_12_mois_pct": round(100 * float((d > DOUZE_MOIS).mean()), 1),
        },
    }
    SORTIE.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    for annee, v in par_annee.items():
        print(annee, v)
    for t, v in transitions.items():
        print(t, v)
    print(resultat["total"])


if __name__ == "__main__":
    main()
