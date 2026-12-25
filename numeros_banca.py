"""Números complementares pedidos na revisão crítica do texto (saida/numeros_banca.json).
Lê a base final e o catálogo em cache; não altera nenhum resultado, só acrescenta recortes."""
import json
import re
from pathlib import Path

import pandas as pd

import coleta_vagas_gupy as regras

AQUI = Path(__file__).parent
v = pd.read_excel(AQUI / "saida" / "vagas_ti_multifontes.xlsx", sheet_name="vagas")
N = json.loads((AQUI / "saida" / "numeros_tcc.json").read_text(encoding="utf-8"))
n = len(v)
pct = lambda a, b: round(100 * a / b, 1) if b else None
B = {}

# 1. InfoJobs: anúncios do catálogo sem descrição
cat = pd.read_pickle(AQUI / "saida" / "cache_catalogo.pkl")
ij = cat[cat["fonte"].astype(str).str.lower().str.contains("infojobs")]
sem = ij["description"].fillna("").astype(str).str.strip().str.len() < 30
B["infojobs"] = {"catalogo": len(ij), "sem_descricao": int(sem.sum()), "pct_sem_descricao": pct(sem.sum(), len(ij))}
vij = v[v["fonte"] == "InfoJobs"]
B["infojobs"]["base_sem_descricao"] = int((vij["description"].fillna("").astype(str).str.strip().str.len() < 30).sum())
del cat

# 2. idade dos anúncios (Gupy e Sólides)
dias = (pd.Timestamp("2026-10-24", tz="UTC") - pd.to_datetime(v["publishedDate"], errors="coerce", utc=True, format="mixed")).dt.days
B["idade"] = {}
for f in ("Gupy", "Sólides", "InfoJobs", "Catho"):
    d = dias[v["fonte"] == f].dropna()
    B["idade"][f] = {"com_data": len(d), "ate_30": pct((d <= 30).sum(), len(d)), "ate_90": pct((d <= 90).sum(), len(d)),
                     "mais_365": pct((d > 365).sum(), len(d))}

# 3. graduação: vagas em que a menção vem só do campo de escolaridade da Sólides
so_campo = v["exige_diploma"] & ~v["exige_diploma_concluido"] & ~v["aceita_cursando"]
B["graduacao"] = {"sem_dizer": int(so_campo.sum()), "sem_dizer_solides": int((so_campo & (v["fonte"] == "Sólides")).sum()),
                  "sem_dizer_com_campo": int((so_campo & v["solides_escolaridade"].notna()).sum()),
                  "pct_so_texto": pct((v["exige_diploma"] & ~so_campo).sum(), n),
                  "pct_so_texto_solides": pct((v["exige_diploma"] & ~so_campo & (v["fonte"] == "Sólides")).sum(), (v["fonte"] == "Sólides").sum())}

# 4. efeito do maior anunciante
nome = N["maior_anunciante"]["nome"]
m = v["careerPageName"] == nome
s = v[~m]
inf = v["modelo_trabalho"] != "Não informado"
B["sem_maior"] = {
    "anuncios": int(m.sum()), "fontes": sorted(v.loc[m, "fonte"].unique()), "ufs": sorted(v.loc[m, "uf"].dropna().unique()),
    "modelos": sorted(v.loc[m, "modelo_trabalho"].unique()), "ingles_dele": pct(v.loc[m, "exige_ingles"].sum(), m.sum()),
    "ingles": pct(s["exige_ingles"].sum(), len(s)),
    "ingles_catho": pct(s.loc[s["fonte"] == "Catho", "exige_ingles"].sum(), (s["fonte"] == "Catho").sum()),
    "ingles_junior": pct(s.loc[s["nivel"] == "Júnior", "exige_ingles"].sum(), (s["nivel"] == "Júnior").sum()),
    "ingles_especialista": pct(s.loc[s["nivel"] == "Especialista/Liderança", "exige_ingles"].sum(), (s["nivel"] == "Especialista/Liderança").sum()),
    "sp": pct((s["uf"] == "SP").sum(), len(s)), "sudeste": pct((s["regiao"] == "Sudeste").sum(), len(s)),
    "experiencia": pct(s["pede_experiencia"].sum(), len(s)),
    "remoto_se_contado": pct((v["modelo_trabalho"] == "Remoto").sum() + m.sum(), inf.sum() + m.sum()),
}

# 5. Redes: quanto cita TCP/IP e quanto sobra sem as listas de cursos
dic = next(d for d in vars(regras).values() if isinstance(d, dict) and "Redes (TCP/IP)" in d)
re_redes = re.compile(dic["Redes (TCP/IP)"], re.I)
tem = v["competencias"].fillna("").str.contains("Redes (TCP/IP)", regex=False)
texto = (v["name"].fillna("") + " \n " + v["description"].fillna("")).str.lower()
meu = texto.str.contains(re_redes)
B["redes"] = {"vagas": int(tem.sum()), "pct": pct(tem.sum(), n), "reproduzido": int(meu.sum()),
              "cita_tcpip": pct(texto[tem].str.contains(r"tcp\s*/\s*ip").sum(), tem.sum())}

# 6. vagas de entrada e sem nível, por plataforma
ENTRADA = ["Aprendiz", "Estágio", "Trainee", "Júnior"]
B["por_fonte"] = {}
for f in ("Gupy", "Sólides", "InfoJobs", "Catho"):
    x = v[v["fonte"] == f]
    com = x[x["nivel"] != "Não informado"]
    B["por_fonte"][f] = {"entrada_com_nivel": pct(com["nivel"].isin(ENTRADA).sum(), len(com)),
                         "sem_nivel": pct((x["nivel"] == "Não informado").sum(), len(x))}

# 7. Alagoas
al = v[v["uf"] == "AL"]
B["alagoas"] = {"n": len(al), "modelos": al["modelo_trabalho"].value_counts().to_dict(),
                "maceio": int(al["city"].fillna("").str.contains("Macei", case=False).sum())}

# 8. intervalo da estimativa de exigência de experiência no nível júnior
E = N["validacao"]["experiencia"]
lo1, hi1 = [float(x) for x in E["ic_exige"].replace(",", ".").split("–")]
lo2, hi2 = [float(x) for x in E["ic_sem_marca"].replace(",", ".").split("–")]
t = E["taxa_mencao_junior"] / 100
B["experiencia"] = {"min": round(t * lo1 + (1 - t) * lo2), "max": round(t * hi1 + (1 - t) * hi2)}

# 9. revocação contando os limítrofes como vagas de TI dos dois lados
R, A = N["validacao"]["revocacao_filtro"], N["validacao"]["aceitas"]
certas = R["aceitas_total"] * A["precisao_com_limitrofes"] / 100
B["revocacao_com_limitrofes"] = round(100 * certas / (certas + R["perdidas_com_limitrofes"]))
B["perdidas_estratos_maiores"] = N["validacao"]["R3"]["estimativa"] + N["validacao"]["R4"]["estimativa"]
B["anuncios_ti_estratos_maiores"] = N["validacao"]["R3"]["ti"] + N["validacao"]["R4"]["ti"]

(AQUI / "saida" / "numeros_banca.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(B, ensure_ascii=False, indent=1))
