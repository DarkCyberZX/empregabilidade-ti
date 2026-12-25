"""
Conferência da classificação por área da etapa 2 do funil (títulos sem nenhum termo de TI, coleta de 24/10/2026).

Sorteia, com semente fixa, 100 anúncios de cada área atribuída pelas regras de funil_vagas.AREAS e grava os títulos
(sem repetir: cada título distinto aparece uma vez, com quantos anúncios da amostra o tinham) em dois lotes para leitura.
A leitura diz, para cada título, se a área da regra está certa e qual seria a correta. Só o título é lido, porque a
regra também só usa o título.

A rodada 2 testa as regras já corrigidas com a rodada 1: outra semente e só títulos que a rodada 1 não leu, para que o
acerto não seja medido na mesma amostra usada para corrigir.

Uso:   python confere_areas.py [--rodada=2]               sorteia e grava os lotes
       python confere_areas.py [--rodada=2] --resultados  acerto por área (ponderado pelos anúncios) e erros comuns
Saída: validacao/areas_etapa2/ (rodada 1) e validacao/areas_etapa2/rodada2/
"""
import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
RODADA = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--rodada=")), 1))
PASTA_1 = AQUI / "validacao" / "areas_etapa2"
PASTA = PASTA_1 if RODADA == 1 else PASTA_1 / f"rodada{RODADA}"
POR_AREA = 100
SEMENTE = 41 + RODADA
_spec = importlib.util.spec_from_file_location("funil", AQUI / "funil_vagas.py")
funil_vagas = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(funil_vagas)
AREAS = [n for n, _ in funil_vagas.AREAS] + ["Outras áreas"]


def sorteia():
    PASTA.mkdir(parents=True, exist_ok=True)
    cat = pd.read_csv(AQUI / "saida" / "funil_anuncios_out.csv.gz", sep=";", dtype=str, keep_default_na=False)
    e2 = cat[cat["etapa"] == "sem_termo_ti"].copy()
    e2["titulo"] = e2["titulo_norm"].str.lower().str.strip()
    e2["area"] = e2["titulo"].map(lambda t: funil_vagas.classifica(t, funil_vagas.RE_AREAS))
    if RODADA > 1:   # só títulos que a rodada 1 não leu
        lidos = set(pd.read_csv(PASTA_1 / "amostra_titulos.csv", sep=";", encoding="utf-8-sig")["titulo"])
        e2 = e2[~e2["titulo"].isin(lidos)]
    amostra = pd.concat(g.sample(min(POR_AREA, len(g)), random_state=SEMENTE) for _, g in e2.groupby("area"))
    titulos = amostra.groupby(["area", "titulo"]).size().rename("anuncios").reset_index()
    titulos.insert(0, "item", range(1, len(titulos) + 1))
    titulos.to_csv(PASTA / "amostra_titulos.csv", sep=";", index=False, encoding="utf-8-sig")
    cabecalho = ("# Conferir a área de cada título\n\nÁreas possíveis (use exatamente um destes nomes):\n"
                 + "\n".join(f"- {a}" for a in AREAS) + "\n\nCada linha: item | área dada pela regra | título\n\n")
    areas = list(titulos["area"].unique())
    metade = len(titulos) // 2
    corte = titulos.index[titulos["area"] == titulos.loc[metade, "area"]][0]   # não divide uma área entre os lotes
    for n, parte in enumerate([titulos.loc[:corte - 1], titulos.loc[corte:]], 1):
        linhas = [f"{r.item} | {r.area} | {r.titulo}" for r in parte.itertuples()]
        (PASTA / f"lote_{n}.md").write_text(cabecalho + "\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(amostra)} anúncios, {len(titulos)} títulos distintos, {len(areas)} áreas; lotes de "
          f"{corte} e {len(titulos) - corte} títulos em {PASTA}")


def resultados():
    t = pd.read_csv(PASTA / "amostra_titulos.csv", sep=";", encoding="utf-8-sig")
    r = pd.concat([pd.read_csv(p, sep=";", encoding="utf-8-sig") for p in sorted(PASTA.glob("respostas_*.csv"))])
    t = t.merge(r[["item", "correta", "area_sugerida", "obs"]], on="item", how="left")
    t["ok"] = t["correta"].astype(str).str.upper().eq("SIM")
    por_area = t.groupby("area").apply(lambda g: pd.Series({
        "titulos": len(g), "anuncios": int(g["anuncios"].sum()),
        "acerto_%": round(100 * g.loc[g["ok"], "anuncios"].sum() / g["anuncios"].sum(), 1)})).sort_values("acerto_%")
    erros = t[~t["ok"]].sort_values("anuncios", ascending=False)
    fluxo = erros.groupby(["area", "area_sugerida"])["anuncios"].sum().sort_values(ascending=False).reset_index()
    with pd.ExcelWriter(PASTA / "resultados_areas.xlsx", engine="openpyxl") as w:
        por_area.to_excel(w, sheet_name="acerto_por_area")
        fluxo.to_excel(w, sheet_name="de_para", index=False)
        erros.to_excel(w, sheet_name="titulos_errados", index=False)
    print(por_area.to_string())
    k, n = int(t.loc[t["ok"], "anuncios"].sum()), int(t["anuncios"].sum())
    p, z = k / n, 1.96   # intervalo de Wilson, cada anúncio sorteado contando uma vez
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    print(f"\nAcerto geral (ponderado por anúncios): {100 * p:.1f}% (IC95% {100 * (c - m):.1f}–{100 * (c + m):.1f}%, {n} anúncios)")
    print(fluxo.head(25).to_string(index=False))


if __name__ == "__main__":
    resultados() if "--resultados" in sys.argv else sorteia()
