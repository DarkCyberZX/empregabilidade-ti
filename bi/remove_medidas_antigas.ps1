$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
[System.AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e); $n = ($e.Name -split ',')[0]; $p = Join-Path $bin "$n.dll"; if (Test-Path $p) { [System.Reflection.Assembly]::LoadFrom($p) } else { $null } })
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Core.dll")
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Tabular.dll")
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$spec = Get-Content -Raw -Encoding UTF8 (Join-Path $base "medida_painel.json") | ConvertFrom-Json
$ws = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$porta = ([System.IO.File]::ReadAllText((Join-Path $ws.FullName "Data\msmdsrv.port.txt"))) -replace '[^0-9]', ''
$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("localhost:$porta")
$t = $srv.Databases[0].Model.Tables["fVagas"]
$n = 0
foreach ($nome in $spec.remover) { if ($t.Measures.Contains($nome)) { $t.Measures.Remove($t.Measures[$nome]) | Out-Null; $n++ } }
$srv.Databases[0].Model.SaveChanges() | Out-Null
"removidas: $n | medidas HTML restantes: " + (($t.Measures | Where-Object { $_.DisplayFolder -eq "HTML" } | ForEach-Object { $_.Name }) -join ", ")
$srv.Disconnect()
