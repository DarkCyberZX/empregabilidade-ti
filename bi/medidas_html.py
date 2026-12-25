"""
Medidas DAX que geram o HTML do painel (para o visual HTML Content do Power BI). Cada medida é um card
independente, com o próprio <style>, e responde aos filtros do painel. Identidade visual própria: cabeçalho em
gradiente índigo, cards brancos, índigo para competências técnicas e âmbar para comportamentais.

Uso: python bi/medidas_html.py   (grava bi/medidas_html.json para o carrega_medidas_html.ps1)
"""
import json
from pathlib import Path

AQUI = Path(__file__).parent

BASE_CSS = ("*{box-sizing:border-box}"
            ".card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
            "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:hidden}"
            ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0}"
            ".sub{font-size:10.5px;color:#64748b;margin:2px 0 10px}")


def css(extra: str) -> str:
    return "<style>" + BASE_CSS + extra + "</style>"


MEDIDAS = {}

# ------------------------------------------------------------------------------------------------ cabeçalho
MEDIDAS["HTML Cabeçalho"] = r'''
VAR _Chip = "<span class='hd-chip'>"
VAR _F =
    IF ( ISFILTERED ( dPlataforma[plataforma] ), _Chip & "Plataforma: " & CONCATENATEX ( VALUES ( dPlataforma[plataforma] ), dPlataforma[plataforma], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dLocal[regiao] ), _Chip & "Região: " & CONCATENATEX ( VALUES ( dLocal[regiao] ), dLocal[regiao], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dLocal[uf] ), _Chip & "UF: " & CONCATENATEX ( VALUES ( dLocal[uf] ), dLocal[uf], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dNivel[nivel] ), _Chip & "Nível: " & CONCATENATEX ( VALUES ( dNivel[nivel] ), dNivel[nivel], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dModelo[modelo_trabalho] ), _Chip & "Modelo: " & CONCATENATEX ( VALUES ( dModelo[modelo_trabalho] ), dModelo[modelo_trabalho], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dVinculo[vinculo] ), _Chip & "Contratação: " & CONCATENATEX ( VALUES ( dVinculo[vinculo] ), dVinculo[vinculo], ", " ) & "</span>" )
        & IF ( ISFILTERED ( dCompetencia[competencia] ), _Chip & "Competência: " & CONCATENATEX ( VALUES ( dCompetencia[competencia] ), dCompetencia[competencia], ", " ) & "</span>" )
VAR _Filtros = IF ( _F = "", "<span class='hd-chip hd-all'>Todas as vagas</span>", _F )
RETURN
    "<style>*{box-sizing:border-box}.hd{font-family:Segoe UI,Arial,sans-serif;height:100%;min-height:84px;"
        & "background:linear-gradient(115deg,#1e1b4b 0%,#312e81 48%,#4f46e5 100%);border-radius:12px;"
        & "border-left:6px solid #f59e0b;padding:12px 18px;display:flex;align-items:center;gap:18px;color:#fff;"
        & "box-shadow:0 8px 22px rgba(30,27,75,.25);overflow:hidden}"
        & ".hd-t{display:flex;flex-direction:column;gap:3px;min-width:0}"
        & ".hd-k{font-size:10px;font-weight:800;letter-spacing:1.2px;color:#fde68a;text-transform:uppercase}"
        & ".hd-h{font-size:22px;font-weight:900;letter-spacing:.3px;line-height:1.1}"
        & ".hd-s{font-size:11px;color:#c7d2fe}"
        & ".hd-f{margin-left:auto;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px;max-width:55%}"
        & ".hd-chip{font-size:10px;font-weight:700;padding:3px 9px;border-radius:999px;background:rgba(255,255,255,.14);"
        & "border:1px solid rgba(255,255,255,.25);white-space:nowrap}.hd-all{background:#f59e0b;border-color:#f59e0b;color:#1e1b4b}</style>"
        & "<div class='hd'><div class='hd-t'><span class='hd-k'>TCC · Bacharelado em Sistemas de Informação · IFAL</span>"
        & "<span class='hd-h'>EMPREGABILIDADE EM TI</span>"
        & "<span class='hd-s'>Competências exigidas nas vagas de TI no Brasil · Gupy, Sólides e InfoJobs · coleta em 27 e 28/09/2026</span></div>"
        & "<div class='hd-f'>" & _Filtros & "</div></div>"
'''

