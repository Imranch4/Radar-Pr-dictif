"""Étape 11 : crée le classeur de contrôle, à ouvrir dans Excel (y compris Excel en ligne).

    python outils/creer_excel.py

Le classeur contient les dates promises et les totaux de Databricks. Le calcul des retards n'y est pas :
c'est Power Query qui le refait, avec le code de excel/controle.m.
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.table import Table, TableStyleInfo

RACINE = Path(__file__).resolve().parent.parent
SOURCE = Path("C:/Users/Public/projet-clair/promesse.parquet")
SORTIE = RACINE / "excel" / "controle.xlsx"
TEXTE = [
    "Projet Clair : contrôle des retards dans Excel",
    "",
    "But : recalculer les retards avec Power Query, sans Databricks, puis comparer les deux résultats.",
    "Feuille Dates : la date de fin promise pour chaque projet, dans chaque rapport annuel.",
    "Feuille Databricks : les totaux calculés par Databricks.",
    "Feuille créée par Power Query : les deux calculs côte à côte, avec « identique » ou « DIFFERENT ».",
    "",
    "Retard important : la date recule d'au moins 6 mois depuis le rapport précédent. Retard grave : de plus de 12 mois.",
    "Limite : ce contrôle vérifie le calcul des retards. La lecture des dates est contrôlée à part, avec les fichiers officiels.",
    "Source : rapports annuels GMPP, gov.uk, Open Government Licence v3.0.",
    "Projet personnel, sans lien officiel avec Framatome ni avec le gouvernement britannique.",
]


def feuille(classeur: Workbook, nom: str, df: pd.DataFrame, largeurs: list[int]) -> None:
    f = classeur.create_sheet(nom)
    f.append(list(df.columns))
    for ligne in df.itertuples(index=False):
        f.append([None if pd.isna(v) else v for v in ligne])
    for lettre, largeur in zip("ABCDEFG", largeurs):
        f.column_dimensions[lettre].width = largeur
    for i, c in enumerate(df.columns, 1):
        if c == "date_fin":
            for (cellule,) in f.iter_rows(min_row=2, min_col=i, max_col=i):
                cellule.number_format = "dd/mm/yyyy"
    tableau = Table(displayName=nom, ref=f.dimensions)
    tableau.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    f.add_table(tableau)
    f.freeze_panes = "A2"


def main() -> None:
    p = pd.read_parquet(SOURCE)
    totaux = p.groupby("edition", as_index=False).agg(
        projets=("projet_id", "size"), compares=("ecart_mois", "count"), importants=("retard_important", "sum"), graves=("retard_grave", "sum"))
    classeur = Workbook()
    accueil = classeur.active
    accueil.title = "Lisez-moi"
    for t in TEXTE:
        accueil.append([t])
    accueil["A1"].font = Font(bold=True, size=14)
    accueil.column_dimensions["A"].width = 120
    feuille(classeur, "Dates", p[["projet_id", "edition", "date_fin"]], [24, 10, 14])
    feuille(classeur, "Databricks", totaux.astype(int), [10, 10, 11, 12, 10])
    SORTIE.parent.mkdir(exist_ok=True)
    classeur.save(SORTIE)
    print(f"{SORTIE.name} : {len(p)} dates, {len(totaux)} rapports")


if __name__ == "__main__":
    main()
