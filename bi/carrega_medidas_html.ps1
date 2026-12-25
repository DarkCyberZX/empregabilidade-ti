$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
[System.AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e); $n = ($e.Name -split ',')[0]; $p = Join-Path $bin "$n.dll"; if (Test-Path $p) { [System.Reflection.Assembly]::LoadFrom($p) } else { $null } })
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Core.dll")
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Tabular.dll")
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$spec = Get-Content -Raw -Encoding UTF8 (Join-Path $base "medidas_html.json") | ConvertFrom-Json
$ws = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$porta = ([System.IO.File]::ReadAllText((Join-Path $ws.FullName "Data\msmdsrv.port.txt"))) -replace '[^0-9]', ''
$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("localhost:$porta")
$m = $srv.Databases[0].Model
foreach ($x in $spec.medidas) {
  $t = $m.Tables[$x.tabela]
  if ($t.Measures.Contains($x.nome)) { $me = $t.Measures[$x.nome]; $acao = "atualizada" }
  else { $me = New-Object Microsoft.AnalysisServices.Tabular.Measure; $me.Name = $x.nome; $t.Measures.Add($me); $acao = "criada" }
  $me.Expression = $x.dax; $me.DisplayFolder = $x.pasta
  "$acao : $($x.nome)"
}
$m.SaveChanges() | Out-Null
"salvo"
$srv.Disconnect()
