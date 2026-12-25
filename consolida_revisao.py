"""
Consolida a leitura dos títulos (revisao/respostas/*.csv) em revisao/decisoes_titulos.csv, usado pelo filtro de TI.

Cada exceção registrada na leitura vira uma decisão:
  aceitos    NAO_TI -> retirar        rejeitados  TI -> incluir        LIMITROFE -> fica como o filtro decidiu
Alcance da decisão:
  "titulo"  vale para todos os anúncios com aquele título: quando o título é de um único anúncio, quando todos os
            anúncios com o título são da mesma empresa, ou quando a decisão saiu do próprio título;
  "id"      vale só para o anúncio lido: título genérico, de várias empresas, decidido pela descrição.

Uso:   python consolida_revisao.py
Saída: revisao/decisoes_titulos.csv e um resumo na tela
"""
import sqlite3
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
REV = AQUI / "revisao"


TITULOS_DE_OUTRA_AREA = {
    "web designer", "agente de suporte e relacionamento sem experiência", "analista sistema gestão pleno",
    "técnico redes fibra optica", "assistente de suporte operacional", "seller dev pleno", "operador(a) de dados",
    "técnico de sistemas",
}


def main():
    partes = []
    for arq in sorted((REV / "respostas").glob("*.csv")):
        d = pd.read_csv(arq, sep=";", encoding="utf-8-sig", dtype=str).fillna("")
        d["lote"] = arq.stem
        partes.append(d)
    r = pd.concat(partes, ignore_index=True)
    r["grupo"] = r["lote"].str.split("_").str[0]
    r["veredito"] = r["veredito"].str.strip().str.upper().str.replace("NÃO_TI", "NAO_TI")
    lotes_lidos = sorted(r["lote"].unique())
    faltam = sorted(p.stem for p in (REV / "lotes").glob("*.txt") if not (REV / "respostas" / f"{p.stem}.csv").exists())

    # títulos dos lotes (quantos anúncios cada um tem) e empresas por título
    tit = pd.concat([pd.read_csv(p, sep="\t", dtype=str, quoting=3).assign(lote=p.stem)
                     for p in sorted((REV / "lotes").glob("*.txt"))], ignore_index=True)
    tit["anuncios"] = tit["anuncios"].astype(int)
    r = r.merge(tit[["id_exemplo", "lote", "anuncios"]], on=["id_exemplo", "lote"], how="left")
    sem_lote = r["anuncios"].isna()
    if sem_lote.any():
        print(f"ATENÇÃO: {int(sem_lote.sum())} respostas com id que não está no lote (ignoradas):")
        print(r.loc[sem_lote, ["lote", "id_exemplo", "titulo"]].to_string(index=False))
        r = r[~sem_lote]
    con = sqlite3.connect(REV / "anuncios.sqlite")
    an = pd.read_sql("SELECT id, name, careerPageName FROM anuncios", con)
    con.close()
    an["chave"] = an["name"].str.lower().str.strip()
    empresas = an.groupby("chave")["careerPageName"].nunique()
    chave_do_id = dict(zip(an["id"], an["chave"]))
    r["chave"] = r["id_exemplo"].map(chave_do_id)
    r["empresas"] = r["chave"].map(empresas).fillna(1).astype(int)

    r["decisao"] = ""
    r.loc[(r["grupo"] == "aceitos") & (r["veredito"] == "NAO_TI"), "decisao"] = "retirar"
    r.loc[(r["grupo"] == "rejeitados") & (r["veredito"] == "TI"), "decisao"] = "incluir"
    pelo_titulo = r["consultou_descricao"].str.strip().str.lower().ne("sim")
    r["alcance"] = "id"
    r.loc[(r["anuncios"] == 1) | (r["empresas"] == 1) | pelo_titulo, "alcance"] = "titulo"
    # títulos com poucos anúncios: a decisão vale para o título (retirar até 4 anúncios; incluir até 2)
    r.loc[(r["decisao"] == "retirar") & (r["anuncios"] <= 4), "alcance"] = "titulo"
    # incluir: o lote só conta os anúncios rejeitados COM indício de TI; um título genérico ("Jovem Aprendiz", "Estagiário")
    # pode ter centenas de outros anúncios no catálogo. A inclusão só vale para o título quando, no catálogo inteiro,
    # ele tem até 2 anúncios ou é de uma única empresa; nos demais casos vale só para o anúncio lido.
    cat = pd.read_pickle(AQUI / "saida" / "cache_catalogo.pkl")[["name", "careerPageName", "exterior"]]
    cat = cat[~cat["exterior"]].assign(chave=lambda d: d["name"].str.lower().str.strip())
    total = cat.groupby("chave").agg(total=("name", "size"), empresas_total=("careerPageName", "nunique"))
    r["total_catalogo"] = r["chave"].map(total["total"]).fillna(1).astype(int)
    r["empresas_catalogo"] = r["chave"].map(total["empresas_total"]).fillna(1).astype(int)
    inc = r["decisao"] == "incluir"
    r.loc[inc, "alcance"] = "id"
    r.loc[inc & ((r["total_catalogo"] <= 2) | (r["empresas_catalogo"] <= 1)), "alcance"] = "titulo"
    # títulos com 5 ou mais anúncios de várias empresas cujo próprio título já indica outra área
    r.loc[(r["decisao"] == "retirar") & r["chave"].isin(TITULOS_DE_OUTRA_AREA), "alcance"] = "titulo"

    dec = r[r["decisao"] != ""].copy()
    dec["titulo"] = dec["chave"]
    dec = dec.drop_duplicates(["titulo", "decisao", "alcance", "id_exemplo"])
    cols = ["titulo", "decisao", "alcance", "id_exemplo", "anuncios", "empresas", "total_catalogo", "veredito", "consultou_descricao",
            "motivo", "termo_para_regra", "lote"]
    dec[cols].to_csv(REV / "decisoes_titulos.csv", sep=";", index=False, encoding="utf-8-sig")
    r[["lote", "id_exemplo", "titulo", "veredito", "anuncios", "empresas", "consultou_descricao", "motivo",
       "termo_para_regra"]].to_csv(REV / "excecoes_todas.csv", sep=";", index=False, encoding="utf-8-sig")

    print(f"Lotes com resposta: {len(lotes_lidos)} | sem resposta: {faltam or 'nenhum'}")
    print(f"Títulos lidos: {len(tit)} ({tit['lote'].str.startswith('aceitos').sum()} aceitos e "
          f"{tit['lote'].str.startswith('rejeitados').sum()} rejeitados com indício de TI)")
    print(pd.crosstab(r["grupo"], r["veredito"]).to_string())
    print(pd.crosstab([dec["decisao"]], dec["alcance"], values=dec["anuncios"], aggfunc="count").to_string())
    amplos = dec[(dec["alcance"] == "id") & (dec["anuncios"] >= 5)].sort_values("anuncios", ascending=False)
    print(f"\nTítulos genéricos com 5+ anúncios em que a decisão vale só para o anúncio lido ({len(amplos)}):")
    print(amplos[["decisao", "anuncios", "empresas", "titulo", "motivo"]].head(40).to_string(index=False))
    print(f"\nSalvo: {REV / 'decisoes_titulos.csv'} ({len(dec)} decisões)")


if __name__ == "__main__":
    main()
