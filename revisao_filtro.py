"""
Revisão do filtro de TI "nos dois sentidos" sobre a coleta de 24/10/2026 (seção 3.3 do TCC).

Monta, uma única vez, um cache com todos os anúncios do Brasil das quatro plataformas (título normalizado, empresa,
descrição normalizada e número de grupos de tecnologias de TI citados nos requisitos) e, a partir dele, grava as listas
de títulos distintos que precisam de leitura:

  revisao/aceitos_titulos.csv      todos os títulos distintos ACEITOS pelo filtro (para achar cargos de outras áreas)
  revisao/rejeitados_titulos.csv   títulos distintos REJEITADOS com indício de TI: descrição com 3 ou mais grupos de
                                   tecnologias de TI, ou título com termo técnico

Uso:   python revisao_filtro.py --cache     monta o cache (demora alguns minutos)
       python revisao_filtro.py             aplica o filtro atual ao cache e grava as listas
"""
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
CACHE = AQUI / "saida" / "cache_catalogo.pkl"
REVISAO = AQUI / "revisao"
TERMOS_TECNICOS = re.compile(
    r"\bti\b|t\.i\b|tecnologia|inform[aá]tica|sistemas?\b|software|\bdados\b|\bdata\b|desenvolv|programa|suporte|"
    r"\bredes?\b|infraestrutura|\binfra\b|seguran[cç]a|cloud|nuvem|digital|\bia\b|\bai\b|automa[cç][aã]o|analytics|"
    r"\bweb\b|computa|\bdev\b|engineer|developer|analyst|\bbi\b|\berp\b|\bsap\b|totvs|helpdesk|help desk|service desk|"
    r"\bqa\b|teste|tester|scrum|product|produto|\bux\b|\bui\b|devops|backup|servidor|banco de dados|api\b|machine",
    re.I)