# ------------------------------------------------------------------------------------------------ KPIs
MEDIDAS["HTML KPIs"] = r'''
VAR _Total = [Total de vagas]
VAR _Card = "<div class='kp-c'><span class='kp-l'>"
RETURN
    IF (
        ISBLANK ( _Total ),
        "<div style='font-family:Segoe UI,Arial;padding:16px;color:#64748b'>Nenhuma vaga para os filtros selecionados.</div>",
        "<style>*{box-sizing:border-box}.kp{font-family:Segoe UI,Arial,sans-serif;display:grid;grid-template-columns:repeat(6,1fr);gap:10px;height:100%}"
            & ".kp-c{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:10px 12px;box-shadow:0 6px 18px rgba(15,23,42,.06);"
            & "display:flex;flex-direction:column;justify-content:center;gap:2px;border-top:4px solid #4f46e5;min-width:0}"
            & ".kp-c.am{border-top-color:#f59e0b}.kp-l{font-size:9.5px;font-weight:800;letter-spacing:.5px;color:#64748b;text-transform:uppercase}"
            & ".kp-c b{font-size:24px;font-weight:900;color:#1e1b4b;line-height:1.1}.kp-c small{font-size:9.5px;color:#64748b}</style>"
            & "<div class='kp'>"
            & _Card & "Vagas de TI</span><b>" & FORMAT ( _Total, "#,0", "pt-BR" ) & "</b><small>únicas, nas 3 plataformas</small></div>"
            & _Card & "Vagas de entrada</span><b>" & FORMAT ( COALESCE ( [% vagas de entrada], 0 ), "0.0%", "pt-BR" ) & "</b><small>estágio, trainee e júnior</small></div>"
            & "<div class='kp-c am'><span class='kp-l'>Entrada que menciona experiência</span><b>" & FORMAT ( COALESCE ( [% entrada que pede experiência], 0 ), "0.0%", "pt-BR" ) & "</b><small>das vagas de entrada</small></div>"
            & _Card & "Mencionam graduação</span><b>" & FORMAT ( COALESCE ( [% menciona graduação], 0 ), "0.0%", "pt-BR" ) & "</b><small>diploma concluído: " & FORMAT ( COALESCE ( [% exige diploma concluído], 0 ), "0.0%", "pt-BR" ) & "</small></div>"
            & _Card & "Citam inglês</span><b>" & FORMAT ( COALESCE ( [% cita inglês], 0 ), "0.0%", "pt-BR" ) & "</b><small>menção, obrigatória ou desejável</small></div>"
            & "<div class='kp-c am'><span class='kp-l'>Trabalho remoto</span><b>" & FORMAT ( COALESCE ( [% remoto], 0 ), "0.0%", "pt-BR" ) & "</b><small>PJ: " & FORMAT ( COALESCE ( [% PJ (contratação informada)], 0 ), "0.0%", "pt-BR" ) & " das com contratação informada</small></div>"
            & "</div>"
    )
'''


