"""
Coleta de hoje da Gupy, da Sólides e da InfoJobs, com os mesmos coletores usados no TCC, gravada numa pasta datada.

Os catálogos de 27 e 28/09 (saida/catalogo_*.csv.gz), que sustentam os números do TCC, não são tocados: cada coletor
grava em saida/coleta_<data>/. As três plataformas são coletadas ao mesmo tempo, cada uma no seu ritmo original
(são sites diferentes). A InfoJobs começa do zero nessa pasta, sem reaproveitar as páginas lidas em setembro.

Uso:   python coleta_do_dia.py [gupy] [solides] [infojobs]     (padrão: as três)
Saída: saida/coleta_<AAAA-MM-DD>/catalogo_<fonte>.csv.gz
"""
import importlib.util
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
DESTINO = AQUI / "saida" / f"coleta_{datetime.now():%Y-%m-%d}"


def modulo(nome: str, arquivo: str):
    spec = importlib.util.spec_from_file_location(nome, AQUI / arquivo)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SAIDA = DESTINO   # tudo o que o coletor gravar vai para a pasta do dia
    return m


def gupy():
    g = modulo("gupy_dia", "coleta_vagas_gupy.py")
    df, cob = g.coleta()
    df.drop(columns=["careerPageLogo"], errors="ignore").to_csv(DESTINO / "catalogo_gupy.csv.gz", sep=";", index=False,
                                                                encoding="utf-8", compression="gzip")
    cob.to_csv(DESTINO / "cobertura_coleta.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"[gupy] Salvo: {len(df)} vagas", flush=True)


def solides():
    s = modulo("solides_dia", "coleta_solides.py")
    df = s.coleta()
    df.to_csv(DESTINO / "catalogo_solides.csv.gz", sep=";", index=False, encoding="utf-8", compression="gzip")
    print(f"[solides] Salvo: {len(df)} vagas", flush=True)


def infojobs():
    o = modulo("outras_dia", "coleta_outras_fontes.py")
    df = o.coleta_infojobs(o.Http())
    df["coletado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    df.to_csv(DESTINO / "catalogo_infojobs.csv.gz", sep=";", index=False, encoding="utf-8", compression="gzip")
    print(f"[infojobs] Salvo: {len(df)} vagas", flush=True)


COLETORES = {"gupy": gupy, "solides": solides, "infojobs": infojobs}


def roda(nome: str):
    inicio = datetime.now()
    try:
        COLETORES[nome]()
        print(f"[{nome}] concluída em {datetime.now() - inicio}", flush=True)
    except Exception:
        print(f"[{nome}] FALHOU depois de {datetime.now() - inicio}:\n{traceback.format_exc()}", flush=True)


if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    print(f"Gravando em {DESTINO}", flush=True)
    fios = [threading.Thread(target=roda, args=(n,)) for n in (sys.argv[1:] or list(COLETORES))]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
