# Étape 11 : met le code de excel/controle.m dans le classeur, avec le vrai Excel, puis lance le calcul.
#     powershell -ExecutionPolicy Bypass -File outils/remplir_excel.ps1
# À lancer après outils/creer_excel.py. Le programme ouvre sa propre fenêtre Excel, cachée, et la referme.
$ErrorActionPreference = 'Stop'
$racine = Split-Path $PSScriptRoot
$fichier = Join-Path $racine 'excel\controle.xlsx'
$code = Get-Content -Raw -Encoding UTF8 (Join-Path $racine 'excel\controle.m')
$excel = New-Object -ComObject Excel.Application
try {
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $c = $excel.Workbooks.Open($fichier)
    if ($c.Queries.Count -gt 0) { throw 'Le classeur est déjà rempli : relancer outils/creer_excel.py avant.' }
    [void]$c.Queries.Add('Controle', $code)
    $f = $c.Worksheets.Add([Type]::Missing, $c.Worksheets.Item(1))
    $f.Name = 'Controle'
    $f.Range('A1').Value2 = 'Retards calculés par Excel (Power Query) et par Databricks'
    $f.Range('A1').Font.Bold = $true
    $f.Range('A1').Font.Size = 14
    $source = 'OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=Controle;Extended Properties=""'
    $t = $f.ListObjects.Add(0, $source, [Type]::Missing, 1, $f.Range('A3'))
    $t.QueryTable.CommandType = 2
    $t.QueryTable.CommandText = [string[]]@('SELECT * FROM [Controle]')
    [void]$t.QueryTable.Refresh($false)
    $t.Name = 'Controle'
    $t.TableStyle = 'TableStyleMedium2'
    $v = $t.DataBodyRange.Value2
    $n = $t.ListRows.Count
    foreach ($i in 1..$n) { (1..$t.ListColumns.Count | ForEach-Object { $v[$i, $_] }) -join ' ' }
    [void]$f.Activate()
    $c.RemovePersonalInformation = $true
    $c.Save()
    $c.Close($false)
    "$n rapports"
} finally {
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