def barras(nome: str, tipo: str, titulo: str, n: int, cor: str, cor2: str) -> str:
    return r'''
VAR _Base = CALCULATETABLE ( VALUES ( dCompetencia[competencia] ), dCompetencia[tipo] = "%(tipo)s" )
VAR _T = ADDCOLUMNS ( _Base, "@v", [Vagas que citam a competência], "@p", [%% das vagas que citam a competência] )
VAR _Top = TOPN ( %(n)d, FILTER ( _T, [@v] > 0 ), [@v], DESC, dCompetencia[competencia], ASC )
VAR _Max = MAXX ( _Top, [@p] )
VAR _Linhas =
    CONCATENATEX (
        _Top,
        "<div class='cb-r'><span class='cb-l'>" & dCompetencia[competencia] & "</span><div class='cb-t'><div class='cb-b' style='width:"
            & FORMAT ( DIVIDE ( [@p], _Max ) * 100, "0.0", "en-US" ) & "%%'></div></div><span class='cb-v'>"
            & FORMAT ( [@p], "0.0%%", "pt-BR" ) & "</span></div>",
        "",
        [@v], DESC, dCompetencia[competencia], ASC
    )
RETURN
    "%(css)s<div class='card'><p class='ttl'>%(titulo)s</p><p class='sub'>%% das vagas que citam a competência · "
        & FORMAT ( [Total de vagas], "#,0", "pt-BR" ) & " vagas no filtro</p>"
        & IF ( ISBLANK ( _Linhas ), "<p class='sub'>Nenhuma competência para os filtros selecionados.</p>", _Linhas ) & "</div>"
''' % {"tipo": tipo, "n": n, "titulo": titulo,
       "css": css(".cb-r{display:grid;grid-template-columns:150px 1fr 46px;align-items:center;gap:8px;margin:5px 0}"
                  ".cb-l{font-size:11px;font-weight:600;color:#334155;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
                  ".cb-t{height:12px;background:#eef2ff;border-radius:999px;overflow:hidden}"
                  f".cb-b{{height:100%;border-radius:999px;background:linear-gradient(90deg,{cor2},{cor})}}"
                  ".cb-v{font-size:11px;font-weight:800;color:#1e1b4b;text-align:right}")}


MEDIDAS["HTML Competências Técnicas"] = barras("tec", "Técnica", "Competências técnicas mais citadas (top 15)", 15,
                                               "#4f46e5", "#818cf8")
MEDIDAS["HTML Competências Comportamentais"] = barras("comp", "Comportamental", "Competências comportamentais", 11,
                                                      "#d97706", "#fbbf24")