def modulo(nome: str):
    spec = importlib.util.spec_from_file_location(nome, AQUI / f"{nome}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def monta_cache():
    multi = modulo("analise_multifontes")
    gupy = multi.gupy
    cat, _ = multi.carrega()
    cat = multi.usa_campos_solides(cat)
    cat["id"] = cat["id"].astype(str)
    cat = cat[cat["country"].isna() | (cat["country"] == "Brasil")].copy()
    cat["name"] = cat["name"].map(gupy.normaliza)
    cat["description"] = cat["description"].fillna("").map(gupy.normaliza)
    cat["n_ti_forte"] = [gupy.n_ti_forte(gupy.secoes(d.lower())[1]) for d in cat["description"]]
    cat["exterior"] = gupy.exterior_gupy(cat)   # anúncios da Gupy de outros países (a API não informa mais o país)
    cols = ["id", "fonte", "fonte_arquivo", "name", "careerPageName", "city", "state", "description", "n_ti_forte"]
    cat[cols].to_pickle(CACHE)
    print(f"Cache: {CACHE} ({len(cat)} anúncios do Brasil)")


def classifica(cat: pd.DataFrame, gupy) -> pd.DataFrame:
    """Reaplica as duas etapas do filtro ao cache (mesma lógica de gupy.enriquece)."""
    nome = cat["name"]
    excluido = nome.str.contains(gupy.EXCLUI_TI)
    generico = (nome.map(gupy.so_termo_generico) & nome.str.contains(gupy.CARGO_NAO_TI)
                & ~nome.str.contains(gupy.TECNICO_TI) & ~nome.str.contains(gupy.BOLSISTA))
    pelo_titulo = nome.str.contains(gupy.FILTRO_TI) & ~excluido & ~generico
    candidato = ~pelo_titulo & ~excluido & (nome.str.contains(gupy.TITULO_AMBIGUO) | generico)
    pela_desc = candidato & (cat["n_ti_forte"] >= gupy.MIN_TI_FORTE)
    cat = cat.copy()
    cat["casa_filtro"] = nome.str.contains(gupy.FILTRO_TI)
    cat["excluido"], cat["generico"], cat["candidato"] = excluido, generico, candidato
    cat["ti"] = pelo_titulo | pela_desc
    cat["criterio"] = "rejeitado"
    cat.loc[pelo_titulo, "criterio"] = "título"
    cat.loc[pela_desc, "criterio"] = "descrição"
    return cat


def titulos(df: pd.DataFrame) -> pd.DataFrame:
    chave = df["name"].str.lower().str.strip()
    g = df.assign(chave=chave).groupby("chave")
    t = g.agg(titulo=("name", "first"), anuncios=("id", "size"),
              fontes=("fonte", lambda s: "/".join(sorted(set(s)))), max_ti_forte=("n_ti_forte", "max"),
              criterio=("criterio", lambda s: "/".join(sorted(set(s)))),
              id_exemplo=("id", "first")).reset_index(drop=True)
    return t.sort_values("titulo", key=lambda s: s.str.lower()).reset_index(drop=True)


TAM_LOTE = 1400


def grava_lotes_e_consulta(cat: pd.DataFrame, t_ace: pd.DataFrame, t_rej: pd.DataFrame, indicio: pd.Series):
    """Lotes de títulos para leitura (revisao/lotes/) e um banco SQLite para consultar a descrição de cada anúncio."""
    import sqlite3
    lotes = REVISAO / "lotes"
    lotes.mkdir(exist_ok=True)
    for velho in lotes.glob("*.txt"):
        velho.unlink()
    for nome, t in (("aceitos", t_ace), ("rejeitados", t_rej)):
        linhas = [f"{r.id_exemplo}\t{r.anuncios}\t{r.fontes}\t{r.max_ti_forte}\t{r.titulo}" for r in t.itertuples()]
        for k in range(0, len(linhas), TAM_LOTE):
            (lotes / f"{nome}_{k // TAM_LOTE + 1:02d}.txt").write_text(
                "id_exemplo\tanuncios\tplataformas\tgrupos_ti_na_descricao\ttitulo\n" + "\n".join(linhas[k:k + TAM_LOTE]) + "\n",
                encoding="utf-8")
    rej = cat[~cat["ti"]]
    base = pd.concat([cat[cat["ti"]], rej[indicio]])
    base = base.assign(descricao=base["description"].str.slice(0, 2500))[
        ["id", "fonte", "name", "careerPageName", "city", "descricao", "n_ti_forte", "criterio"]]
    arq = REVISAO / "anuncios.sqlite"
    if arq.exists():
        arq.unlink()
    con = sqlite3.connect(arq)
    base.to_sql("anuncios", con, index=False)
    con.execute("CREATE INDEX ix_id ON anuncios(id)")
    con.execute("CREATE INDEX ix_nome ON anuncios(name)")
    con.commit()
    con.close()
    print(f"Lotes em {lotes}: {len(list(lotes.glob('*.txt')))} arquivos | consulta: {arq} ({len(base)} anúncios)")


def main():
    gupy = modulo("coleta_vagas_gupy")
    cat = pd.read_pickle(CACHE)
    if "exterior" not in cat:
        cat["exterior"] = gupy.exterior_gupy(cat)
        cat.to_pickle(CACHE)
    print(f"Anúncios da Gupy de outros países (fora da análise): {int(cat['exterior'].sum())}")
    cat = classifica(cat[~cat["exterior"]], gupy)
    REVISAO.mkdir(exist_ok=True)
    ace = cat[cat["ti"]]
    rej = cat[~cat["ti"]]
    t_ace = titulos(ace)
    indicio = (rej["n_ti_forte"] >= 3) | rej["name"].str.contains(TERMOS_TECNICOS)
    t_rej = titulos(rej[indicio])
    t_ace.to_csv(REVISAO / "aceitos_titulos.csv", sep=";", index=False, encoding="utf-8-sig")
    t_rej.to_csv(REVISAO / "rejeitados_titulos.csv", sep=";", index=False, encoding="utf-8-sig")
    grava_lotes_e_consulta(cat, t_ace, t_rej, indicio)
    print(f"Anúncios do Brasil: {len(cat)} | aceitos: {len(ace)} ({ace['criterio'].value_counts().to_dict()})")
    print(ace["fonte"].value_counts().to_string())
    print(f"Títulos distintos aceitos: {len(t_ace)}")
    print(f"Rejeitados com indício de TI: {int(indicio.sum())} anúncios, {len(t_rej)} títulos distintos "
          f"(3+ grupos: {int((rej['n_ti_forte'] >= 3).sum())} anúncios; excluídos por regra: {int(rej['excluido'].sum())})")


if __name__ == "__main__":
    monta_cache() if "--cache" in sys.argv else main()
