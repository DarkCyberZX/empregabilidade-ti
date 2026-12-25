"""
Testes rápidos das regras do dicionário de competências e do filtro de TI (casos que a validação mostrou como erro).

Uso: python testa_regras.py      (termina com erro se algum caso falhar)
"""
import importlib.util
import re
import sys
from pathlib import Path

AQUI = Path(__file__).parent
spec = importlib.util.spec_from_file_location("g", AQUI / "coleta_vagas_gupy.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

COMPETENCIAS = {   # competência: [(trecho em minúsculas, deve casar?)]
    "Liderança": [("reportar às lideranças da empresa", 0), ("capacidade de liderança e organização", 1),
                  ("alinhar com a alta liderança", 0), ("liderar equipes multidisciplinares", 1),
                  ("experiência em gestão de pessoas", 1), ("mulheres em cargos de liderança", 0),
                  ("liderança técnica do time", 1), ("liderança de mercado", 0)],
    "Trabalho em equipe": [("ambiente colaborativo e dinâmico", 0), ("trabalho em equipe", 1), ("perfil colaborativo", 1),
                           ("fluxos de trabalho colaborativos no git", 0), ("bom relacionamento interpessoal", 1),
                           ("trabalhar em time", 1)],
    "Foco no cliente": [("gestão de relacionamento com o cliente (crm)", 0), ("foco no cliente", 1),
                        ("bom relacionamento com clientes", 1)],
    "UX/UI": [("material ui e react", 0), ("experiência com figma", 1), ("configmaps do kubernetes", 0),
              ("ui builder do servicenow", 0), ("design de ux e ui", 1), ("testes de ui automatizados", 0)],
    "Comunicação": [("boa comunicação", 1), ("comunicação entre sistemas via api", 0), ("facilidade em se comunicar", 1)],
    "Resolução de problemas": [("capacidade de resolver problemas complexos", 1), ("solucionar problemas", 1)],
    "Redes (TCP/IP)": [("redes de lojas", 0), ("redes sociais", 0), ("conhecimento em redes e firewall", 1)],
    "Scrum/Ágil": [("atendimento ágil", 0), ("metodologias ágeis", 1)],
}
ESTATISTICA = [("graduação em ciência da computação, estatística ou áreas correlatas. conhecimento em sql", 0),
               ("superior completo em estatística, matemática ou afins", 0), ("conhecimentos de estatística aplicada", 1),
               ("formação superior. sólidos conhecimentos em estatística e modelagem", 1)]
TITULOS = getattr(g, "TESTES_TITULO", [])   # [(título, é TI pelo título?)], definidos junto das regras


def ti_pelo_titulo(nome: str) -> bool:
    excluido = bool(g.EXCLUI_TI.search(nome))
    generico = (g.so_termo_generico(nome) and bool(g.CARGO_NAO_TI.search(nome)) and not g.TECNICO_TI.search(nome)
                and not g.BOLSISTA.search(nome))
    return bool(g.FILTRO_TI.search(nome)) and not excluido and not generico


def main():
    dic = {**g.HARD, **g.SOFT}
    falhas = 0
    for comp, casos in COMPETENCIAS.items():
        for txt, esperado in casos:
            if bool(re.search(dic[comp], txt)) != bool(esperado):
                falhas += 1
                print("FALHA", comp, repr(txt))
    for txt, esperado in ESTATISTICA:
        if bool(re.search(g.HARD["Estatística"], g.RE_LISTA_FORMACAO.sub(" ", txt))) != bool(esperado):
            falhas += 1
            print("FALHA Estatística", repr(txt))
    for nome, esperado in TITULOS:
        if ti_pelo_titulo(g.normaliza(nome)) != bool(esperado):
            falhas += 1
            print("FALHA título", repr(nome), "esperado TI" if esperado else "esperado fora")
    n = sum(len(c) for c in COMPETENCIAS.values()) + len(ESTATISTICA) + len(TITULOS)
    print(f"{n} casos, {falhas} falhas")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
