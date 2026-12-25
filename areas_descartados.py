"""Para onde foram os anúncios que não são de TI: classifica, pelo título, os anúncios do catálogo que ficaram fora
da base, em grandes áreas de atuação. É uma descrição aproximada, por palavras-chave (a primeira regra que casa vale),
usada apenas para caracterizar o que foi descartado; nenhum resultado do trabalho depende dela.

Uso:   python areas_descartados.py            (grava saida/areas_descartados.json)
       python areas_descartados.py --ver      (mostra também os títulos sem área e uma amostra para conferência)
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"

# (área, expressão sobre o título em minúsculas, com acentos); a ordem é a prioridade. São as regras conferidas por
# leitura de duas amostras de 2.000 anúncios (100 por área) em 29/11/2026: ver validacao/areas_descartados/.
AREAS = [
    # Revisão de 29/11/2026: 100 títulos sorteados de cada área foram conferidos por leitura (confere_areas.py), e a
    # ordem e as palavras abaixo corrigem os erros encontrados (ex.: "monitoramento" em Educação, "mecânico automotivo"
    # em Manutenção, "consultor" solto em Vendas, cargo genérico engolindo títulos que dizem a área).
    ("Limpeza, conservação, segurança patrimonial e serviços gerais", r"limpeza|servi[cç]os? gerais|zelador|porteiro|portaria|vigilante|\bvigia\b|seguran[cç]a (?:patrimonial|privada|pessoal)|monitoramento|\bcftv\b|controlador de acesso|bombeiro civil|brigadista|jardin|faxin|higieniza|lavador(?! de ve)|lavanderia|rouparia|dom[eé]stic|do lar\b|limpador|ro[cç]adeira|facilities|auxiliar geral|asseio|\bgari\b|varri[cç]|bab[aá]\b|caseiro|piscineiro|dedetiz|coletor|passadeir|diarist|arrumadeir|governant|controlador de pragas|sepultador|ascensorist"),
    ("Saúde, bem-estar e beleza", r"enferm|m[eé]dic|farm[aá]c|fisioter|nutri|psic[oó]log|odonto|dentist|fonoaud|radiolog|biom[eé]d|cuidador|hospital|cl[ií]nic|sa[uú]de|veterin|laborat|terapeut|terapia|massoterap|massagist|maqueir|esteticist|barbeir|cabeleir|manicure|podolog|socorrist|instrumentador|t[eé]cnic\w* (?:de |em )?(?:enferm|radiol|farm|an[aá]lises)|acupunt|optometr|flebotom|aplicador\w* de laser|ambul[aâ]ncia|gin[aá]stica|tosador|banhista|[oó]tica\b|pilates|personal|educa[cç][aã]o f[ií]sica|educador f[ií]sico|academia|muscula|nata[cç][aã]o|spinning|aqu[aá]tic|spa\b"),
    ("Educação", r"professor|docente|educador|pedag[oó]g|\bmonitor(?:a|es)?\b|instrutor|tutor|coordenador\w* de curso|ensino(?! m[eé]dio| superior| t[eé]cnico)|escola|berç[aá]rio|auxiliar de (?:sala|classe)|bibliotec"),
    ("Alimentação, hotelaria e eventos", r"cozinh|cozinheir|gar[cç]om|gar[cç]onete|chef\b|confeit|copeir|camareir|barista|barman|bartender|lanchonete|cafeteria|restaurante|hotel|churrasq|pizzai|sushi|chapeiro|cumim|padari|panifica|padeir|a[cç]ougu|maitre|ma[iî]tre|sommelier|steward|eventos|buffet|recrea|nutri[cç][aã]o|salgad|saladeir|peixeir|forneir|merendeir|esfih|hostess|sorveteir|pasteleir|assador|doceir|manipulador de alimentos|mordomo|\busher\b|a&b|alimentos e bebidas|habib|(?:atendente|supervisor\w*) de delivery|andares\b"),
    ("Varejo e lojas", r"\bloja|operador\w*(?:\s*\(a\))? de (?:caixa|cart[oõ]es|mercearia)|caixa\b|repositor|reposi[cç][aã]o|balconista|frente de loja|fiscal de (?:loja|caixa)|empacotador|hortifruti|\bflv\b|frios|mercearia|perec[ií]veis|preven[cç][aã]o (?:de|e) perdas|cliente oculto|atacad|supermercado|mercado\b|drogaria|farm[aá]cia|vitrin|visual merchand|fiscal de preven"),
    ("Recursos humanos", r"\brh\b|recursos humanos|departamento pessoal|\bdp\b|recrut|sele[cç][aã]o|gente e gest|pessoas e cultura|\bdho\b|folha de pagamento|treinamento e desenvolvimento|\bt&d\b|(?:analista|assistente) de benef[ií]cios|payroll"),
    ("Administrativo, financeiro, contábil e jurídico", r"administrativ|administra[cç][aã]o|administrador|escrit[oó]rio|financeir|cont[aá]b|contador|contas a (?:pagar|receber)|presta[cç][aã]o de contas|controladoria|controller|custos?\b|fiscal|faturamento|faturista|cobran[cç]a|cr[eé]dito|tesour|compras|comprador|suprimentos|licita|contratos|secret[aá]ri|assistente executiv|jur[ií]dic|advogad|direito|compliance|patente|escritur|or[cç]amentista|auditor|cadastro|planejamento|tribut|\bbanc[aá]ri|seguros|cart[oó]rio|despachante(?! de ve)|paralegal|back ?office|accounting"),
    ("Vendas e comercial", r"vend|ventas|comercial|commercial|consultor\w*(?:\s*\(a\))? (?:de |em )?(?:vendas|comercial|neg[oó]cios|relacionamento|imobili|viagens|seguros|cons[oó]rcio|externo|interno|de campo)|representante|executiv\w* de (?:contas|neg|venda)|promotor|corretor|\bsdr\b|\bbdr\b|inside sales|closer|\bsales\b|setter|leads|prospec|captador|key account|social seller|live seller|degust|credi[aá]rio|assessor de investimentos|business partner|parceir|pr[eé].?venda|hunter|neg[oó]cios|merchandis|televend|propagandista|account"),
    ("Atendimento, telemarketing e recepção", r"atendente|atendimento|telemarketing|teleatend|\bsac\b|call ?center|recepcionista|recep[cç][aã]o|relacionamento|customer|assessor\w* de clientes|ouvidoria|operador\w* de (?:telemarketing|cobran)|concierge|bilheter|telefonist|sucesso do cliente"),
    ("Marketing, e-commerce, design e comunicação", r"marketing|social media|redes sociais|design|designer|comunica[cç][aã]o|conte[uú]do|jornalis|publicid|m[ií]dia|fot[oó]graf|v[ií]deo|e-?commerce|marketplace|tr[aá]fego|influenc|copywriter|redator|\bseo\b|branding|ilustrador|editor|arte.?finalist|impressor|cartazist|adesivador|produtor de trade|trade marketing|divulgador"),
    ("Construção, engenharia e segurança do trabalho", r"engenheir|engenharia|arquitet|obra|constru[cç]|projetista|topograf|top[oó]graf|civil|pedreiro|servente|armador|carpinteiro|pintor|azulejist|gesseir|mestre de|seguran[cç]a do trabalho|\bsesmt\b|\bsst\b|retroescavadeira|escavadeira|desenhista|or[cç]ament|telhadist|cadista|mantenedor predial|vistoriadorw*(?:s*(a))? de im[oó]veis|recenseador"),
    ("Automotivo, posto e estacionamento", r"frentista|estacionamento|ped[aá]gio|manobrista|automotiv|borracheir|mec[aâ]nic\w* (?:de )?(?:diesel|motos?|caminh|autom|ve[ií]c|carros|frota|pesad|linha leve)|auto ?el[eé]tric|funileir|lanterneir|chapeador|alinhador|trocador de [oó]leo|lava ?r[aá]pido|lavador de ve|ve[ií]culos|vistoriador (?:de )?ve[ií]c|vistoriador veicular|despachante de ve"),
    ("Manutenção, elétrica, mecânica e telecom de campo", r"manuten|eletricist|el[eé]tric|eletrot|mec[aâ]nic|refriger|fibra|telecom|instalador|instala[cç][aã]o|bombeiro hidr|encanador|t[eé]cnic\w* (?:de |em )?(?:edifica|mec|eletr|refriger|campo)|field service|assist[eê]ncia t[eé]cnica|via permanente|fus[aã]o|\bo&m\b|lubrific|montador de m[oó]veis|auxiliar t[eé]cnico|assistente t[eé]cnico|t[eé]cnico de servi"),
    ("Indústria e produção", r"produ[cç][aã]o|industrial|montagem|montador|operador\w*(?:\s*\(a\))? de (?:m[aá]quina|produ|injetora|extrusora|cnc|torno|caldeira|prensa|linha|envase|forno|centro de usinagem)|operador multifuncional|ponte rolante|caldeira|soldador|caldeireiro|metal[uú]rg|qualidade|\bpcp\b|embal|costur|confec[cç]|alfaiat|tintureir|tecel|t[eê]xtil|estampo|acabament|mat[eé]rias?.prima|\bplanta\b|marcen|ferramenteiro|preparador|torneiro|fresador|qu[ií]mic|inspetor|f[aá]brica|usinagem|ind[uú]stria|processos|serralheir|vidraceir|estofad|tape[cç]eiro|serigraf|gr[aá]fic|bordad|modelista|cortador|frigor[ií]fico|abate|magarefe|desossa|granja|aviário|agr[ií]col|agr[oô]nom|agropecu|zootec|rural|safrista|lavoura|tratorista|colheita|prensist|extrusor|polidor|ma[cç]ariqueir|metrologist|perfumist|colorist|rasteleir|capineir"),
    ("Logística, estoque e transporte", r"log[ií]stic|armaz[eé]m|armazenist|estoque|estoquista|dep[oó]sito|expedi|conferente|almoxarif|separador|carga|motorista|entregador|motoboy|ajudante|frota|transporte|importa[cç]|exporta[cç]|com[eé]rcio exterior|mensageiro|empilhadeira|operador de (?:retro|escavadeira|p[aá] carregadeira|guindaste)|despach|courier|tr[aá]fego de ve[ií]culos|rote?iriz|invent[aá]rio|marinheiro|picking|carregador|office.?boy|motociclist|condutor|controlador de p[aá]tio|balanceiro"),
    ("Assistência social, pesquisa e outros serviços técnicos", r"assistente social|pesquisador|estat[ií]stic|economista|ge[oó]log|bi[oó]log|meio ambiente|ambiental|sustentabilidade|socioeduc|conselheiro|tradutor|int[eé]rprete|libras|arquivist|entrevistador"),
    ("Jovem aprendiz, estágio e trainee (área não informada)", r"aprendiz|est[aá]gi|trainee|primeiro emprego"),
    ("Gestão e operações (cargo genérico, sem área no título)", r"operacional|opera[cç][oõ]es|operacoes|gerente|supervisor|coordenador|\bl[ií]der\b|lideran|encarregado|gestor|chefe|diretor|superintendente|head\b|analista de projetos|projetos|consultor|auxiliar\b|assistente\b|analista\b|operador\b|t[eé]cnic|especialista|agente\b|oficial\b"),
    ("Banco de talentos e vagas genéricas", r"banco de (?:talentos|candidatos)|talentos|cadastro reserva|vagas?\b|oportunidade|\bpcd\b|afirmativ|defici[eê]ncia|tempor[aá]ri|trabalhe conosco|curr[ií]culo|\bteste\b|template|feir[aã]o|entrevista"),
]
OUTRAS = "Outras áreas"


def sem_acento(s) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(ch for ch in s if not unicodedata.combining(ch)))


def main():
    cat = pd.read_pickle(SAIDA / "cache_catalogo.pkl")[["id", "fonte", "name", "exterior"]]
    ti = set(pd.read_csv(SAIDA / "ids_ti_antes_das_repetidas.csv")["id"].astype(str))
    fora = cat[~cat["id"].astype(str).isin(ti) & ~cat["exterior"].fillna(False).astype(bool)].copy()
    # minúsculas, com acentos e pontuação, como na conferência das regras
    fora["t"] = fora["name"].fillna("").map(lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s))).strip().lower())
    fora["area"] = OUTRAS
    livre = pd.Series(True, index=fora.index)
    for nome, rx in AREAS:
        casa = livre & fora["t"].str.contains(rx, regex=True, case=False)
        fora.loc[casa, "area"] = nome
        livre &= ~casa
    total = len(fora)
    ordem = fora["area"].value_counts()
    ordem = pd.concat([ordem.drop(OUTRAS), ordem[[OUTRAS]]])            # a categoria residual fica por último
    res = {"total": total, "areas": []}
    for area, n in ordem.items():
        tit = fora.loc[fora["area"] == area, "name"].str.strip().str.lower().value_counts().head(4)
        res["areas"].append({"area": area, "anuncios": int(n), "pct": round(100 * n / total, 1),
                             "exemplos": [t.capitalize() for t in tit.index]})
    (SAIDA / "areas_descartados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for a in res["areas"]:
        print(f"{a['anuncios']:>8} {a['pct']:>5}%  {a['area']}  | {'; '.join(a['exemplos'])}")
    print(f"{total:>8} total")
    if "--ver" in sys.argv:
        print("\n-- títulos mais comuns sem área")
        print(" | ".join(f"{t} {n}" for t, n in fora.loc[fora["area"] == OUTRAS, "t"].value_counts().head(70).items()))
        print("\n-- amostra para conferência")
        for _, r in fora.sample(60, random_state=7).iterrows():
            print(f"  {r['area'][:22]:<22} | {r['name'][:70]}")


if __name__ == "__main__":
    main()
