# Confere o modelo do .pbix aberto no Power BI Desktop contra a base de outubro (usa o cliente ADOMD do DAX Studio):
# total de vagas, plataformas, indicadores e o tamanho da medida "HTML Painel". Grava a saída da medida em
# previa\painel_do_powerbi.html, para comparar com a prévia gerada fora do Power BI.
$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\DAX Studio\bin"
[System.AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e); $n = ($e.Name -split ',')[0]; $p = Join-Path $bin "$n.dll"; if (Test-Path $p) { [System.Reflection.Assembly]::LoadFrom($p) } else { $null } })
[void][Reflection.Assembly]::LoadFrom((Join-Path $bin "Microsoft.AnalysisServices.AdomdClient.dll"))
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$ws = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$porta = ([System.IO.File]::ReadAllText((Join-Path $ws.FullName "Data\msmdsrv.port.txt"))) -replace '[^0-9]', ''
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$cn.Open()
function Consulta($dax) {
  $cmd = $cn.CreateCommand(); $cmd.CommandText = $dax
  $r = $cmd.ExecuteReader()
  while ($r.Read()) { $linha = @(); for ($i = 0; $i -lt $r.FieldCount; $i++) { $linha += "$($r.GetName($i))=$($r.GetValue($i))" }; $linha -join " | " }
  $r.Close()
}
Consulta 'EVALUATE ROW("vagas", [Total de vagas], "entrada", [% vagas de entrada], "graduacao", [% menciona graduação], "ingles", [% cita inglês], "remoto", [% remoto], "pj", [% PJ (contratação informada)], "mencoes", [Menções de competências])'
Consulta 'EVALUATE SUMMARIZECOLUMNS(dPlataforma[plataforma], "vagas", [Total de vagas])'
$cmd = $cn.CreateCommand(); $cmd.CommandText = 'EVALUATE ROW("h", [HTML Painel])'
$r = $cmd.ExecuteReader(); [void]$r.Read(); $v = [string]$r.GetValue(0); $r.Close()
$utf8 = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllText((Join-Path $base "previa\painel_do_powerbi.html"), "<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0}</style></head><body>$v</body></html>", $utf8)
"HTML Painel: $($v.Length) caracteres (gravado em previa\painel_do_powerbi.html)"
$cn.Close()
