"""
Consulta rápida de anúncios para a revisão do filtro (lê revisao/anuncios.sqlite, não carrega o catálogo inteiro).

Uso:   python ver.py <id> [<id> ...]          mostra título, empresa, cidade, critério e o começo da descrição
       python ver.py --titulo "texto"         lista até 15 anúncios cujo título contém o texto
       python ver.py --curto <id> ...         descrição cortada em 600 caracteres
"""
import io
import sqlite3
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
con = sqlite3.connect(Path(__file__).parent / "anuncios.sqlite")
args = sys.argv[1:]
corte = 1800
if args and args[0] == "--curto":
    corte, args = 600, args[1:]
if args and args[0] == "--titulo":
    for r in con.execute("SELECT id, fonte, name, careerPageName, criterio, n_ti_forte FROM anuncios WHERE name LIKE ? LIMIT 15",
                         (f"%{args[1]}%",)):
        print(" | ".join(str(x) for x in r))
else:
    for i in args:
        r = con.execute("SELECT id, fonte, name, careerPageName, city, criterio, n_ti_forte, descricao FROM anuncios WHERE id = ?",
                        (i,)).fetchone()
        if not r:
            print(f"### {i}: não encontrado\n")
            continue
        print(f"### {r[0]} ({r[1]}) | filtro atual: {r[5]} | grupos de TI na descrição: {r[6]}\nTítulo: {r[2]}\n"
              f"Empresa: {r[3]} | Cidade: {r[4]}\nDescrição: {(r[7] or '(sem descrição)')[:corte]}\n")