# ------------------------------------------------------------------------------------------------ perfil
MEDIDAS["HTML Perfil das Vagas"] = r'''
VAR _T = [Total de vagas]
VAR _N = ADDCOLUMNS ( SUMMARIZE ( dNivel, dNivel[nivel], dNivel[ordem] ), "@v", [Total de vagas] )
VAR _MaxN = MAXX ( _N, [@v] )
VAR _Niveis =
    CONCATENATEX (
        FILTER ( _N, [@v] > 0 ),
        "<div class='pf-r'><span class='pf-l'>" & dNivel[nivel] & "</span><div class='pf-t'><div class='pf-b' style='width:"
            & FORMAT ( DIVIDE ( [@v], _MaxN ) * 100, "0.0", "en-US" ) & "%'></div></div><span class='pf-v'>"
            & FORMAT ( [@v], "#,0", "pt-BR" ) & " · " & FORMAT ( DIVIDE ( [@v], _T ), "0.0%", "pt-BR" ) & "</span></div>",
        "", dNivel[ordem], ASC
    )
VAR _M = ADDCOLUMNS ( SUMMARIZE ( dModelo, dModelo[modelo_trabalho], dModelo[sk_modelo_trabalho] ), "@v", [Total de vagas] )
VAR _Cor = "Presencial|#4338ca|Híbrido|#818cf8|Remoto|#f59e0b"
VAR _Barra =
    CONCATENATEX (
        FILTER ( _M, [@v] > 0 ),
        "<div style='width:" & FORMAT ( DIVIDE ( [@v], _T ) * 100, "0.00", "en-US" ) & "%;background:"
            & SWITCH ( dModelo[modelo_trabalho], "Presencial", "#4338ca", "Híbrido", "#818cf8", "Remoto", "#f59e0b", "#cbd5e1" ) & "'></div>",
        "", dModelo[sk_modelo_trabalho], ASC
    )
VAR _Legenda =
    CONCATENATEX (
        FILTER ( _M, [@v] > 0 ),
        "<span class='pf-lg'><i style='background:"
            & SWITCH ( dModelo[modelo_trabalho], "Presencial", "#4338ca", "Híbrido", "#818cf8", "Remoto", "#f59e0b", "#cbd5e1" ) & "'></i>"
            & dModelo[modelo_trabalho] & " <b>" & FORMAT ( DIVIDE ( [@v], _T ), "0.0%", "pt-BR" ) & "</b></span>",
        "", dModelo[sk_modelo_trabalho], ASC
    )
VAR _Inf = CALCULATE ( [Total de vagas], dVinculo[informado] = "Sim" )
VAR _V = ADDCOLUMNS ( CALCULATETABLE ( VALUES ( dVinculo[vinculo] ), dVinculo[informado] = "Sim" ), "@v", [Total de vagas] )
VAR _MaxV = MAXX ( _V, [@v] )
VAR _Vinculos =
    CONCATENATEX (
        TOPN ( 6, FILTER ( _V, [@v] > 0 ), [@v], DESC ),
        "<div class='pf-r'><span class='pf-l'>" & dVinculo[vinculo] & "</span><div class='pf-t'><div class='pf-b am' style='width:"
            & FORMAT ( DIVIDE ( [@v], _MaxV ) * 100, "0.0", "en-US" ) & "%'></div></div><span class='pf-v'>"
            & FORMAT ( DIVIDE ( [@v], _Inf ), "0.0%", "pt-BR" ) & "</span></div>",
        "", [@v], DESC
    )
VAR _NaoInf = COALESCE ( CALCULATE ( [Total de vagas], dVinculo[informado] = "Não" ), 0 )
RETURN
    "<style>*{box-sizing:border-box}.card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
        & "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:hidden}"
        & ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0}"
        & ".sub{font-size:10.5px;color:#64748b;margin:2px 0 8px}.pf-g{display:grid;grid-template-columns:1fr 1fr;gap:18px}"
        & ".pf-h{font-size:10.5px;font-weight:800;color:#4338ca;text-transform:uppercase;letter-spacing:.4px;margin:8px 0 4px}"
        & ".pf-r{display:grid;grid-template-columns:118px 1fr 92px;align-items:center;gap:8px;margin:4px 0}"
        & ".pf-l{font-size:11px;font-weight:600;color:#334155;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
        & ".pf-t{height:11px;background:#eef2ff;border-radius:999px;overflow:hidden}.pf-b{height:100%;border-radius:999px;background:linear-gradient(90deg,#818cf8,#4f46e5)}"
        & ".pf-b.am{background:linear-gradient(90deg,#fbbf24,#d97706)}.pf-v{font-size:10.5px;font-weight:800;color:#1e1b4b;text-align:right;white-space:nowrap}"
        & ".pf-st{display:flex;height:22px;border-radius:8px;overflow:hidden;margin:6px 0 6px}.pf-lg{font-size:10.5px;color:#334155;margin-right:12px;white-space:nowrap}"
        & ".pf-lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px}.pf-n{font-size:9.5px;color:#64748b;margin-top:4px}</style>"
        & "<div class='card'><p class='ttl'>Perfil das vagas</p><p class='sub'>" & FORMAT ( _T, "#,0", "pt-BR" ) & " vagas no filtro</p>"
        & "<div class='pf-g'><div><div class='pf-h'>Nível de senioridade</div>" & _Niveis & "</div>"
        & "<div><div class='pf-h'>Modelo de trabalho</div><div class='pf-st'>" & _Barra & "</div>" & _Legenda
        & "<div class='pf-h' style='margin-top:14px'>Forma de contratação</div>" & _Vinculos
        & "<div class='pf-n'>% sobre as vagas com contratação informada. Sem informação: "
        & FORMAT ( _NaoInf, "#,0", "pt-BR" ) & " vagas (a InfoJobs informa só a jornada).</div></div></div></div>"
'''

