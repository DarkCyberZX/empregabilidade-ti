"""
Contorno dos estados para o mapa do painel (bloco "Localização das vagas").

Lê a malha dos estados do IBGE (bi/malha_ibge/estados_ibge.json, API de malhas do IBGE, qualidade mínima), projeta as
coordenadas num plano (longitude multiplicada pelo cosseno da latitude central), simplifica os contornos
(Douglas-Peucker) e grava bi/mapa_uf.json: para cada UF, o caminho SVG e a posição do rótulo (só nos estados em que a
sigla cabe; nos estreitos, fora do mapa com um traço). O arquivo é embutido na medida DAX por medida_painel.py.

Fonte da malha: https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=UF
Uso: python bi/gera_mapa_uf.py
"""
import json
import math
from pathlib import Path

AQUI = Path(__file__).parent
LARGURA = 300          # largura do desenho, em unidades do viewBox
TOLERANCIA = 0.7       # simplificação, em unidades do viewBox
AREA_MIN = 3.0         # descarta ilhas menores que isso (unidades²)
FORA_NE = ["RN", "PB", "PE", "AL", "SE"]   # estreitos demais: sigla fora do mapa, à direita, ligada por um traço
FORA_SE = ["ES"]
AJUSTE = {"GO": (-11, 3), "DF": (3, -1)}   # deslocamento da sigla, para GO e DF não se sobreporem
PEQUENO = {"DF"}                          # sigla menor, com contorno branco, sobre o próprio estado
DIST, ESPACO = 10, 11                     # distância da sigla externa até a costa e espaço mínimo entre siglas

UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI",
      "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES",
      "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}


def aneis(geom):
    pols = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [anel for pol in pols for anel in pol]


def area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))   # mesmo sentido de centroide


def centroide(p):
    a, cx, cy = area(p), 0.0, 0.0
    for i in range(len(p)):
        x0, y0, x1, y1 = p[i - 1][0], p[i - 1][1], p[i][0], p[i][1]
        f = x0 * y1 - x1 * y0
        cx, cy = cx + (x0 + x1) * f, cy + (y0 + y1) * f
    return cx / (6 * a), cy / (6 * a)


def dp(pts, tol):
    """Douglas-Peucker em uma linha aberta."""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1e-9
    dmax, imax = 0.0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * (pts[i][0] - x0) - dx * (pts[i][1] - y0)) / n
        if d > dmax:
            dmax, imax = d, i
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return dp(pts[:imax + 1], tol)[:-1] + dp(pts[imax:], tol)


def simplifica(anel, tol):
    # fecha em dois pedaços para o Douglas-Peucker não colapsar o anel
    meio = len(anel) // 2
    s = dp(anel[:meio + 1], tol)[:-1] + dp(anel[meio:], tol)
    return s[:-1] if s[0] == s[-1] else s


def main():
    g = json.loads((AQUI / "malha_ibge" / "estados_ibge.json").read_text(encoding="utf-8"))
    todos = [pt for f in g["features"] for a in aneis(f["geometry"]) for pt in a]
    lat0 = math.radians((max(p[1] for p in todos) + min(p[1] for p in todos)) / 2)
    xs = [p[0] * math.cos(lat0) for p in todos]
    ys = [-p[1] for p in todos]
    esc = LARGURA / (max(xs) - min(xs))
    x0, y0 = min(xs), min(ys)
    altura = round((max(ys) - y0) * esc, 1)
    proj = lambda p: (round((p[0] * math.cos(lat0) - x0) * esc, 1), round((-p[1] - y0) * esc, 1))

    saida, pontos = [], 0
    for f in g["features"]:
        uf = UF[f["properties"]["codarea"]]
        partes, maior = [], None
        for anel in aneis(f["geometry"]):
            p = [proj(pt) for pt in anel]
            if abs(area(p)) < AREA_MIN:
                continue
            s = simplifica(p, TOLERANCIA)
            if len(s) < 3:
                continue
            pontos += len(s)
            fmt = lambda v: f"{v:g}"
            partes.append("M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in s) + "Z")
            if maior is None or abs(area(p)) > abs(area(maior)):
                maior = p
        cx, cy = centroide(maior)
        xmax = max(x for x, _ in maior)
        # rótulo: [x, y, tipo] com tipo 0 = sigla sobre o estado, 1 = sigla pequena, 2 = sigla externa [.., x e y do traço]
        dx, dy = AJUSTE.get(uf, (0, 0))
        rotulo = [round(cx + dx, 1), round(cy + dy, 1), 1 if uf in PEQUENO else 0]
        saida.append([uf, "".join(partes), rotulo, xmax])
    por_uf = {s[0]: s for s in saida}
    for grupo in (FORA_NE, FORA_SE):
        xlab = max(por_uf[u][3] for u in grupo) + DIST
        ys = []
        for u in sorted(grupo, key=lambda u: por_uf[u][2][1]):   # de cima para baixo, sem siglas encostadas
            y = por_uf[u][2][1]
            if ys and y < ys[-1] + ESPACO:
                y = ys[-1] + ESPACO
            ys.append(y)
            r = por_uf[u][2]
            por_uf[u][2] = [round(xlab, 1), round(y, 1), 2, round(por_uf[u][3] - 3, 1), r[1]]
    largura_vb = round(max(s[2][0] for s in saida) + 18, 1)
    saida = sorted([s[:3] for s in saida])
    assert len(saida) == 27 and len({s[0] for s in saida}) == 27
    caminho = AQUI / "mapa_uf.json"
    caminho.write_text(json.dumps({"largura": largura_vb, "altura": altura, "ufs": saida}, separators=(",", ":")),
                       encoding="utf-8")
    print(f"{caminho.name}: 27 UFs, {pontos} pontos, {caminho.stat().st_size:,} bytes, viewBox {largura_vb} x {altura}; "
          f"siglas externas: {', '.join(FORA_NE + FORA_SE)}")


if __name__ == "__main__":
    main()
