# Empregabilidade em TI: competências exigidas nas vagas de TI no Brasil

Código e dados do Trabalho de Conclusão de Curso de **João Victhor Monteiro Barros** e **Roberto dos Santos Silva
Junior** (Bacharelado em Sistemas de Informação, Instituto Federal de Alagoas, campus Maceió, 2026), com orientação do
Prof. Edison Camilo de Moraes Junior.

O trabalho coleta os catálogos completos de vagas de quatro plataformas brasileiras de recrutamento (Gupy, Sólides,
InfoJobs e Catho), identifica as vagas da área de TI, extrai por mineração de texto as competências técnicas e
comportamentais e os requisitos de cada vaga e organiza os resultados em um painel no Power BI.

| | |
|---|---|
| Coleta | 24 de outubro de 2026 |
| Anúncios coletados | 496.215 |
| Vagas de TI identificadas | 11.571 |
| Vagas de TI únicas analisadas | 11.082 |
| Competências no dicionário | 82 |

> A versão anterior deste repositório (coleta de setembro de 2026, três plataformas) continua no histórico do git.

## Estrutura

```
coleta_vagas_gupy.py      coleta da Gupy e regras comuns: filtro de TI, dicionário de competências, nível, requisitos
coleta_solides.py         coleta da Sólides
coleta_outras_fontes.py   coleta da InfoJobs
coleta_catho.py           coleta da Catho (sitemap e páginas públicas dos anúncios)
coleta_do_dia.py          roda as coletas do dia
analise_multifontes.py    junta as fontes, aplica o filtro de TI e a revisão dos títulos, remove repetições e analisa
analises_complementares.py  famílias de cargo, pares de competências, recorte regional e plataformas
revisao_filtro.py, consolida_revisao.py   revisão dos títulos aceitos e rejeitados (pasta revisao/)
validacao.py, validacao_ia.py   amostras de validação e cálculo de precisão e revocação (pasta validacao/)
funil_tcc.py              decisões do filtro, anúncio por anúncio (Tabela 10 do Apêndice C)
areas_descartados.py      áreas dos anúncios que não são de TI (Tabela 11 do Apêndice C)
numeros_tcc.py, numeros_banca.py   números citados no texto do TCC
estabilidade.py           comparação com a coleta de setembro
rotulos.py                nomes de exibição das competências ("Redes de computadores")
bi/                       modelo dimensional, painel (painel.js e medida DAX), mapa do Brasil (malha do IBGE)
saida/                    resultados (ver abaixo)
```

## Dados publicados

- `saida/catalogo_anuncios_24-10-2026.csv.gz`: os 496.215 anúncios coletados, com identificador, plataforma, título,
  empresa, local e a decisão do filtro de TI para cada um (o endereço e a data de cada vaga de TI estão na base abaixo).
- `saida/vagas_ti_sem_descricao.xlsx`: as 11.082 vagas de TI, com nível, local, modelo de trabalho, contratação,
  requisitos e competências extraídas.
- `saida/*.json`, `saida/analises_complementares.xlsx`: os números usados no texto.
- `revisao/` e `validacao/`: instruções, itens sorteados e respostas da revisão dos títulos e da validação.

**O texto completo das descrições dos anúncios não é publicado**, porque os anúncios foram escritos pelas empresas e
publicados nas plataformas de recrutamento, e a redistribuição pode estar sujeita aos termos de uso de cada uma. Ele
pode ser solicitado aos autores para fins acadêmicos. E-mails, telefones, links de WhatsApp e números com formato de
CPF foram substituídos por marcadores em todos os arquivos da pesquisa.

Este material é disponibilizado apenas para fins acadêmicos e de reprodutibilidade.

## Como reproduzir

Requer Python 3.12 ou 3.13. As coletas leem as páginas públicas das plataformas e dependem de elas não terem mudado.

```bash
pip install -r requirements.txt
python coleta_do_dia.py            # coleta (horas; respeita o robots.txt de cada site)
python analise_multifontes.py      # filtro de TI, revisão, repetidas, competências
python analises_complementares.py
python funil_tcc.py && python areas_descartados.py
python bi/gera_modelo.py           # modelo do Power BI
```