# ------------------------------------------------------------------------------------------------ localização
MEDIDAS["HTML Localização"] = r'''
VAR _T = [Total de vagas]
VAR _R = ADDCOLUMNS ( VALUES ( dLocal[regiao] ), "@v", [Total de vagas] )
VAR _MaxR = MAXX ( _R, [@v] )
VAR _Regioes =
    CONCATENATEX (
        FILTER ( _R, [@v] > 0 ),
        "<div class='lc-r'><span class='lc-l'>" & dLocal[regiao] & "</span><div class='lc-t'><div class='lc-b' style='width:"
            & FORMAT ( DIVIDE ( [@v], _MaxR ) * 100, "0.0", "en-US" ) & "%'></div></div><span class='lc-v'>"
            & FORMAT ( DIVIDE ( [@v], _T ), "0.0%", "pt-BR" ) & "</span></div>",
        "", [@v], DESC
    )
VAR _U = ADDCOLUMNS ( FILTER ( VALUES ( dLocal[uf] ), dLocal[uf] <> "Sem UF" ), "@v", [Total de vagas], "@e", CALCULATE ( MAX ( dLocal[estado] ) ) )
VAR _TopU = TOPN ( 10, FILTER ( _U, [@v] > 0 ), [@v], DESC, dLocal[uf], ASC )
VAR _MaxU = MAXX ( _TopU, [@v] )
VAR _Ufs =
    CONCATENATEX (
        _TopU,
        "<div class='lc-r'><span class='lc-l'><b class='lc-uf'>" & dLocal[uf] & "</b>" & [@e] & "</span><div class='lc-t'><div class='lc-b am' style='width:"
            & FORMAT ( DIVIDE ( [@v], _MaxU ) * 100, "0.0", "en-US" ) & "%'></div></div><span class='lc-v'>"
            & FORMAT ( [@v], "#,0", "pt-BR" ) & "</span></div>",
        "", [@v], DESC, dLocal[uf], ASC
    )
RETURN
    "<style>*{box-sizing:border-box}.card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
        & "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:hidden}"
        & ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0}"
        & ".sub{font-size:10.5px;color:#64748b;margin:2px 0 8px}.lc-g{display:grid;grid-template-columns:1fr 1.15fr;gap:18px}"
        & ".lc-h{font-size:10.5px;font-weight:800;color:#4338ca;text-transform:uppercase;letter-spacing:.4px;margin:8px 0 4px}"
        & ".lc-r{display:grid;grid-template-columns:132px 1fr 52px;align-items:center;gap:8px;margin:4px 0}"
        & ".lc-l{font-size:11px;font-weight:600;color:#334155;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
        & ".lc-uf{display:inline-block;width:24px;color:#4338ca}.lc-t{height:11px;background:#eef2ff;border-radius:999px;overflow:hidden}"
        & ".lc-b{height:100%;border-radius:999px;background:linear-gradient(90deg,#818cf8,#4f46e5)}.lc-b.am{background:linear-gradient(90deg,#fbbf24,#d97706)}"
        & ".lc-v{font-size:10.5px;font-weight:800;color:#1e1b4b;text-align:right}.lc-n{font-size:9.5px;color:#64748b;margin-top:6px}</style>"
        & "<div class='card'><p class='ttl'>Onde estão as vagas</p><p class='sub'>" & FORMAT ( _T, "#,0", "pt-BR" ) & " vagas no filtro</p>"
        & "<div class='lc-g'><div><div class='lc-h'>Por região</div>" & _Regioes & "</div>"
        & "<div><div class='lc-h'>Estados com mais vagas</div>" & _Ufs & "</div></div>"
        & "<div class='lc-n'>Vagas remotas anunciadas sem estado aparecem como Remoto / sem UF.</div></div>"
'''

