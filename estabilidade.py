"""
Estabilidade dos resultados: compara a base do TCC (quatro plataformas, 24/10/2026) com
  (a) as mesmas três plataformas coletadas em 27 e 28/09/2026 (Gupy, Sólides e InfoJobs), com as mesmas regras;
  (b) a base de 24/10 sem a Catho (só as três plataformas) e a Catho sozinha.

Roda o pipeline (analise_multifontes.py) sobre cada conjunto de catálogos, gravando em saida/estabilidade/<nome>/, e
resume a comparação em saida/estabilidade.json.

Uso: python estabilidade.py [--refaz]
"""
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
SET = AQUI.parent / "saida"                        # catálogos de 27 e 28/09/2026
OUT = AQUI.parent / "saida" / "coleta_2026-10-24"  # catálogos de 24/10/2026
INDICADORES = {"Taxa de menção a graduação (%)": "graduacao", "Taxa de exigência de diploma concluído (%)": "concluido",
               "Taxa de aceite de 'cursando' (%)": "cursando", "Taxa de exigência de inglês (%)": "ingles",
               "Taxa de vagas de entrada (%)": "entrada", "Vagas de entrada que pedem experiência (%)": "entrada_experiencia",
               "Taxa de vagas PJ (%)": "pj", "Média de competências técnicas por vaga": "media_tecnicas"}


def pipeline(nome: str, entrada: Path, fontes: list[str]) -> dict:
    destino = SAIDA / "estabilidade" / nome
    pronto = destino / "vagas_ti_multifontes.xlsx"
    if not pronto.exists() or "--refaz" in sys.argv:
        spec = importlib.util.spec_from_file_location(f"multi_{nome}", AQUI / "analise_multifontes.py")
        multi = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(multi)
        destino.mkdir(parents=True, exist_ok=True)
        multi.ENTRADA, multi.FONTES = entrada, fontes
        multi.SAIDA = multi.gupy.SAIDA = destino
        multi.main()
    return pd.read_excel(pronto, sheet_name=None)


def taxas(base: dict, ids: set | None = None) -> pd.Series:
    v = base["vagas"]
    if ids is not None:
        v = v[v["id"].astype(str).isin(ids)]
    nomes = list(base["competencias"]["competencia"])
    listas = v["competencias"].fillna("").map(lambda s: {c.strip() for c in s.split(";") if c.strip()})
    return pd.Series({c: 100 * listas.map(lambda l, c=c: c in l).mean() for c in nomes})


def resumo(base: dict) -> dict:
    v, k = base["vagas"], base["kpis"].set_index("kpi")["valor"]
    r = {"vagas": len(v), "por_fonte": v["fonte"].value_counts().to_dict()}
    r |= {curto: round(float(k[longo]), 1) for longo, curto in INDICADORES.items()}
    inf = v[v["modelo_trabalho"] != "Não informado"]
    r["remoto_informado"] = round(100 * (inf["modelo_trabalho"] == "Remoto").mean(), 1)
    return r


def compara(a: pd.Series, b: pd.Series) -> dict:
    ra, rb = a.rank(ascending=False, method="min"), b.rank(ascending=False, method="min")
    ordem = a.sort_values(ascending=False).index
    iguais = 0
    for c in ordem:
        if ra[c] != rb[c]:
            break
        iguais += 1
    return {"spearman": round(float(a.corr(b, method="spearman")), 3), "primeiras_na_mesma_posicao": iguais,
            "top10_em_comum": len(set(a.nlargest(10).index) & set(b.nlargest(10).index)),
            "maior_diferenca_pp": round(float((a - b).abs().max()), 1),
            "competencia_maior_diferenca": (a - b).abs().idxmax()}


def main():
    tcc = pd.read_excel(SAIDA / "vagas_ti_multifontes.xlsx", sheet_name=None)
    set3 = pipeline("setembro_3_plataformas", SET, ["gupy", "solides", "infojobs"])
    out3 = pipeline("outubro_3_plataformas", OUT, ["gupy", "solides", "infojobs"])
    catho = pipeline("outubro_so_catho", OUT, ["catho"])
    t_tcc, t_set, t_out3, t_catho = taxas(tcc), taxas(set3), taxas(out3), taxas(catho)
    ids_set = set(set3["vagas"]["id"].astype(str))
    novas = set(out3["vagas"]["id"].astype(str)) - ids_set
    top = t_set.sort_values(ascending=False).head(10).index
    r = {
        "setembro": resumo(set3), "outubro_3": resumo(out3), "outubro_4": resumo(tcc), "so_catho": resumo(catho),
        "variacao_vagas_pct": round(100 * (len(out3["vagas"]) / len(set3["vagas"]) - 1), 1),
        "novas_em_outubro": len(novas), "pct_novas": round(100 * len(novas) / len(out3["vagas"]), 1),
        "set_x_out3": compara(t_set, t_out3),
        "set_x_out3_so_novas": compara(t_set, taxas(out3, novas)),
        "out3_x_out4": compara(t_out3, t_tcc),
        "out3_x_catho": compara(t_out3, t_catho),
        "top10": [{"competencia": c, "setembro": round(float(t_set[c]), 1), "outubro_3": round(float(t_out3[c]), 1),
                   "outubro_4": round(float(t_tcc[c]), 1)} for c in top],
    }
    (SAIDA / "estabilidade.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
