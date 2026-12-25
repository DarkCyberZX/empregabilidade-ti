"""
Calcula todos os números citados no texto do TCC (coleta de 24/10/2026) e grava saida/numeros_tcc.json.

O gerador do texto (texto/gera_tcc.py) lê esse arquivo, de modo que nenhum número do texto é digitado à mão.

Uso:     python numeros_tcc.py
Entrada: saida/vagas_ti_multifontes.xlsx, saida/analises_complementares.xlsx, saida/resumo_pipeline.json,
         revisao/excecoes_todas.csv, validacao/ia/resultados_validacao_ia.json (se existir) e os catálogos de 24/10
Saída:   saida/numeros_tcc.json
"""
import json
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
ENTRADA = AQUI.parent / "saida" / "coleta_2026-10-24"
ENTRADA_NIVEIS = ["Aprendiz", "Estágio", "Trainee", "Júnior"]
GRUPOS_NIVEL = {"Estágio/Trainee": ["Aprendiz", "Estágio", "Trainee"], "Júnior": ["Júnior"], "Pleno": ["Pleno"],
                "Sênior": ["Sênior"], "Especialista/Liderança": ["Especialista/Liderança"]}
ORDEM_NIVEL = ["Estágio", "Aprendiz", "Trainee", "Júnior", "Pleno", "Sênior", "Especialista/Liderança", "Não informado"]
FONTES = ["Gupy", "Sólides", "InfoJobs", "Catho"]
ESTADO = {"SP": "São Paulo", "MG": "Minas Gerais", "RJ": "Rio de Janeiro", "ES": "Espírito Santo", "PR": "Paraná",
          "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "CE": "Ceará", "BA": "Bahia", "PE": "Pernambuco"}


def pct(parte, total, casas=1):
    return round(100 * parte / total, casas) if total else 0.0


def carrega():
    x = pd.ExcelFile(SAIDA / "vagas_ti_multifontes.xlsx")
    v = x.parse("vagas")
    comp = x.parse("competencias")
    fam = pd.read_excel(SAIDA / "analises_complementares.xlsx", sheet_name="familia_por_vaga")[["id", "familia"]]
    v = v.merge(fam, on="id", how="left")
    tipo = dict(zip(comp["competencia"], comp["tipo"].str.startswith("Técnica")))
    v["lista"] = v["competencias"].fillna("").map(lambda s: [c.strip() for c in s.split(";") if c.strip()])
    for c in tipo:
        v["c::" + c] = v["lista"].map(lambda l, c=c: c in l)
    v["entrada"] = v["nivel"].isin(ENTRADA_NIVEIS)
    v["com_nivel"] = v["nivel"] != "Não informado"
    return v, comp, tipo


def tem(v, c):
    return v["c::" + c]


def main():
    v, comp, tipo = carrega()
    n = len(v)
    N = {"total": n}
    resumo = json.loads((SAIDA / "resumo_pipeline.json").read_text(encoding="utf-8"))
    N["pipeline"] = resumo
    tecnicas = [c for c, t in tipo.items() if t]
    comportamentais = [c for c, t in tipo.items() if not t]
    N["dicionario"] = {"tecnicas": len(tecnicas), "comportamentais": len(comportamentais), "total": len(tipo)}

    # ---------- base e coleta
    N["por_fonte"] = {f: int((v["fonte"] == f).sum()) for f in FONTES}
    cob = pd.read_csv(ENTRADA / "cobertura_coleta.csv", sep=";", encoding="utf-8-sig")
    br = cob[cob["fatia"].str.startswith("BRASIL")].iloc[0]
    N["gupy_cobertura"] = {"api": int(br["total_api"]), "coletado": int(br["coletado"]), "pct": pct(br["coletado"], br["total_api"])}
    catho = pd.read_csv(ENTRADA / "catalogo_catho.csv.gz", sep=";", low_memory=False, usecols=["id", "posicoes", "description"])
    N["catho"] = {"anuncios": len(catho), "posicoes": int(catho["posicoes"].fillna(0).sum()), "contador_site": 1582704,
                  "sem_descricao": int((catho["description"].fillna("").str.len() == 0).sum())}
    N["catho"]["dif_pct"] = pct(abs(N["catho"]["posicoes"] - N["catho"]["contador_site"]), N["catho"]["contador_site"])
    ij = pd.read_csv(ENTRADA / "catalogo_infojobs.csv.gz", sep=";", low_memory=False, usecols=["id", "infojobs_area_ti", "type"])
    ids_pre = pd.read_csv(SAIDA / "ids_ti_antes_das_repetidas.csv", dtype=str)
    aceitas_ij = set(ids_pre.loc[ids_pre["fonte"] == "InfoJobs", "id"])
    area = ij["infojobs_area_ti"].fillna(False).astype(str).str.lower().isin(["true", "1", "sim"])
    N["infojobs_area"] = {"na_area": int(area.sum()), "aceitas_na_area": int((area & ij["id"].astype(str).isin(aceitas_ij)).sum()),
                          "aceitas_total": len(aceitas_ij),
                          "aceitas_fora_da_area": int((~area & ij["id"].astype(str).isin(aceitas_ij)).sum())}
    N["infojobs_area"]["pct_aceitas"] = pct(N["infojobs_area"]["aceitas_na_area"], N["infojobs_area"]["na_area"])
    jornada = ij.loc[ij["id"].astype(str).isin(set(v.loc[v["fonte"] == "InfoJobs", "id"].astype(str))), "type"].fillna("").str.lower()
    N["infojobs_jornada_completa"] = pct(jornada.str.contains("completa").sum(), len(jornada))

    exc = pd.read_csv(AQUI / "revisao" / "excecoes_todas.csv", sep=";", encoding="utf-8-sig", dtype=str)
    lot = exc["lote"].str.split("_").str[0]
    N["revisao"] = {
        "titulos_aceitos_lidos": sum(1 for p in (AQUI / "revisao" / "lotes").glob("aceitos_*.txt") for _ in open(p, encoding="utf-8")) - 6,
        "titulos_rejeitados_lidos": sum(1 for p in (AQUI / "revisao" / "lotes").glob("rejeitados_*.txt") for _ in open(p, encoding="utf-8")) - 7,
        "aceitos_nao_ti": int(((lot == "aceitos") & (exc["veredito"] == "NAO_TI")).sum()),
        "aceitos_limitrofes": int(((lot == "aceitos") & (exc["veredito"] == "LIMITROFE")).sum()),
        "rejeitados_ti": int(((lot == "rejeitados") & (exc["veredito"] == "TI")).sum()),
        "rejeitados_limitrofes": int(((lot == "rejeitados") & (exc["veredito"] == "LIMITROFE")).sum()),
        "anuncios_retirados": resumo["revisao"].get("retirados"), "anuncios_incluidos": resumo["revisao"].get("incluidos"),
    }

    # datas de publicação
    pub = pd.to_datetime(v["publishedDate"], errors="coerce", utc=True).dt.tz_localize(None)
    dias = (pd.Timestamp("2026-10-24 23:59") - pub).dt.days
    N["publicacao"] = {f: {"com_data": int(pub[v["fonte"] == f].notna().sum()),
                           "ate_30": pct((dias[v["fonte"] == f] <= 30).sum(), pub[v["fonte"] == f].notna().sum()),
                           "ate_90": pct((dias[v["fonte"] == f] <= 90).sum(), pub[v["fonte"] == f].notna().sum())} for f in FONTES}
    com_data = pub.notna()
    N["publicacao"]["todas"] = {"com_data": int(com_data.sum()), "pct_com_data": pct(com_data.sum(), n),
                                "ate_30": pct((dias <= 30).sum(), com_data.sum()), "ate_90": pct((dias <= 90).sum(), com_data.sum())}

    alerta = v["alerta"].fillna("")
    N["alertas"] = {"sem_secoes": int(alerta.str.contains("sem seções").sum()), "descricao_curta": int(alerta.str.contains("descrição curta").sum()),
                    "pela_descricao": int((v["criterio_ti"].str.startswith("descrição")).sum()),
                    "pela_revisao": int(v["criterio_ti"].str.contains("revisão").sum())}
    N["alertas"]["pct_sem_secoes"] = pct(N["alertas"]["sem_secoes"], n)
    N["solides_hard_skills_pct"] = pct(v.loc[v["fonte"] == "Sólides", "solides_hard_skills"].fillna("").ne("").sum(), N["por_fonte"]["Sólides"])
    N["descricao_mediana"] = {f: int(v.loc[v["fonte"] == f, "description"].fillna("").str.len().median()) for f in FONTES}
    N["repetidas_entre"] = v.loc[v["n_fontes"] > 1, "fontes"].value_counts().to_dict()

    # repetidas dentro da mesma plataforma e anúncios-modelo
    g = v.assign(t=v["name"].str.lower().str.strip(), e=v["careerPageName"].fillna("").str.lower().str.strip(),
                 c=v["city"].fillna("").str.lower().str.strip())
    grupos = g[g["e"] != ""].groupby(["fonte", "t", "e", "c"]).size()
    extras = int((grupos[grupos > 1] - 1).sum())
    primeira = ~g.duplicated(["fonte", "t", "e", "c"]) | (g["e"] == "")
    s = v[primeira]
    N["repetidas_internas"] = {"grupos": int((grupos > 1).sum()), "extras": extras, "pct": pct(extras, n),
                               "redes_sem": pct(tem(s, "Redes (TCP/IP)").sum(), len(s)), "graduacao_sem": pct(s["exige_diploma"].sum(), len(s)),
                               "comunicacao_sem": pct(tem(s, "Comunicação").sum(), len(s))}
    emp = v["careerPageName"].fillna("").str.upper()
    maior = emp[emp != ""].value_counts()
    maior = maior[~maior.index.str.contains("CONFIDEN")]
    N["maior_anunciante"] = {"nome": maior.index[0], "anuncios": int(maior.iloc[0]), "pct": pct(maior.iloc[0], n)}
    sem_maior = v[emp != maior.index[0]]
    taxa = lambda d, cs: pd.Series({c: 100 * tem(d, c).mean() for c in cs})
    N["maior_anunciante"]["spearman_sem"] = round(float(taxa(v, list(tipo)).corr(taxa(sem_maior, list(tipo)), method="spearman")), 3)
    N["maior_anunciante"]["remoto_informado_sem"] = pct((sem_maior["modelo_trabalho"] == "Remoto").sum(), (sem_maior["modelo_trabalho"] != "Não informado").sum())

    # ---------- competências
    cont = {c: int(tem(v, c).sum()) for c in tipo}
    rank_t = sorted(tecnicas, key=lambda c: -cont[c])
    rank_c = sorted(comportamentais, key=lambda c: -cont[c])
    N["comp"] = {c: {"vagas": cont[c], "pct": pct(cont[c], n), "tipo": "T" if tipo[c] else "C"} for c in tipo}
    N["rank_tecnicas"], N["rank_comportamentais"] = rank_t, rank_c
    N["rank_geral"] = sorted(tipo, key=lambda c: -cont[c])
    N["comp_por_fonte"] = {f: {c: pct(tem(v[v["fonte"] == f], c).sum(), N["por_fonte"][f]) for c in tipo} for f in FONTES}
    N["rank_tecnicas_por_fonte"] = {f: sorted(tecnicas, key=lambda c: -N["comp_por_fonte"][f][c])[:5] for f in FONTES}
    N["sem_tecnica"] = {"vagas": int((v["qtd_hard"] == 0).sum()), "pct": pct((v["qtd_hard"] == 0).sum(), n)}
    N["sem_comportamental"] = {"vagas": int((v["qtd_soft"] == 0).sum()), "pct": pct((v["qtd_soft"] == 0).sum(), n)}
    N["com_comportamental_pct"] = pct((v["qtd_soft"] > 0).sum(), n)
    mh, ms = int(v["qtd_hard"].sum()), int(v["qtd_soft"].sum())
    N["mencoes"] = {"tecnicas": mh, "comportamentais": ms, "total": mh + ms, "pct_tecnicas": pct(mh, mh + ms), "pct_comportamentais": pct(ms, mh + ms),
                    "media_tecnicas": round(v["qtd_hard"].mean(), 1), "media_comportamentais": round(v["qtd_soft"].mean(), 1)}

    # ---------- formação, inglês e experiência
    def bloco(d):
        m = len(d)
        return {"n": m, "graduacao": pct(d["exige_diploma"].sum(), m), "concluido": pct(d["exige_diploma_concluido"].sum(), m),
                "cursando": pct(d["aceita_cursando"].sum(), m), "ingles": pct(d["exige_ingles"].sum(), m),
                "experiencia": pct(d["pede_experiencia"].sum(), m), "tecnicas": round(d["qtd_hard"].mean(), 1) if m else 0,
                "comportamentais": round(d["qtd_soft"].mean(), 1) if m else 0,
                "entrada_com_nivel": pct(d["entrada"].sum(), d["com_nivel"].sum()),
                "remoto_informado": pct((d["modelo_trabalho"] == "Remoto").sum(), (d["modelo_trabalho"] != "Não informado").sum()),
                "presencial_informado": pct((d["modelo_trabalho"] == "Presencial").sum(), (d["modelo_trabalho"] != "Não informado").sum()),
                "pj_informado": pct((d["vinculo"] == "PJ").sum(), (d["vinculo"] != "Não informado").sum())}
    N["geral"] = bloco(v)
    N["geral"]["sem_dizer"] = round(N["geral"]["graduacao"] - N["geral"]["concluido"] - N["geral"]["cursando"], 1)
    N["por_nivel"] = {k: bloco(v[v["nivel"] == k]) for k in ORDEM_NIVEL}
    N["por_grupo_nivel"] = {k: bloco(v[v["nivel"].isin(ns)]) for k, ns in GRUPOS_NIVEL.items()}
    N["por_fonte_bloco"] = {f: bloco(v[v["fonte"] == f]) for f in FONTES}
    ent = v[v["entrada"]]
    N["entrada"] = bloco(ent)
    N["entrada"]["pct_total"] = pct(len(ent), n)
    N["entrada"]["pct_com_nivel"] = pct(len(ent), v["com_nivel"].sum())
    N["entrada"]["top_tecnicas"] = [(c, pct(tem(ent, c).sum(), len(ent))) for c in sorted(tecnicas, key=lambda c: -tem(ent, c).sum())[:5]]
    N["entrada"]["comunicacao"] = pct(tem(ent, "Comunicação").sum(), len(ent))
    vi = ent[ent["vinculo"] != "Não informado"]
    N["entrada"]["estagio_vinculo"] = pct((vi["vinculo"] == "Estágio").sum(), len(vi))

    # ---------- nível
    niv = v["nivel"].value_counts()
    com_nivel = int(v["com_nivel"].sum())
    N["nivel"] = {k: {"vagas": int(niv.get(k, 0)), "pct": pct(niv.get(k, 0), n),
                      "pct_com_nivel": pct(niv.get(k, 0), com_nivel) if k != "Não informado" else None} for k in ORDEM_NIVEL}
    N["nivel_origem"] = v["origem_nivel"].value_counts().to_dict()
    N["nivel_com"] = com_nivel
    sn = v[~v["com_nivel"]]
    aux = r"\b(?:auxiliar|assistente|operador|atendente)"
    N["sem_nivel"] = {"n": len(sn), "auxiliares": int(sn["name"].str.contains(aux, case=False).sum()),
                      "tecnicos": int(sn["name"].str.contains(r"\bt[eé]cnic", case=False).sum())}
    N["sem_nivel"]["pct_auxiliares"] = pct(N["sem_nivel"]["auxiliares"], len(sn))
    N["sem_nivel"]["pct_tecnicos"] = pct(N["sem_nivel"]["tecnicos"], len(sn))
    cn = v[v["com_nivel"] & v["name"].str.contains(aux, case=False)]
    N["sem_nivel"]["auxiliares_com_nivel_entrada"] = pct(cn["entrada"].sum(), len(cn))
    N["sem_nivel"]["auxiliares_com_nivel_n"] = len(cn)

    # ---------- localização, modelo e contratação
    reg = v["regiao"].value_counts()
    N["regiao"] = {k: {"vagas": int(x), "pct": pct(x, n)} for k, x in reg.items()}
    uf = v["uf"].value_counts()
    N["uf"] = {k: {"vagas": int(x), "pct": pct(x, n)} for k, x in uf.items()}
    N["estado_nome"] = ESTADO
    sem_uf = v[v["uf"] == "—"]
    N["sem_uf"] = {"n": len(sem_uf), "pct": pct(len(sem_uf), n), "remotas": int((sem_uf["modelo_trabalho"] == "Remoto").sum()),
                   "pct_remotas": pct((sem_uf["modelo_trabalho"] == "Remoto").sum(), len(sem_uf))}
    mod = v["modelo_trabalho"].value_counts()
    inf = int(n - mod.get("Não informado", 0))
    N["modelo"] = {k: {"vagas": int(x), "pct_total": pct(x, n), "pct_informado": pct(x, inf) if k != "Não informado" else None}
                   for k, x in mod.items()}
    N["modelo_informado"] = inf
    N["modelo_nao_informado_por_fonte"] = v[v["modelo_trabalho"] == "Não informado"]["fonte"].value_counts().to_dict()
    vin = v[v["vinculo"] != "Não informado"]["vinculo"].value_counts()
    N["vinculo"] = {k: {"vagas": int(x), "pct": pct(x, vin.sum())} for k, x in vin.items()}
    N["vinculo_informado"] = int(vin.sum())
    N["vinculo_nao_informado"] = int(n - vin.sum())
    N["vinculo_nao_informado_por_fonte"] = v[v["vinculo"] == "Não informado"]["fonte"].value_counts().to_dict()
    N["vinculo_informado_por_fonte"] = v[v["vinculo"] != "Não informado"]["fonte"].value_counts().to_dict()
    sb = v[v["vinculo"] != "Banco de talentos"]
    N["sem_banco"] = {"retirados": int(n - len(sb)), "redes": pct(tem(sb, "Redes (TCP/IP)").sum(), len(sb)),
                      "graduacao": pct(sb["exige_diploma"].sum(), len(sb)), "comunicacao": pct(tem(sb, "Comunicação").sum(), len(sb))}

    # ---------- competências por nível
    top12 = rank_t[:12]
    N["tab_nivel_comp"] = {c: {k: pct(tem(v[v["nivel"].isin(ns)], c).sum(), v["nivel"].isin(ns).sum()) for k, ns in GRUPOS_NIVEL.items()}
                           for c in top12 + rank_c}
    N["top12_tecnicas"] = top12
    for k, ns in GRUPOS_NIVEL.items():
        d = v[v["nivel"].isin(ns)]
        N["por_grupo_nivel"][k]["top_tecnica"] = max(tecnicas, key=lambda c: tem(d, c).sum())
        N["por_grupo_nivel"][k]["top3_geral"] = [(c, pct(tem(d, c).sum(), len(d))) for c in sorted(tipo, key=lambda c: -tem(d, c).sum())[:3]]

    # ---------- famílias, pares, região e plataformas (planilha de análises complementares)
    x = pd.ExcelFile(SAIDA / "analises_complementares.xlsx")
    N["familias"] = x.parse("familias").to_dict("records")
    fam_bloco = {f: bloco(v[v["familia"] == f]) for f in v["familia"].dropna().unique()}
    N["familias_bloco"] = fam_bloco
    co = x.parse("coocorrencia")
    N["pares_frequentes"] = co.nlargest(7, "vagas com as duas").to_dict("records")
    N["pares_lift"] = co[~co.index.isin(co.nlargest(7, "vagas com as duas").index)].nlargest(5, "lift").to_dict("records")
    N["regional"] = x.parse("regional").to_dict("records")
    N["regional_bloco"] = {r_: bloco(v[v["regiao"] == r_]) for r_ in ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]}
    rem = v[v["modelo_trabalho"] == "Remoto"]
    N["regional_bloco"]["Remotas"] = bloco(rem)
    N["ufs_nordeste"] = x.parse("ufs_nordeste").to_dict("records")
    al = v[v["uf"] == "AL"]
    N["alagoas"] = {"n": len(al), "pct": pct(len(al), n, 2), "modelo": al["modelo_trabalho"].value_counts().to_dict(),
                    "familias": al["familia"].value_counts().to_dict(), "cidades": al["city"].value_counts().to_dict(),
                    "niveis": al["nivel"].value_counts().to_dict(), "remotas_por_vaga_al": round(len(rem) / len(al)) if len(al) else None}
    fr = x.parse("familias_por_regiao").set_index("familia")
    N["familias_por_regiao"] = {c: fr[c].to_dict() for c in fr.columns}
    for f in ("Gupy",):
        d = v[v["fonte"] == f]
        N["so_gupy_regiao"] = {r_: bloco(d[d["regiao"] == r_]) for r_ in ["Nordeste", "Sudeste"]}
    corr = x.parse("consistencia_plataformas")
    N["consistencia"] = corr.to_dict("records")
    N["consistencia_resumo"] = {"spearman_min": float(corr.iloc[:, 1].min()), "spearman_max": float(corr.iloc[:, 1].max()),
                                "top10_min": int(corr.iloc[:, 2].min()), "top10_max": int(corr.iloc[:, 2].max())}
    top10 = {f: set(sorted(tipo, key=lambda c: -N["comp_por_fonte"][f][c])[:10]) for f in FONTES}
    N["top10_em_todas"] = [c for c in N["rank_geral"] if all(c in top10[f] for f in FONTES)]

    val = AQUI / "validacao" / "ia" / "resultados_validacao_ia.json"
    if val.exists():
        N["validacao"] = json.loads(val.read_text(encoding="utf-8"))
    est = SAIDA / "estabilidade.json"
    if est.exists():
        N["estabilidade"] = json.loads(est.read_text(encoding="utf-8"))

    (SAIDA / "numeros_tcc.json").write_text(json.dumps(N, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"Salvo: {SAIDA / 'numeros_tcc.json'}")
    print("Total:", n, N["por_fonte"], "| técnicas:", [(c, N['comp'][c]['pct']) for c in rank_t[:8]])
    print("Comportamentais:", [(c, N['comp'][c]['pct']) for c in rank_c[:5]])
    print("Geral:", N["geral"], "| entrada:", N["entrada"]["pct_total"], N["entrada"]["pct_com_nivel"])
    print("Modelo:", N["modelo"], "| vínculo:", N["vinculo"])


if __name__ == "__main__":
    main()