# ------------------------------------------------------------------------------------------------ formação e idioma
MEDIDAS["HTML Formação e Idioma"] = r'''
VAR _Linha = "<div class='fi-r'><span class='fi-l'>"
VAR _Itens =
    DATATABLE (
        "ordem", INTEGER, "rotulo", STRING,
        { { 1, "Mencionam graduação ou ensino superior" }, { 2, "Exigem diploma concluído" }, { 3, "Aceitam graduação em andamento" },
          { 4, "Citam inglês" }, { 5, "Vagas de entrada que pedem experiência" } }
    )
VAR _Val =
    ADDCOLUMNS (
        _Itens,
        "@p", SWITCH ( [ordem], 1, [% menciona graduação], 2, [% exige diploma concluído], 3, [% aceita cursando], 4, [% cita inglês], 5, [% entrada que pede experiência] )
    )
VAR _Linhas =
    CONCATENATEX (
        _Val,
        _Linha & [rotulo] & "</span><div class='fi-t'><div class='fi-b" & IF ( [ordem] = 5, " am", "" ) & "' style='width:"
            & FORMAT ( COALESCE ( [@p], 0 ) * 100, "0.0", "en-US" ) & "%'></div></div><span class='fi-v'>"
            & FORMAT ( COALESCE ( [@p], 0 ), "0.0%", "pt-BR" ) & "</span></div>",
        "", [ordem], ASC
    )
RETURN
    "<style>*{box-sizing:border-box}.card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
        & "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:hidden}"
        & ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0}"
        & ".sub{font-size:10.5px;color:#64748b;margin:2px 0 10px}"
        & ".fi-r{display:grid;grid-template-columns:210px 1fr 50px;align-items:center;gap:10px;margin:8px 0}"
        & ".fi-l{font-size:11px;font-weight:600;color:#334155}.fi-t{height:12px;background:#eef2ff;border-radius:999px;overflow:hidden}"
        & ".fi-b{height:100%;border-radius:999px;background:linear-gradient(90deg,#818cf8,#4f46e5)}.fi-b.am{background:linear-gradient(90deg,#fbbf24,#d97706)}"
        & ".fi-v{font-size:11px;font-weight:800;color:#1e1b4b;text-align:right}.fi-n{font-size:9.5px;color:#64748b;margin-top:8px}</style>"
        & "<div class='card'><p class='ttl'>Formação, idioma e experiência</p><p class='sub'>% das vagas no filtro · "
        & FORMAT ( [Total de vagas], "#,0", "pt-BR" ) & " vagas</p>" & _Linhas
        & "<div class='fi-n'>A extração identifica a menção no anúncio, sem distinguir o que é obrigatório do que é desejável.</div></div>"
'''

