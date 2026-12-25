"""
Validação por amostragem do filtro de TI, do dicionário de competências e dos extratores de requisitos, com leitura
assistida por modelo de linguagem (coleta de 24/10/2026).

Sorteia, com semente fixa, as amostras abaixo e grava os lotes de leitura em validacao/ia/lotes/. Cada lote é lido
por inteiro, seguindo validacao/ia/INSTRUCOES.md, e gera um arquivo em validacao/ia/respostas/.

  a) revocação do filtro: anúncios REJEITADOS, em quatro estratos (R1: título com termo de TI ou ambíguo; R2, R3 e
     R4: título comum com descrição que cita 2 ou mais, 1 ou nenhum grupo de tecnologias de TI). A proporção de vagas
     de TI em cada estrato, multiplicada pelo tamanho do estrato, estima quantas vagas de TI ficaram de fora;
  b) precisão do filtro: vagas ACEITAS;
  c) precisão das competências: 8 trechos de cada uma das 82 competências;
  d) revocação das competências: vagas lidas inteiras;
  e) experiência nas vagas de nível júnior: frases marcadas pela regra (exigência, desejo ou oferta) e vagas sem marca;
  f) requisitos: trechos marcados como diploma concluído, graduação em andamento e inglês.

Uso:   python validacao_ia.py                    sorteia as amostras e grava os lotes
       python validacao_ia.py --ampliar-trechos  mais trechos das competências que ficaram abaixo de 80%
       python validacao_ia.py --resultados       calcula as medidas a partir das respostas
"""
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
PASTA = AQUI / "validacao" / "ia"
LOTES, RESPOSTAS = PASTA / "lotes", PASTA / "respostas"
SEMENTE = 2026
_spec = importlib.util.spec_from_file_location("gupy", AQUI / "coleta_vagas_gupy.py")
gupy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gupy)

ESTRATOS = {  # estrato: (descrição, tamanho da amostra, corte da descrição em caracteres)
    "R1": ("título com termo de TI ou ambíguo, rejeitado", 300, 1200),
    "R2": ("título comum, descrição cita 2 ou mais grupos de TI", 250, 1200),
    "R3": ("título comum, descrição cita 1 grupo de TI", 400, 600),
    "R4": ("título comum, descrição sem grupos de TI", 800, 300),
}
N_ACEITAS, CORTE_ACEITAS = 300, 1500
TRECHOS_POR_COMPETENCIA = 8
TRECHOS_EXTRAS = 30
N_LEITURA_COMPLETA = 100
N_EXP_MARCADAS, N_EXP_SEM_MARCA = 100, 60
N_REQUISITO = 50
TAM_LOTE = {"aceitas": 100, "R1": 100, "R2": 125, "R3": 200, "R4": 400, "trechos": 165, "completa": 34, "requisitos": 150}


def corta(txt: str, n: int) -> str:
    txt = re.sub(r"\s+", " ", str(txt or "")).strip()
    return txt if len(txt) <= n else txt[:n] + " [...]"


