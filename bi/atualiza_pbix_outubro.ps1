# Atualiza, via TOM, o modelo do .pbix aberto no Power BI Desktop para a coleta de 24/10/2026:
#   1. aponta a consulta de cada tabela para bi/modelo_vagas_ti.xlsx desta pasta (o .pbix antigo apontava para outra pasta);
#   2. atualiza descrições e medidas conforme bi/modelo_powerbi.json (spec_powerbi.py);
#   3. recarrega os dados (o que também recalcula a coluna fVagas[codigo_painel]).
# Depois, rodar carrega_medida_painel.ps1 (medida "HTML Painel") e salvar o arquivo no Power BI (Ctrl+S).
# Uso: powershell -File bi\atualiza_pbix_outubro.ps1 [-SoInspeciona]
param([switch]$SoInspeciona)
$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
[System.AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e); $n = ($e.Name -split ',')[0]; $p = Join-Path $bin "$n.dll"; if (Test-Path $p) { [System.Reflection.Assembly]::LoadFrom($p) } else { $null } })
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Core.dll")
Add-Type -Path (Join-Path $bin "Microsoft.AnalysisServices.Server.Tabular.dll")
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$spec = Get-Content -Raw -Encoding UTF8 (Join-Path $base "modelo_powerbi.json") | ConvertFrom-Json
$ws = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$porta = ([System.IO.File]::ReadAllText((Join-Path $ws.FullName "Data\msmdsrv.port.txt"))) -replace '[^0-9]', ''
$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("localhost:$porta")
if ($srv.Databases.Count -ne 1) { throw "esperava 1 modelo aberto no Power BI, achei $($srv.Databases.Count)" }
$m = $srv.Databases[0].Model
"conectado em localhost:$porta"
foreach ($t in $m.Tables) {
  $linhas = ""
  "tabela $($t.Name): $($t.Columns.Count) colunas, $($t.Measures.Count) medidas, $($t.Partitions.Count) partição(ões)"
  foreach ($p in $t.Partitions) {
    if ($p.Source -is [Microsoft.AnalysisServices.Tabular.MPartitionSource]) {
      $origem = [regex]::Match($p.Source.Expression, 'File\.Contents\("([^"]+)"\)').Groups[1].Value
      "   origem: $origem"
    } else { "   partição do tipo $($p.SourceType)" }
  }
}
"medidas: " + (($m.Tables | ForEach-Object { $_.Measures } | ForEach-Object { $_.Name }) -join " | ")
"colunas calculadas: " + (($m.Tables | ForEach-Object { $t = $_; $_.Columns | Where-Object { $_ -is [Microsoft.AnalysisServices.Tabular.CalculatedColumn] } | ForEach-Object { "$($t.Name)[$($_.Name)]" } }) -join " | ")
"relacionamentos: $($m.Relationships.Count)"
if ($SoInspeciona) { $srv.Disconnect(); return }

# 1. consultas e descrições das tabelas
foreach ($t in $spec.tabelas) {
  if (-not $m.Tables.Contains($t.nome)) { throw "tabela $($t.nome) não existe no modelo aberto" }
  $tab = $m.Tables[$t.nome]
  $tab.Description = $t.descricao
  $fonte = New-Object Microsoft.AnalysisServices.Tabular.MPartitionSource
  $fonte.Expression = $t.m
  $tab.Partitions[0].Source = $fonte
  foreach ($c in $t.colunas) { if (-not $tab.Columns.Contains($c.nome)) { throw "coluna $($t.nome)[$($c.nome)] não existe no modelo aberto" } }
}
"consultas apontadas para $($spec.arquivo)"

# 2. medidas: atualiza as que existem, cria as novas e remove as que saíram da especificação (menos as da pasta HTML)
$fato = $m.Tables["fVagas"]
$nomes = @($spec.medidas | ForEach-Object { $_.nome })
foreach ($x in $spec.medidas) {
  if ($fato.Measures.Contains($x.nome)) { $me = $fato.Measures[$x.nome] }
  else { $me = New-Object Microsoft.AnalysisServices.Tabular.Measure; $me.Name = $x.nome; $fato.Measures.Add($me); "medida nova: $($x.nome)" }
  $me.Expression = $x.dax; $me.FormatString = $x.formato; $me.DisplayFolder = $x.pasta
}
foreach ($me in @($fato.Measures)) {
  if ($me.DisplayFolder -ne "HTML" -and $nomes -notcontains $me.Name) { "medida removida: $($me.Name)"; $fato.Measures.Remove($me) | Out-Null }
}
$m.SaveChanges() | Out-Null
"estrutura salva; recarregando os dados..."

# 3. dados
$m.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
$m.SaveChanges() | Out-Null
"dados recarregados"
$srv.Disconnect()
