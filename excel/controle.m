// Projet Clair : recalcule les retards sans Databricks, puis compare les deux résultats.
let
    Dates = Table.TransformColumnTypes(
        Excel.CurrentWorkbook(){[Name = "Dates"]}[Content],
        {{"projet_id", type text}, {"edition", Int64.Type}, {"date_fin", type date}}),
    Databricks = Table.TransformColumnTypes(
        Excel.CurrentWorkbook(){[Name = "Databricks"]}[Content],
        {{"edition", Int64.Type}, {"projets", Int64.Type}, {"compares", Int64.Type}, {"importants", Int64.Type}, {"graves", Int64.Type}}),

    // 1. Pour chaque projet, retrouver la date promise dans le rapport d'avant
    AnneeAvant = Table.AddColumn(Dates, "edition_avant", each [edition] - 1, Int64.Type),
    Jointure = Table.NestedJoin(AnneeAvant, {"projet_id", "edition_avant"}, Dates, {"projet_id", "edition"}, "avant", JoinKind.LeftOuter),
    AvecAvant = Table.ExpandTableColumn(Jointure, "avant", {"date_fin"}, {"date_avant"}),

    // 2. Appliquer les règles : important = au moins 6 mois de recul, grave = plus de 12 mois
    Compare = Table.AddColumn(AvecAvant, "compare", each if [date_fin] <> null and [date_avant] <> null then 1 else 0, Int64.Type),
    Important = Table.AddColumn(Compare, "important", each if [compare] = 1 and [date_fin] >= Date.AddMonths([date_avant], 6) then 1 else 0, Int64.Type),
    Grave = Table.AddColumn(Important, "grave", each if [compare] = 1 and [date_fin] > Date.AddMonths([date_avant], 12) then 1 else 0, Int64.Type),

    // 3. Compter par rapport annuel
    Total = Table.Group(Grave, {"edition"}, {
        {"projets_excel", each Table.RowCount(_), Int64.Type},
        {"compares_excel", each List.Sum([compare]), Int64.Type},
        {"importants_excel", each List.Sum([important]), Int64.Type},
        {"graves_excel", each List.Sum([grave]), Int64.Type}}),

    // 4. Mettre les chiffres de Databricks à côté et dire s'ils sont identiques
    Cote = Table.NestedJoin(Total, {"edition"}, Databricks, {"edition"}, "db", JoinKind.FullOuter),
    Deux = Table.ExpandTableColumn(Cote, "db", {"projets", "compares", "importants", "graves"},
        {"projets_databricks", "compares_databricks", "importants_databricks", "graves_databricks"}),
    Resultat = Table.AddColumn(Deux, "resultat", each
        if [projets_excel] = [projets_databricks] and [compares_excel] = [compares_databricks]
            and [importants_excel] = [importants_databricks] and [graves_excel] = [graves_databricks]
        then "identique" else "DIFFERENT", type text),
    Ordre = Table.ReorderColumns(Resultat, {"edition", "projets_excel", "projets_databricks", "compares_excel", "compares_databricks",
        "importants_excel", "importants_databricks", "graves_excel", "graves_databricks", "resultat"}),
    Fin = Table.Sort(Ordre, {{"edition", Order.Ascending}})
in
    Fin