def bases() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rejeitados (do cache de revisao_filtro.py, com o estrato) e vagas de TI da base final."""
    cat = pd.read_pickle(AQUI / "saida" / "cache_catalogo.pkl")
    cat = cat[~cat["exterior"]]
    ti = pd.read_excel(AQUI / "saida" / "vagas_ti_multifontes.xlsx", sheet_name="vagas")
    ti["id"] = ti["id"].astype(str)
    # rejeitados: fora da base e que também não são repetição de uma vaga aceita em outra plataforma
    resumo = json.loads((AQUI / "saida" / "resumo_pipeline.json").read_text(encoding="utf-8"))
    aceitos_pre = set(pd.read_csv(AQUI / "saida" / "ids_ti_antes_das_repetidas.csv", dtype=str)["id"])
    assert len(aceitos_pre) == resumo["ti_antes_das_repetidas"]
    rej = cat[~cat["id"].isin(aceitos_pre)].copy()
    tit = rej["name"].str.contains(gupy.FILTRO_TI) | rej["name"].str.contains(gupy.TITULO_AMBIGUO)
    rej["estrato"] = "R4"
    rej.loc[~tit & (rej["n_ti_forte"] == 1), "estrato"] = "R3"
    rej.loc[~tit & (rej["n_ti_forte"] >= 2), "estrato"] = "R2"
    rej.loc[tit, "estrato"] = "R1"
    return rej, ti


def grava_lotes(nome: str, itens: list[str], tam: int, cabecalho: str, primeiro: int = 1):
    for k in range(0, len(itens), tam):
        n = k // tam + primeiro
        (LOTES / f"{nome}_{n:02d}.md").write_text(cabecalho + "\n\n" + "\n\n".join(itens[k:k + tam]) + "\n", encoding="utf-8")


def textos(ti: pd.DataFrame) -> pd.DataFrame:
    desc = ti["description"].fillna("").str.lower()
    ti["texto"] = ti["name"].str.lower() + " \n " + [gupy.secoes(t)[0] for t in desc]
    ti["texto_req"] = ti["name"].str.lower() + " \n " + [gupy.secoes(t)[1] for t in desc]
    return ti


def onde_procura(nome: str, tipo: str) -> str:
    return "texto_req" if tipo == "soft" or nome in gupy.COMPETENCIAS_SO_REQUISITOS else "texto"


def trecho_de(texto: str, rx, margem: int = 220) -> str | None:
    m = re.search(rx, texto)
    if not m:
        return None
    return texto[max(0, m.start() - margem):m.start()] + "<<" + m.group(0) + ">>" + texto[m.end():m.end() + margem]


def itens_trechos(ti: pd.DataFrame, nomes: list[str] | None, quantos: int, semente: int, ja: set) -> tuple[list, list]:
    linhas, itens = [], []
    for tipo, dic in (("hard", gupy.HARD), ("soft", gupy.SOFT)):
        for nome, rx in dic.items():
            if nomes is not None and nome not in nomes:
                continue
            com = ti[ti["competencias"].fillna("").str.split("; ").map(lambda l: nome in l)]
            com = com[~(com["id"] + "|" + nome).isin(ja)]
            campo = onde_procura(nome, tipo)
            for r in com.sample(min(quantos, len(com)), random_state=semente).itertuples():
                t = getattr(r, campo)
                if nome == "Estatística":
                    t = gupy.RE_LISTA_FORMACAO.sub(" ", t)
                tr = trecho_de(t, rx)
                if tr is None:
                    continue
                chave = f"{r.id}|{nome}"
                linhas.append({"chave": chave, "id": r.id, "tipo": tipo, "competencia": nome})
                itens.append(f"### {chave}\nCompetência: {nome} ({'técnica' if tipo == 'hard' else 'comportamental'})\n"
                             f"Título da vaga: {r.name}\nTrecho: ...{corta(tr, 600)}...")
    return linhas, itens


def frases_experiencia(texto, limite=2) -> str:
    frases = re.split(r"(?<=[.;!?])\s+|\n|•|·", str(texto or ""))
    achadas = [f.strip() for f in frases if gupy.RE_EXPERIENCIA.search(f.lower())]
    return " | ".join(a[:400] for a in achadas[:limite])


def sorteia():
    LOTES.mkdir(parents=True, exist_ok=True)
    RESPOSTAS.mkdir(parents=True, exist_ok=True)
    rej, ti = bases()
    ti = textos(ti)

    # a) rejeitados por estrato
    amostras = []
    for e, (_, n, corte) in ESTRATOS.items():
        s = rej[rej["estrato"] == e].sample(min(n, int((rej["estrato"] == e).sum())), random_state=SEMENTE)
        amostras.append(s[["id", "fonte", "estrato", "name"]])
        itens = [f"### {r.id}\nTítulo: {r.name}\nDescrição: {corta(r.description, corte) or '(sem descrição)'}"
                 for r in s.itertuples()]
        grava_lotes(f"filtro_{e}", itens, TAM_LOTE[e], "# Lote de anúncios: decidir se cada um é vaga da área de TI")
    # b) aceitas
    ace = ti.sample(N_ACEITAS, random_state=SEMENTE)
    amostras.append(ace[["id", "fonte", "name"]].assign(estrato="ACEITA"))
    itens = [f"### {r.id}\nTítulo: {r.name}\nDescrição: {corta(r.description, CORTE_ACEITAS) or '(sem descrição)'}"
             for r in ace.itertuples()]
    grava_lotes("filtro_ACEITA", itens, TAM_LOTE["aceitas"], "# Lote de anúncios: decidir se cada um é vaga da área de TI")
    pd.concat(amostras).to_csv(PASTA / "amostra_filtro.csv", sep=";", index=False, encoding="utf-8-sig")
    rej.groupby("estrato").size().rename("tamanho").to_csv(PASTA / "tamanho_estratos.csv", sep=";", encoding="utf-8-sig")

    # c) trechos de cada competência
    linhas, itens = itens_trechos(ti, None, TRECHOS_POR_COMPETENCIA, SEMENTE, set())
    ordem = pd.Series(range(len(itens))).sample(frac=1, random_state=SEMENTE).tolist()
    pd.DataFrame(linhas).assign(rodada=1).to_csv(PASTA / "amostra_trechos.csv", sep=";", index=False, encoding="utf-8-sig")
    grava_lotes("trechos", [itens[i] for i in ordem], TAM_LOTE["trechos"],
                "# Lote de trechos: decidir se a competência é exigida do candidato")

    # d) vagas lidas inteiras
    completa = ti.sample(N_LEITURA_COMPLETA, random_state=SEMENTE + 1)
    completa[["id", "fonte", "name", "competencias"]].to_csv(PASTA / "amostra_completa.csv", sep=";", index=False,
                                                             encoding="utf-8-sig")
    itens = [f"### {r.id}\nTítulo: {r.name}\nTexto: {corta(r.texto, 4500)}" for r in completa.itertuples()]
    grava_lotes("completa", itens, TAM_LOTE["completa"], "# Lote de vagas: listar as competências exigidas do candidato")

    # e) experiência nas vagas de nível júnior
    jr = ti[ti["nivel"] == "Júnior"]
    com = jr[jr["pede_experiencia"]].sample(N_EXP_MARCADAS, random_state=SEMENTE)
    sem = jr[~jr["pede_experiencia"]].sample(N_EXP_SEM_MARCA, random_state=SEMENTE)
    pd.concat([com[["id", "fonte", "name"]].assign(grupo="marcada"),
               sem[["id", "fonte", "name"]].assign(grupo="sem_marca")]).to_csv(
        PASTA / "amostra_experiencia.csv", sep=";", index=False, encoding="utf-8-sig")
    itens = [f"### {r.id}\nTítulo: {r.name}\nFrase(s) com experiência: {frases_experiencia(r.texto) or corta(r.texto, 500)}"
             for r in com.itertuples()]
    grava_lotes("experiencia_marcadas", itens, 200, "# Lote: a experiência é exigida, desejável ou oferecida?")
    itens = [f"### {r.id}\nTítulo: {r.name}\nTexto: {corta(r.texto, 2500)}" for r in sem.itertuples()]
    grava_lotes("experiencia_sem_marca", itens, 200, "# Lote: o anúncio exige experiência prévia?")

    # f) requisitos: diploma concluído, graduação em andamento e inglês
    linhas, itens = [], []
    for rot, col, rx in (("Diploma concluído", "exige_diploma_concluido", gupy.RE_DIPLOMA),
                         ("Graduação em andamento", "aceita_cursando", gupy.RE_CURSANDO),
                         ("Inglês", "exige_ingles", gupy.RE_INGLES)):
        com = ti[ti[col].astype(bool)]
        for r in com.sample(N_REQUISITO, random_state=SEMENTE).itertuples():
            tr = trecho_de(r.texto, rx, 260)
            if tr is None:      # diploma pelo campo de escolaridade da Sólides: sem trecho no texto
                continue
            chave = f"{r.id}|{rot}"
            linhas.append({"chave": chave, "id": r.id, "requisito": rot})
            itens.append(f"### {chave}\nRequisito: {rot}\nTítulo da vaga: {r.name}\nTrecho: ...{corta(tr, 700)}...")
    ordem = pd.Series(range(len(itens))).sample(frac=1, random_state=SEMENTE).tolist()
    pd.DataFrame(linhas).to_csv(PASTA / "amostra_requisitos.csv", sep=";", index=False, encoding="utf-8-sig")
    grava_lotes("requisitos", [itens[i] for i in ordem], TAM_LOTE["requisitos"], "# Lote de trechos: o requisito se confirma?")

    (PASTA / "dicionario.md").write_text(
        "# Dicionário de competências do TCC (nome: expressão regular)\n\n## Técnicas\n"
        + "\n".join(f"- {n}: `{rx}`" for n, rx in gupy.HARD.items())
        + "\n\n## Comportamentais\n" + "\n".join(f"- {n}: `{rx}`" for n, rx in gupy.SOFT.items()) + "\n", encoding="utf-8")
    print(rej["estrato"].value_counts().sort_index().to_string())
    print(f"Lotes gravados em {LOTES}: " + ", ".join(sorted(p.stem for p in LOTES.glob("*.md"))))


REGRAS_CORRIGIDAS = ["JavaScript"]   # regras alteradas depois da 1ª rodada: os trechos antigos saem e a regra é medida de novo


def sorteia_experiencia():
    """Refaz só a amostra e os lotes de experiência (a regra foi ampliada depois da primeira leitura)."""
    _, ti = bases()
    ti = textos(ti)
    for velho in list(LOTES.glob("experiencia_*.md")) + list(RESPOSTAS.glob("experiencia_*.csv")):
        velho.rename(velho.with_suffix(velho.suffix + ".regra_antiga"))
    jr = ti[ti["nivel"] == "Júnior"]
    com = jr[jr["pede_experiencia"]].sample(N_EXP_MARCADAS, random_state=SEMENTE)
    sem = jr[~jr["pede_experiencia"]].sample(N_EXP_SEM_MARCA, random_state=SEMENTE)
    pd.concat([com[["id", "fonte", "name"]].assign(grupo="marcada"),
               sem[["id", "fonte", "name"]].assign(grupo="sem_marca")]).to_csv(
        PASTA / "amostra_experiencia.csv", sep=";", index=False, encoding="utf-8-sig")
    itens = [f"### {r.id}\nTítulo: {r.name}\nFrase(s) com experiência: {frases_experiencia(r.texto) or corta(r.texto, 500)}"
             for r in com.itertuples()]
    grava_lotes("experiencia_marcadas", itens, 200, "# Lote: a experiência é exigida, desejável ou oferecida?")
    itens = [f"### {r.id}\nTítulo: {r.name}\nTexto: {corta(r.texto, 4000)}" for r in sem.itertuples()]
    grava_lotes("experiencia_sem_marca", itens, 200, "# Lote: o anúncio exige experiência prévia?")
    print(f"Experiência: {len(com)} marcadas e {len(sem)} sem marca | menção no júnior: {100 * jr['pede_experiencia'].mean():.1f}%")


def amplia_trechos():
    """Mais trechos das competências com precisão abaixo de 80% (8 trechos dão um intervalo largo demais)."""
    _, ti = bases()
    ti = textos(ti)
    tre = pd.read_csv(PASTA / "amostra_trechos.csv", sep=";", dtype=str, encoding="utf-8-sig")
    lidos = tre.merge(respostas("trechos")[["chave", "rotulo"]], on="chave")
    prec = lidos.groupby("competencia")["rotulo"].apply(lambda s: (s.str.strip().str.upper() == "SIM").mean())
    fracas = list(prec[prec < 0.8].index)
    antigos = tre[tre["competencia"].isin(REGRAS_CORRIGIDAS)]
    if len(antigos):
        antigos.to_csv(PASTA / "trechos_regra_antiga.csv", sep=";", index=False, encoding="utf-8-sig")
        tre = tre[~tre["competencia"].isin(REGRAS_CORRIGIDAS)]
    fracas = sorted(set(fracas) | set(REGRAS_CORRIGIDAS))
    linhas, itens = itens_trechos(ti, fracas, TRECHOS_EXTRAS, SEMENTE + 1, set(tre["chave"]))
    primeiro = len(list(LOTES.glob("trechos_*.md"))) + 1
    ordem = pd.Series(range(len(itens))).sample(frac=1, random_state=SEMENTE).tolist()
    grava_lotes("trechos", [itens[i] for i in ordem], 150,
                "# Lote de trechos: decidir se a competência é exigida do candidato", primeiro)
    pd.concat([tre, pd.DataFrame(linhas).assign(rodada=2)]).to_csv(PASTA / "amostra_trechos.csv", sep=";", index=False,
                                                                 encoding="utf-8-sig")
    print(f"{len(itens)} trechos de {', '.join(fracas)} em lotes a partir de trechos_{primeiro:02d}")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - m), min(1.0, c + m))


def respostas(prefixo: str) -> pd.DataFrame:
    partes = [pd.read_csv(p, sep=";", dtype=str, encoding="utf-8-sig").assign(lote=p.stem)
              for p in sorted(RESPOSTAS.glob(f"{prefixo}_*.csv"))]
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=["id", "chave", "rotulo", "justificativa", "lote"])


def ic(k, n, casas=1) -> str:
    lo, hi = wilson(k, n)
    return f"{100 * lo:.{casas}f}–{100 * hi:.{casas}f}"


def resultados():
    linhas, num = [], {}
    resumo = json.loads((AQUI / "saida" / "resumo_pipeline.json").read_text(encoding="utf-8"))
    # a) e b)
    filtro = pd.read_csv(PASTA / "amostra_filtro.csv", sep=";", dtype=str, encoding="utf-8-sig")
    r = respostas("filtro").drop_duplicates("id")
    filtro = filtro.merge(r[["id", "rotulo", "justificativa"]], on="id", how="left")
    filtro["rotulo"] = filtro["rotulo"].str.strip().str.upper()
    tam = pd.read_csv(PASTA / "tamanho_estratos.csv", sep=";", encoding="utf-8-sig").set_index("estrato")["tamanho"]
    perdidas = perdidas_lim = perdidas_lo = perdidas_hi = 0.0
    for e, (desc, _, _) in ESTRATOS.items():
        s = filtro[(filtro["estrato"] == e) & filtro["rotulo"].notna()]
        k, n = int((s["rotulo"] == "TI").sum()), len(s)
        lo, hi = wilson(k, n)
        perdidas += tam[e] * k / n if n else 0
        perdidas_lo, perdidas_hi = perdidas_lo + tam[e] * lo, perdidas_hi + tam[e] * hi
        perdidas_lim += tam[e] * (int((s["rotulo"] != "NAO_TI").sum()) / n) if n else 0
        num[e] = {"tamanho": int(tam[e]), "lidas": n, "ti": k, "limitrofes": int((s["rotulo"] == "LIMITROFE").sum()),
                  "estimativa": round(tam[e] * k / n) if n else None}
        linhas.append({"medida": f"Rejeitadas {e}: {desc}", "tamanho": int(tam[e]), "lidas": n, "TI na leitura": k,
                       "%": round(100 * k / n, 2) if n else None, "IC95%": ic(k, n, 2),
                       "limítrofes": int((s["rotulo"] == "LIMITROFE").sum()),
                       "estimativa de vagas de TI perdidas": round(tam[e] * k / n) if n else None})
    ace = filtro[(filtro["estrato"] == "ACEITA") & filtro["rotulo"].notna()]
    k, n = int((ace["rotulo"] == "TI").sum()), len(ace)
    lim = int((ace["rotulo"] == "LIMITROFE").sum())
    num["aceitas"] = {"lidas": n, "ti": k, "limitrofes": lim, "nao_ti": n - k - lim,
                      "precisao": round(100 * k / n, 1) if n else None, "ic": ic(k, n),
                      "precisao_com_limitrofes": round(100 * (k + lim) / n, 1) if n else None, "ic_com_limitrofes": ic(k + lim, n)}
    linhas.append({"medida": "Aceitas: precisão do filtro (TI)", "lidas": n, "TI na leitura": k,
                   "%": num["aceitas"]["precisao"], "IC95%": ic(k, n), "limítrofes": lim})
    aceitas_total = resumo["ti_antes_das_repetidas"]
    achadas = aceitas_total * (k / n if n else 1)
    revoc = lambda p: round(100 * achadas / (achadas + p), 1)
    num["revocacao_filtro"] = {"perdidas": round(perdidas), "perdidas_min": round(perdidas_lo), "perdidas_max": round(perdidas_hi),
                               "revocacao": revoc(perdidas), "revocacao_min": revoc(perdidas_hi), "revocacao_max": revoc(perdidas_lo),
                               "perdidas_com_limitrofes": round(perdidas_lim), "aceitas_total": aceitas_total}
    linhas.append({"medida": "Revocação estimada do filtro", "estimativa de vagas de TI perdidas": round(perdidas),
                   "%": revoc(perdidas), "IC95%": f"{revoc(perdidas_hi)}–{revoc(perdidas_lo)}",
                   "limítrofes": f"perdidas entre {round(perdidas_lo)} e {round(perdidas_hi)}; "
                                 f"contando limítrofes como TI: {round(perdidas_lim)}"})

    # c)
    tre = pd.read_csv(PASTA / "amostra_trechos.csv", sep=";", dtype=str, encoding="utf-8-sig")
    rt = respostas("trechos").drop_duplicates("chave")
    tre = tre.merge(rt[["chave", "rotulo", "justificativa"]], on="chave", how="left")
    tre["rotulo"] = tre["rotulo"].str.strip().str.upper().replace({"NÃO": "NAO"})
    lidos = tre[tre["rotulo"].notna()]
    por_comp = lidos.groupby(["tipo", "competencia"]).agg(trechos=("rotulo", "size"),
                                                         corretos=("rotulo", lambda s: (s == "SIM").sum())).reset_index()
    por_comp["precisao_%"] = (100 * por_comp["corretos"] / por_comp["trechos"]).round(0)
    por_comp["IC95%"] = [ic(c, t, 0) for c, t in zip(por_comp["corretos"], por_comp["trechos"])]
    primeira = lidos[lidos["rodada"] == "1"]
    k, n = int((primeira["rotulo"] == "SIM").sum()), len(primeira)
    abaixo = por_comp[por_comp["precisao_%"] < 80]
    num["trechos"] = {"lidos": n, "corretos": k, "precisao": round(100 * k / n, 1) if n else None, "ic": ic(k, n),
                      "competencias": int(primeira["competencia"].nunique()),
                      "abaixo_de_80": {r.competencia: {"trechos": int(r.trechos), "corretos": int(r.corretos),
                                                       "precisao": int(r._5), "ic": r._6}
                                       for r in abaixo.itertuples()}}
    for tipo in ("hard", "soft"):
        p1 = primeira[primeira["tipo"] == tipo]
        kk, nn = int((p1["rotulo"] == "SIM").sum()), len(p1)
        num["trechos"][tipo] = {"lidos": nn, "corretos": kk, "precisao": round(100 * kk / nn, 1) if nn else None, "ic": ic(kk, nn)}
    linhas.append({"medida": "Competências: precisão geral dos trechos (1ª rodada)", "lidas": n, "TI na leitura": k,
                   "%": num["trechos"]["precisao"], "IC95%": ic(k, n),
                   "limítrofes": f"{len(abaixo)} competências abaixo de 80%: {', '.join(abaixo['competencia'])}"})

    # d)
    comp = pd.read_csv(PASTA / "amostra_completa.csv", sep=";", dtype=str, encoding="utf-8-sig")
    lidas = respostas("completa").drop_duplicates("id")
    if "competencias_leitura" not in lidas:
        lidas["competencias_leitura"] = None
    comp = comp.merge(lidas[["id", "competencias_leitura"]], on="id", how="left")
    feitas = comp[comp["id"].isin(set(lidas["id"]))].copy()
    feitas["competencias_leitura"] = feitas["competencias_leitura"].fillna("")
    validos = set(gupy.HARD) | set(gupy.SOFT)
    detalhe, cont = [], {"T": [0, 0, 0], "C": [0, 0, 0]}   # concordâncias, só leitura, só regra
    for r_ in feitas.itertuples():
        regra = {c for c in str(r_.competencias if isinstance(r_.competencias, str) else "").split("; ") if c}
        leitura = {c.strip() for c in str(r_.competencias_leitura).split("|") if c.strip() in validos}
        for c in regra | leitura:
            t = "T" if c in gupy.HARD else "C"
            cont[t][0 if c in regra and c in leitura else (1 if c in leitura else 2)] += 1
        detalhe += [{"id": r_.id, "competencia": c, "caso": "leitura encontrou, regra não"} for c in leitura - regra]
        detalhe += [{"id": r_.id, "competencia": c, "caso": "regra encontrou, leitura não"} for c in regra - leitura]
    num["completa"] = {"vagas": len(feitas)}
    for t, rot in (("T", "tecnicas"), ("C", "comportamentais")):
        tp, fn, fp = cont[t]
        num["completa"][rot] = {"concordancias": tp, "so_leitura": fn, "so_regra": fp,
                                "revocacao": round(100 * tp / (tp + fn), 1) if tp + fn else None, "ic_revocacao": ic(tp, tp + fn),
                                "precisao": round(100 * tp / (tp + fp), 1) if tp + fp else None}
        linhas.append({"medida": f"Competências {rot}: revocação (leitura completa de {len(feitas)} vagas)",
                       "%": num["completa"][rot]["revocacao"], "IC95%": ic(tp, tp + fn),
                       "limítrofes": f"concordâncias {tp}, só na leitura {fn}, só na regra {fp}"})

    # e)
    exp = pd.read_csv(PASTA / "amostra_experiencia.csv", sep=";", dtype=str, encoding="utf-8-sig")
    re_ = pd.concat([respostas("experiencia_marcadas"), respostas("experiencia_sem_marca")]).drop_duplicates("id")
    exp = exp.merge(re_[["id", "rotulo", "justificativa"]], on="id", how="left")
    exp["rotulo"] = exp["rotulo"].str.strip().str.upper().replace({"NÃO": "NAO", "DESEJÁVEL": "DESEJAVEL"})
    m, s = exp[(exp["grupo"] == "marcada") & exp["rotulo"].notna()], exp[(exp["grupo"] == "sem_marca") & exp["rotulo"].notna()]
    ti = pd.read_excel(AQUI / "saida" / "vagas_ti_multifontes.xlsx", sheet_name="vagas", usecols=["nivel", "pede_experiencia"])
    taxa = float(ti.loc[ti["nivel"] == "Júnior", "pede_experiencia"].mean())
    if len(m) and len(s):
        ke, ks = int((m["rotulo"] == "EXIGE").sum()), int((s["rotulo"] == "SIM").sum())
        est = taxa * ke / len(m) + (1 - taxa) * ks / len(s)
        num["experiencia"] = {"taxa_mencao_junior": round(100 * taxa, 1), "marcadas": len(m), "contagem": m["rotulo"].value_counts().to_dict(),
                              "exige": ke, "pct_exige": round(100 * ke / len(m), 1), "ic_exige": ic(ke, len(m)),
                              "sem_marca": len(s), "sem_marca_exige": ks, "pct_sem_marca_exige": round(100 * ks / len(s), 1),
                              "ic_sem_marca": ic(ks, len(s)), "estimativa_junior_exige": round(100 * est, 1)}
        linhas.append({"medida": "Experiência no nível júnior: frases marcadas que são exigência", "lidas": len(m),
                       "TI na leitura": ke, "%": num["experiencia"]["pct_exige"], "IC95%": ic(ke, len(m)),
                       "limítrofes": str(num["experiencia"]["contagem"])})
        linhas.append({"medida": "Experiência no nível júnior: vagas sem marca que exigem", "lidas": len(s),
                       "TI na leitura": ks, "%": num["experiencia"]["pct_sem_marca_exige"], "IC95%": ic(ks, len(s)),
                       "limítrofes": f"estimativa de vagas júnior que exigem experiência: {num['experiencia']['estimativa_junior_exige']}%"})

    # f)
    req = pd.read_csv(PASTA / "amostra_requisitos.csv", sep=";", dtype=str, encoding="utf-8-sig")
    rq = respostas("requisitos").drop_duplicates("chave")
    req = req.merge(rq[["chave", "rotulo", "justificativa"]], on="chave", how="left")
    req["rotulo"] = req["rotulo"].str.strip().str.upper().replace({"NÃO": "NAO"})
    num["requisitos"] = {}
    for nome, g in req[req["rotulo"].notna()].groupby("requisito"):
        k, n = int((g["rotulo"] == "SIM").sum()), len(g)
        num["requisitos"][nome] = {"lidos": n, "corretos": k, "precisao": round(100 * k / n, 1), "ic": ic(k, n)}
        linhas.append({"medida": f"Requisito: {nome}", "lidas": n, "TI na leitura": k, "%": round(100 * k / n, 1), "IC95%": ic(k, n)})

    res = pd.DataFrame(linhas)
    destino = PASTA / "resultados_validacao_ia.xlsx"
    with pd.ExcelWriter(destino, engine="openpyxl") as w:
        res.to_excel(w, sheet_name="resumo", index=False)
        filtro[filtro["rotulo"].isin(["TI", "LIMITROFE"]) & (filtro["estrato"] != "ACEITA")].to_excel(
            w, sheet_name="rejeitadas_lidas_como_TI", index=False)
        ace[ace["rotulo"] != "TI"].to_excel(w, sheet_name="aceitas_lidas_como_nao_TI", index=False)
        por_comp.sort_values("precisao_%").to_excel(w, sheet_name="precisao_por_competencia", index=False)
        lidos[lidos["rotulo"] != "SIM"].to_excel(w, sheet_name="trechos_discordantes", index=False)
        pd.DataFrame(detalhe, columns=["id", "competencia", "caso"]).to_excel(w, sheet_name="revocacao_discordancias", index=False)
        exp.to_excel(w, sheet_name="experiencia", index=False)
        req.to_excel(w, sheet_name="requisitos", index=False)
    (PASTA / "resultados_validacao_ia.json").write_text(json.dumps(num, ensure_ascii=False, indent=1), encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 90)
    print(res.to_string(index=False))
    print(f"\nSalvo: {destino}")


if __name__ == "__main__":
    if "--resultados" in sys.argv:
        resultados()
    elif "--ampliar-trechos" in sys.argv:
        amplia_trechos()
    elif "--experiencia" in sys.argv:
        sorteia_experiencia()
    else:
        sorteia()
