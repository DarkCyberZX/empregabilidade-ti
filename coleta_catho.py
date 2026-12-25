"""
Coleta completa da Catho: todos os anúncios listados no sitemap de vagas, com descrição e número de posições.

A Catho publica no sitemap (permitido pelo robots.txt) o endereço de todos os anúncios de vaga. O script abre cada um
em paralelo, sem login, e lê o bloco JobPosting (JSON-LD) e o número de posições ("13 vagas - Arapiraca + 11 cidades").
O ritmo começa em RITMO_INICIAL páginas por segundo e sobe até RITMO_MAX enquanto o site não reclama; a cada resposta
429 ou 403 ele cai pela metade, e a coleta para se o bloqueio continuar. O progresso fica salvo em partes, então rodar
de novo retoma de onde parou.

Uso:   python coleta_catho.py                  coleta tudo (ou retoma)
       python coleta_catho.py --teste=500      abre só 500 anúncios, para medir o ritmo (não salva partes)
       python coleta_catho.py --consolida      junta as partes em saida/catalogo_catho_completo.csv.gz
Saída: saida/catho_partes/parte_*.jsonl.gz e saida/catalogo_catho_completo.csv.gz
"""
import gzip
import html
import importlib.util
import json
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
PARTES = SAIDA / "catho_partes"
_spec = importlib.util.spec_from_file_location("outras", AQUI / "coleta_outras_fontes.py")
outras = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(outras)

INDICE = "https://www.catho.com.br/sitemap-index.xml"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124 Safari/537.36 (pesquisa academica TCC)")
CONEXOES = 32
RITMO_INICIAL = 10.0     # páginas por segundo
RITMO_MAX = 25.0
RITMO_MIN = 1.0
TAM_PARTE = 2000
MAX_RECUSAS_SEGUIDAS = 200   # 429/403 seguidos sem nenhuma página lida: a coleta para

RE_POSICOES = re.compile(r"<strong>\s*(\d[\d.]*)\s+vagas?\s*</strong>\s*-\s*([^<]+)", re.I)
RE_MAIS_CIDADES = re.compile(r"\+\s*(\d+)\s+cidades?", re.I)


class Ritmo:
    """Limita as requisições por segundo de todas as conexões juntas e ajusta o limite pelas respostas do site."""

    def __init__(self):
        self.taxa = RITMO_INICIAL
        self.proxima = time.monotonic()
        self.ok_seguidos = 0
        self.recusas_seguidas = 0
        self.lock = threading.Lock()

    def espera(self):
        with self.lock:
            agora = time.monotonic()
            vez = max(agora, self.proxima)
            self.proxima = vez + 1 / self.taxa
        time.sleep(max(0.0, vez - agora))

    def ok(self):
        with self.lock:
            self.recusas_seguidas = 0
            self.ok_seguidos += 1
            if self.ok_seguidos >= 500 and self.taxa < RITMO_MAX:   # sobe 10% a cada 500 páginas sem reclamação
                self.taxa = min(RITMO_MAX, self.taxa * 1.1)
                self.ok_seguidos = 0

    def recusa(self, codigo: int):
        with self.lock:
            self.ok_seguidos = 0
            self.recusas_seguidas += 1
            agora = time.monotonic()
            if agora < self.proxima:   # outra conexão já reduziu o ritmo nesta pausa
                return
            if self.taxa > RITMO_MIN:
                self.taxa = max(RITMO_MIN, self.taxa / 2)
            print(f"   {codigo} do site: pausa de 30 s e ritmo reduzido para {self.taxa:.1f} páginas/s", flush=True)
            self.proxima = agora + 30   # todas as conexões esperam 30 s


_local = threading.local()


def sessao() -> requests.Session:
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
        _local.s.headers["User-Agent"] = USER_AGENT
    return _local.s


def anuncios_do_sitemap() -> list[tuple[str, str, str]]:
    s = sessao()
    mapas = re.findall(r"<loc>(\S+/sitemap_vagas_\d+\.xml)</loc>", s.get(INDICE, timeout=60).text)
    urls = {}
    for mapa in mapas:
        for url, slug, id_ in re.findall(r"<loc>(https://www\.catho\.com\.br/vagas/([^/<]+)/(\d+)/)</loc>",
                                         s.get(mapa, timeout=120).text):
            urls[id_] = (id_, slug, url)
    print(f"Sitemap: {len(urls)} anúncios em {len(mapas)} arquivos", flush=True)
    return list(urls.values())