# ------------------------------------------------------------------------------------------------ matriz competência x nível
MEDIDAS["HTML Competências por Nível"] = r'''
VAR _Base = CALCULATETABLE ( VALUES ( dCompetencia[competencia] ), dCompetencia[tipo] = "Técnica" )
VAR _Top =
    TOPN ( 12, FILTER ( ADDCOLUMNS ( _Base, "@v", [Vagas que citam a competência] ), [@v] > 0 ), [@v], DESC, dCompetencia[competencia], ASC )
VAR _Comp = SELECTCOLUMNS ( _Top, "@comp", dCompetencia[competencia], "@ov", [@v] )
VAR _Niv =
    DATATABLE (
        "@nivel", STRING, "@ord", INTEGER, "@rot", STRING,
        { { "Estágio", 1, "Estágio" }, { "Júnior", 2, "Júnior" }, { "Pleno", 3, "Pleno" }, { "Sênior", 4, "Sênior" }, { "Especialista/Liderança", 5, "Especialista" } }
    )
VAR _Cel =
    ADDCOLUMNS (
        CROSSJOIN ( _Comp, _Niv ),
        "@p", CALCULATE ( [% das vagas que citam a competência], TREATAS ( { [@comp] }, dCompetencia[competencia] ), TREATAS ( { [@nivel] }, dNivel[nivel] ) )
    )
VAR _Max = MAXX ( _Cel, [@p] )
VAR _Cab = CONCATENATEX ( _Niv, "<th>" & [@rot] & "</th>", "", [@ord], ASC )
VAR _Linhas =
    CONCATENATEX (
        _Comp,
        VAR _c = [@comp]
        RETURN
            "<tr><td class='mx-c'>" & _c & "</td>"
                & CONCATENATEX (
                    FILTER ( _Cel, [@comp] = _c ),
                    VAR _a = 0.06 + 0.88 * DIVIDE ( COALESCE ( [@p], 0 ), _Max )
                    RETURN
                        "<td style='background:rgba(79,70,229," & FORMAT ( _a, "0.00", "en-US" ) & ");color:"
                            & IF ( _a > 0.5, "#fff", "#1e1b4b" ) & "'>" & FORMAT ( COALESCE ( [@p], 0 ), "0.0%", "pt-BR" ) & "</td>",
                    "", [@ord], ASC
                ) & "</tr>",
        "", [@ov], DESC, [@comp], ASC
    )
VAR _Media =
    CONCATENATEX (
        _Niv,
        "<td class='mx-m'>" & FORMAT ( COALESCE ( CALCULATE ( [Média de competências técnicas por vaga], TREATAS ( { [@nivel] }, dNivel[nivel] ) ), 0 ), "0.0", "pt-BR" ) & "</td>",
        "", [@ord], ASC
    )
RETURN
    "<style>*{box-sizing:border-box}.card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
        & "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:auto}"
        & ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0}"
        & ".sub{font-size:10.5px;color:#64748b;margin:2px 0 10px}table{border-collapse:separate;border-spacing:3px;width:100%}"
        & "th{font-size:10px;font-weight:800;color:#4338ca;text-transform:uppercase;padding:4px 2px}"
        & "td{font-size:11px;font-weight:700;text-align:center;padding:6px 4px;border-radius:6px}"
        & "td.mx-c{text-align:left;font-weight:600;color:#334155;background:#f8fafc;white-space:nowrap}"
        & "td.mx-m{background:#fef3c7;color:#92400e}td.mx-mr{text-align:left;background:#fef3c7;color:#92400e;font-weight:700}</style>"
        & "<div class='card'><p class='ttl'>Competências técnicas por nível de senioridade</p>"
        & "<p class='sub'>% das vagas de cada nível que citam a competência · as 12 técnicas mais citadas no filtro</p>"
        & "<table><tr><th></th>" & _Cab & "</tr>" & _Linhas
        & "<tr><td class='mx-mr'>Média de técnicas por vaga</td>" & _Media & "</tr></table></div>"
'''

# ------------------------------------------------------------------------------------------------ notas
MEDIDAS["HTML Notas"] = r'''
"<style>*{box-sizing:border-box}.card{font-family:Segoe UI,Arial,sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:12px;"
    & "padding:14px 16px;box-shadow:0 6px 18px rgba(15,23,42,.06);color:#0f172a;height:100%;overflow:auto}"
    & ".ttl{font-size:12px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:#1e1b4b;margin:0 0 8px}"
    & "ul{margin:0;padding-left:16px}li{font-size:10.5px;color:#334155;margin:4px 0;line-height:1.35}b{color:#1e1b4b}</style>"
    & "<div class='card'><p class='ttl'>Sobre os dados</p><ul>"
    & "<li><b>Fontes:</b> catálogos públicos completos da Gupy, da Sólides e da InfoJobs, coletados em 27 e 28 de setembro de 2026 (280.868 anúncios).</li>"
    & "<li><b>Vagas de TI:</b> identificadas pelo título e, nos títulos ambíguos, pelas tecnologias citadas na descrição; repetições entre plataformas foram removidas.</li>"
    & "<li><b>Competências:</b> dicionário de 82 competências (71 técnicas e 11 comportamentais), contadas uma vez por vaga.</li>"
    & "<li><b>Validação:</b> leitura de amostras sorteadas das vagas e das competências encontradas.</li>"
    & "<li><b>Limites:</b> retrato de dois dias; a menção a um requisito não distingue o obrigatório do desejável; a InfoJobs não informa o regime de contratação.</li>"
    & "</ul></div>"
'''

spec = {"medidas": [{"tabela": "fVagas", "nome": n, "dax": d.strip(), "formato": "", "pasta": "HTML"}
                    for n, d in MEDIDAS.items()]}
(AQUI / "medidas_html.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"bi/medidas_html.json: {len(MEDIDAS)} medidas -> " + ", ".join(MEDIDAS))
