"""
Funil do filtro de TI, decisão por decisão e por plataforma (coleta de 24/10/2026), para o Apêndice C e a página.

Refaz as decisões de coleta_vagas_gupy.enriquece sobre o catálogo em cache, sem mudar nenhuma regra, e conta cada
anúncio em uma única decisão das regras:
  outros países (Gupy) | título sem nenhum termo de TI | termo de TI, mas cargo de outra área (lista de exclusão) |
  título ambíguo ou genérico, descrição com menos de MIN_TI_FORTE grupos de tecnologias | aceito pelo título |
  aceito pela descrição
Depois vem a revisão dos títulos (retirados dos aceitos e incluídos dos rejeitados) e a remoção das repetidas, cujos
números por plataforma vêm de saida/numeros_tcc.json. O script confere que o resultado bate com o do pipeline.

Uso:   python funil_tcc.py   (depois de analise_multifontes.py e numeros_tcc.py)
Saída: saida/funil_tcc.json
"""
import importlib.util
import json
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
_spec = importlib.util.spec_from_file_location("gupy", AQUI / "coleta_vagas_gupy.py")
gupy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gupy)

FONTES = {"gupy": "Gupy", "solides": "Sólides", "infojobs": "InfoJobs", "catho": "Catho"}
REGRAS = [  # decisão das regras: rótulo
    ("exterior", "Anúncios de outros países (Gupy)"),
    ("sem_termo_ti", "Título sem nenhum termo de TI"),
    ("excluido", "Termo de TI no título, mas cargo de outra área (lista de exclusão)"),
    ("ambiguo_rejeitado", "Título ambíguo ou genérico, descrição sem tecnologias de TI suficientes"),
    ("ti_titulo", "Aceito pelas regras: cargo de TI no título"),
    ("ti_descricao", "Aceito pelas regras: título ambíguo confirmado pela descrição"),
]


def decisoes() -> pd.DataFrame:
    """Um anúncio por linha: plataforma, título, decisão das regras e se a revisão o retirou ou incluiu."""
    cat = pd.read_pickle(SAIDA / "cache_catalogo.pkl")
    nome = cat["name"].fillna("").map(gupy.normaliza)
    exterior = cat["exterior"].fillna(False).astype(bool)
    tem_termo = nome.str.contains(gupy.FILTRO_TI)
    ambiguo = nome.str.contains(gupy.TITULO_AMBIGUO)
    excluido = nome.str.contains(gupy.EXCLUI_TI)
    generico = nome.map(gupy.so_termo_generico) & nome.str.contains(gupy.CARGO_NAO_TI) \
        & ~nome.str.contains(gupy.TECNICO_TI) & ~nome.str.contains(gupy.BOLSISTA)
    ti_titulo = tem_termo & ~excluido & ~generico
    candidato = ~ti_titulo & ~excluido & (ambiguo | generico)
    ti_descricao = candidato & (cat["n_ti_forte"].fillna(0).astype(int) >= gupy.MIN_TI_FORTE)

    decisao = pd.Series("sem_termo_ti", index=cat.index)
    decisao[excluido & (tem_termo | ambiguo)] = "excluido"
    decisao[candidato & ~ti_descricao] = "ambiguo_rejeitado"
    decisao[ti_titulo] = "ti_titulo"
    decisao[ti_descricao] = "ti_descricao"
    decisao[exterior] = "exterior"

    # revisão dos títulos, como em enriquece
    dec = gupy.decisoes_revisao()
    chave, ident = nome.str.lower().str.strip(), cat["id"].astype(str)
    aceito = decisao.isin(["ti_titulo", "ti_descricao"])
    incluido = (chave.isin(dec["incluir_titulo"]) | ident.isin(dec["incluir_id"])) & ~aceito & ~exterior
    retirado = (chave.isin(dec["retirar_titulo"]) | ident.isin(dec["retirar_id"])) & aceito
    return pd.DataFrame({"id": ident, "plataforma": cat["fonte_arquivo"].map(FONTES), "titulo": nome, "decisao": decisao,
                         "retirado": retirado, "incluido": incluido, "ti": (aceito & ~retirado) | incluido})


def main():
    d = decisoes()
    decisao, retirado, incluido, plat = d["decisao"], d["retirado"], d["incluido"], d["plataforma"]
    aceito = decisao.isin(["ti_titulo", "ti_descricao"])
    n = json.loads((SAIDA / "numeros_tcc.json").read_text(encoding="utf-8"))["pipeline"]
    linhas = [{"etapa": "coletados", "rotulo": "Anúncios coletados (todas as áreas)",
               **{p: int((plat == p).sum()) for p in FONTES.values()}}]
    for cod, rotulo in REGRAS:
        linhas.append({"etapa": cod, "rotulo": rotulo, **{p: int(((decisao == cod) & (plat == p)).sum()) for p in FONTES.values()}})
    linhas.append({"etapa": "retirados_revisao", "rotulo": "Revisão dos títulos: aceitos que não eram de TI (retirados)",
                   **{p: int((retirado & (plat == p)).sum()) for p in FONTES.values()}})
    linhas.append({"etapa": "incluidos_revisao", "rotulo": "Revisão dos títulos: rejeitados que eram de TI (incluídos)",
                   **{p: int((incluido & (plat == p)).sum()) for p in FONTES.values()}})
    ti = {p: int(((aceito & ~retirado) | incluido)[plat == p].sum()) for p in FONTES.values()}
    linhas.append({"etapa": "ti_antes_das_repetidas", "rotulo": "Vagas de TI identificadas", **ti})
    for k, p in FONTES.items():   # confere com o pipeline
        assert ti[p] == n["por_fonte"][k]["vagas_ti"], f"{p}: {ti[p]} vagas de TI aqui, {n['por_fonte'][k]['vagas_ti']} no pipeline"
    linhas.append({"etapa": "repetidas", "rotulo": "Repetidas em outra plataforma (removidas)",
                   **{p: n["por_fonte"][k]["vagas_ti"] - n["por_fonte"][k]["vagas_ti_unicas_mantidas"] for k, p in FONTES.items()}})
    linhas.append({"etapa": "ti_unicas", "rotulo": "Vagas de TI únicas (base do trabalho)",
                   **{p: n["por_fonte"][k]["vagas_ti_unicas_mantidas"] for k, p in FONTES.items()}})
    for l in linhas:
        l["Total"] = sum(l[p] for p in FONTES.values())
    tot = {l["etapa"]: l["Total"] for l in linhas}
    assert tot["coletados"] == n["anuncios_coletados"] and tot["exterior"] == n["exterior_gupy"]
    assert tot["ti_antes_das_repetidas"] == n["ti_antes_das_repetidas"] and tot["ti_unicas"] == n["ti_unicas"]
    assert sum(tot[c] for c, _ in REGRAS) == tot["coletados"]
    (SAIDA / "funil_tcc.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(pd.DataFrame(linhas).drop(columns="etapa").to_string(index=False))


if __name__ == "__main__":
    main()