def le_anuncio(pagina: str) -> dict:
    jp = outras.job_posting(pagina)
    local = jp.get("jobLocation")
    local = local[0] if isinstance(local, list) and local else local
    end = ((local or {}).get("address") or {}) if isinstance(local, dict) else {}
    org = jp.get("hiringOrganization")
    uf = end.get("addressRegion")
    pos = RE_POSICOES.search(pagina)
    local_texto = outras.texto(pos.group(2)) if pos else None
    mais = RE_MAIS_CIDADES.search(local_texto or "")
    return {
        "name": html.unescape(jp.get("title") or ""),
        "description": html.unescape(jp.get("description") or ""),
        "careerPageName": org.get("name") if isinstance(org, dict) else None,
        "city": end.get("addressLocality"),
        "state": outras.NOME_UF.get(uf, uf),
        "country": "Brasil" if end.get("addressCountry") in ("BR", "Brasil", "Brazil") else end.get("addressCountry"),
        "type": jp.get("employmentType") if isinstance(jp.get("employmentType"), str) else None,
        "publishedDate": jp.get("datePosted"),
        "posicoes": int(pos.group(1).replace(".", "")) if pos else None,
        "local_texto": local_texto,
        "cidades_extras": int(mais.group(1)) if mais else 0,
        "tem_jobposting": bool(jp),
    }


def abre(ritmo: Ritmo, item: tuple[str, str, str]) -> dict:
    id_, slug, url = item
    linha = {"fonte": "Catho", "id": f"catho-{id_}", "titulo_endereco": slug.replace("-", " "), "jobUrl": url}
    for tentativa in range(6):
        if ritmo.recusas_seguidas >= MAX_RECUSAS_SEGUIDAS:
            linha["status"] = "nao_lido"
            return linha
        ritmo.espera()
        try:
            r = sessao().get(url, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** tentativa)
            continue
        if r.status_code in (429, 403):
            ritmo.recusa(r.status_code)
            continue
        if r.status_code in (404, 410):
            ritmo.ok()
            linha["status"] = "encerrado"
            return linha
        if r.status_code >= 500:
            time.sleep(2 ** tentativa)
            continue
        ritmo.ok()
        linha.update(le_anuncio(r.text))
        linha["status"] = "ok"
        for campo in ("name", "description", "careerPageName"):
            linha[campo] = outras.mascara(linha.get(campo))
        linha["coletado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        return linha
    linha["status"] = "erro"
    return linha


def ja_coletados() -> set[str]:
    feitos = set()
    for arq in PARTES.glob("parte_*.jsonl.gz"):
        with gzip.open(arq, "rt", encoding="utf-8") as f:
            feitos |= {json.loads(l)["id"] for l in f if '"status": "nao_lido"' not in l}
    return feitos


def coleta(limite: int | None = None):
    PARTES.mkdir(parents=True, exist_ok=True)
    todos = anuncios_do_sitemap()
    if limite:
        alvos = random.Random(42).sample(todos, limite)
    else:
        feitos = ja_coletados()
        alvos = [t for t in todos if f"catho-{t[0]}" not in feitos]
        print(f"Já coletados: {len(feitos)}; faltam {len(alvos)}", flush=True)
    ritmo = Ritmo()
    inicio, lidos = time.monotonic(), 0
    with ThreadPoolExecutor(CONEXOES) as pool:
        for k in range(0, len(alvos), TAM_PARTE):
            linhas = list(pool.map(lambda it: abre(ritmo, it), alvos[k:k + TAM_PARTE]))
            lidos += len(linhas)
            if not limite:
                with gzip.open(PARTES / f"parte_{datetime.now():%Y%m%d_%H%M%S}.jsonl.gz", "wt", encoding="utf-8") as f:
                    f.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas)
            seg = time.monotonic() - inicio
            st = pd.Series([l["status"] for l in linhas]).value_counts().to_dict()
            print(f"   {lidos}/{len(alvos)}  {lidos / seg:.1f} páginas/s  limite atual {ritmo.taxa:.1f}/s  "
                  f"falta ~{(len(alvos) - lidos) / (lidos / seg) / 3600:.1f} h  {st}", flush=True)
            if ritmo.recusas_seguidas >= MAX_RECUSAS_SEGUIDAS:
                print("A Catho está recusando as requisições há vários minutos. Coleta parada; rodar de novo mais tarde "
                      "retoma de onde parou.", flush=True)
                break
    if limite:
        df = pd.DataFrame(linhas)
        print(df["status"].value_counts().to_string())
        print("posições lidas:", df.get("posicoes", pd.Series()).notna().sum(), "de", len(df))


def consolida():
    linhas = []
    for arq in sorted(PARTES.glob("parte_*.jsonl.gz")):
        with gzip.open(arq, "rt", encoding="utf-8") as f:
            linhas += [json.loads(l) for l in f]
    df = pd.DataFrame(linhas).drop_duplicates("id", keep="last")
    destino = SAIDA / "catalogo_catho_completo.csv.gz"
    df.to_csv(destino, sep=";", index=False, encoding="utf-8", compression="gzip")
    print(df["status"].value_counts().to_string())
    print(f"Salvo: {destino} ({len(df)} anúncios; {int(df['posicoes'].sum())} posições somadas)")


if __name__ == "__main__":
    if "--consolida" in sys.argv:
        consolida()
    else:
        teste = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--teste=")), None)
        coleta(teste)
