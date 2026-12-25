$ErrorActionPreference = "Stop"
$bin = "C:\Program Files\DAX Studio\bin"
[System.AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e); $n = ($e.Name -split ',')[0]; $p = Join-Path $bin "$n.dll"; if (Test-Path $p) { [System.Reflection.Assembly]::LoadFrom($p) } else { $null } })
[void][Reflection.Assembly]::LoadFrom((Join-Path $bin "Microsoft.AnalysisServices.AdomdClient.dll"))
$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$ws = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$porta = ([System.IO.File]::ReadAllText((Join-Path $ws.FullName "Data\msmdsrv.port.txt"))) -replace '[^0-9]', ''
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$cn.Open()
$utf8 = New-Object System.Text.UTF8Encoding $false
function Salva($nome, $dax) {
  try {
    $cmd = $cn.CreateCommand(); $cmd.CommandText = $dax
    $r = $cmd.ExecuteReader(); [void]$r.Read(); $v = [string]$r.GetValue(0); $r.Close()
    [System.IO.File]::WriteAllText((Join-Path $base "previa\$nome.html"), $v, $utf8)
    "ok   $nome : $($v.Length) caracteres"
  } catch { "ERRO $nome : $($_.Exception.Message)" }
}
Salva "00" 'EVALUATE ROW("h", [HTML Cabeçalho])'
Salva "01" 'EVALUATE ROW("h", [HTML KPIs])'
Salva "02" 'EVALUATE ROW("h", [HTML Competências Técnicas])'
Salva "03" 'EVALUATE ROW("h", [HTML Competências Comportamentais])'
Salva "04" 'EVALUATE ROW("h", [HTML Perfil das Vagas])'
Salva "05" 'EVALUATE ROW("h", [HTML Localização])'
Salva "06" 'EVALUATE ROW("h", [HTML Formação e Idioma])'
Salva "07" 'EVALUATE ROW("h", [HTML Competências por Nível])'
Salva "08" 'EVALUATE ROW("h", [HTML Notas])'
Salva "junior_kpis" 'EVALUATE CALCULATETABLE(ROW("h", [HTML KPIs]), dNivel[nivel] = "Júnior")'
Salva "junior_cabecalho" 'EVALUATE CALCULATETABLE(ROW("h", [HTML Cabeçalho]), dNivel[nivel] = "Júnior", dLocal[regiao] = "Nordeste")'
Salva "python_matriz" 'EVALUATE CALCULATETABLE(ROW("h", [HTML Competências por Nível]), dPlataforma[plataforma] = "Gupy")'
$cn.Close()
