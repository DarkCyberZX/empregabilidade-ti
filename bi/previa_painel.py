"""
Prévia do painel fora do Power BI e capturas para o texto do TCC.

Monta, a partir de bi/modelo_vagas_ti.xlsx, o mesmo HTML que a medida DAX "HTML Painel" entrega ao visual HTML Content
(estilo, dados compactados e o código de painel.js), grava bi/previa/previa_painel.html e fotografa o painel inteiro e
cada bloco com o Chrome (Playwright), em texto/painel/.

Uso: python bi/previa_painel.py
"""
import json
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).parent
FOTOS = AQUI.parent / "texto" / "painel"
B36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def js(txt) -> str:
    return str(txt).replace("\\", "\\\\").replace("'", "\\'")


def monta_html() -> str:
    m = pd.read_excel(AQUI / "modelo_vagas_ti.xlsx", sheet_name=None)
    f, d_loc = m["fVagas"], m["dLocal"]
    # o estilo e o código são os mesmos que medida_painel.py coloca dentro da medida DAX
    import importlib.util
    spec = importlib.util.spec_from_file_location("medida_painel", AQUI / "medida_painel.py")
    medida = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(medida)
    css, codigo = medida.CSS, medida.JS

    d_plat = ",".join(f"[{r.sk_plataforma},'{js(r.plataforma)}']" for r in m["dPlataforma"].itertuples())
    d_niv = ",".join(f"[{r.sk_nivel},'{js(r.nivel)}',{1 if r.vaga_de_entrada == 'Sim' else 0}]" for r in m["dNivel"].itertuples())
    d_mod = ",".join(f"[{r.sk_modelo_trabalho},'{js(r.modelo_trabalho)}']" for r in m["dModelo"].itertuples())
    d_vin = ",".join(f"[{r.sk_vinculo},'{js(r.vinculo)}',{1 if r.informado == 'Sim' else 0}]" for r in m["dVinculo"].itertuples())
    ufs = d_loc[["uf", "regiao"]].drop_duplicates().sort_values("uf")
    d_uf = ",".join(f"'{'--' if r.uf == 'Sem UF' else r.uf}':'{js(r.regiao)}'" for r in ufs.itertuples())
    d_comp = ",".join(f"[{r.sk_competencia},'{js(r.competencia)}','{'T' if r.tipo == 'Técnica' else 'C'}']"
                      for r in m["dCompetencia"].itertuples())
    uf_do_local = dict(zip(d_loc["sk_local"], d_loc["uf"]))
    comps = m["fVagaCompetencia"].sort_values("sk_competencia").groupby("id_vaga")["sk_competencia"].apply(
        lambda s: "".join(B36[k // 36] + B36[k % 36] for k in s)).to_dict()
    linhas = []
    for r in f.itertuples():
        uf = uf_do_local[r.sk_local]
        marcas = (r.menciona_graduacao + 2 * r.exige_diploma_concluido + 4 * r.aceita_cursando + 8 * r.cita_ingles
                  + 16 * r.pede_experiencia)
        linhas.append(B36[r.sk_plataforma] + ("--" if uf == "Sem UF" else uf) + B36[r.sk_nivel] + B36[r.sk_modelo_trabalho]
                      + B36[r.sk_vinculo] + B36[marcas] + comps.get(r.id_vaga, ""))
    dados = (f"var D={{p:[{d_plat}],n:[{d_niv}],m:[{d_mod}],v:[{d_vin}],u:{{{d_uf}}},c:[{d_comp}],x:'{';'.join(linhas)}'}};")
    return (f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><title>Empregabilidade em TI</title>"
            f"<style>html,body{{margin:0;background:#EEF1F5}}{css}</style></head><body><div class='pn'><div class='ld'>"
            f"Carregando o painel...</div></div><script>(function(){{{dados}{codigo}}})();</script></body></html>")


RECORTES = {   # arquivo: seletor do bloco no painel
    "painel_02_filtros": ".hd", "painel_03_indicadores": ".kp",
    "painel_04_competencias_tecnicas": ".r2 > .tl:nth-child(1)", "painel_05_matriz_por_nivel": ".r2 > .tl:nth-child(2)",
    "painel_06_competencias_comportamentais": ".r3 > .tl:nth-child(4)", "painel_07_nivel": ".r3 > .tl:nth-child(1)",
    "painel_08_modelo_de_trabalho": ".r3 > .tl:nth-child(2)", "painel_09_contratacao": ".r3 > .tl:nth-child(3)",
    "painel_10_localizacao": ".gA > .tl",
}


def main():
    (AQUI / "previa").mkdir(exist_ok=True)
    FOTOS.mkdir(parents=True, exist_ok=True)
    arq = AQUI / "previa" / "previa_painel.html"
    arq.write_text(monta_html(), encoding="utf-8")
    print(f"Prévia: {arq} ({arq.stat().st_size // 1024} KB)")
    with sync_playwright() as pw:
        nav = pw.chromium.launch(channel="chrome", headless=True)
        pg = nav.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2.5)
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(arq.as_uri())
        pg.wait_for_selector(".kp")
        assert not erros, erros
        pg.locator(".pn").screenshot(path=str(FOTOS / "painel_01_geral.png"))
        for nome, seletor in RECORTES.items():
            pg.locator(seletor).first.screenshot(path=str(FOTOS / f"{nome}.png"))
        resumo = pg.evaluate("""() => { const r = document.querySelector('.pn'); const M = r.__calc({});
            return {n: M.kp.n, ent: M.kp.ent, rem: M.kp.rem, mi: M.kp.mi, semT: M.semT, semC: M.semC}; }""")
        print("Sem filtro:", resumo)
        pg.evaluate("() => document.querySelector('.pn').__filtrar({niv: -2})")
        pg.wait_for_timeout(300)
        pg.locator(".pn").screenshot(path=str(FOTOS / "painel_11_vagas_de_entrada.png"))
        entrada = pg.evaluate("""() => { const M = document.querySelector('.pn').__calc({niv: -2});
            return {n: M.kp.n, exp: M.kp.exp, grad: M.kp.grad, dipl: M.kp.dipl, curs: M.kp.curs, rem: M.kp.rem, mi: M.kp.mi}; }""")
        print("Vagas de entrada:", entrada)
        (AQUI / "previa" / "conferencia_painel.json").write_text(json.dumps({"sem_filtro": resumo, "entrada": entrada}),
                                                              encoding="utf-8")
        nav.close()
    print(f"Capturas em {FOTOS}")


if __name__ == "__main__":
    main()
