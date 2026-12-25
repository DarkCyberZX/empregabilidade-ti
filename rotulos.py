"""
Rótulos de exibição das competências. O dicionário (coleta_vagas_gupy.py) e os arquivos de saída guardam o nome
original; este mapa troca o nome só na apresentação (texto do TCC, figuras e modelo do painel), sem refazer a coleta.
"Redes (TCP/IP)" virou "Redes de computadores" porque a regra reconhece qualquer menção a redes, firewall, VPN,
roteadores e switches, e só cerca de um quinto dessas vagas cita o protocolo TCP/IP.
"""
RENOMEAR = {"Redes (TCP/IP)": "Redes de computadores"}


def troca(texto: str) -> str:
    for antigo, novo in RENOMEAR.items():
        texto = texto.replace(antigo, novo)
    return texto
