# Revisão dos títulos do filtro de TI (coleta de 24/10/2026)

O TCC identifica vagas de TI em anúncios de quatro plataformas (Gupy, Sólides, InfoJobs e Catho) por regras sobre o
título (e, em títulos ambíguos, sobre a descrição). Esta revisão lê os títulos distintos para achar erros das regras:

- lotes `aceitos_*.txt`: títulos que o filtro ACEITOU como TI. Marque os que NÃO são de TI (ou são duvidosos).
- lotes `rejeitados_*.txt`: títulos que o filtro REJEITOU, mas têm algum indício de TI (termo técnico no título ou
  descrição que cita 3 ou mais grupos de tecnologias). Marque os que SÃO vagas de TI e ficaram de fora.

Cada linha do lote: `id_exemplo <TAB> anuncios <TAB> plataformas <TAB> grupos_ti_na_descricao <TAB> titulo`.
`anuncios` é quantos anúncios têm aquele título; `grupos_ti_na_descricao` é o máximo de grupos de tecnologias de TI
(de 20: SQL, Python, Java, nuvem, Linux, firewall, API, Git...) citados nos requisitos de um anúncio com esse título.

## Critério (o do TCC; não use definição própria)

**TI** é a vaga cuja função principal é de tecnologia da informação:
- desenvolvimento e programação de software, web e mobile; testes e QA de software;
- dados: análise de dados, BI, engenharia e ciência de dados, banco de dados (DBA), IA e machine learning;
- infraestrutura: servidores, cloud, DevOps/SRE, virtualização, backup de TI, datacenter, observabilidade;
- redes de computadores (administração, NOC, analista ou técnico de redes de TI);
- suporte técnico de TI, help desk, service desk, técnico de informática, manutenção de computadores e notebooks;
- segurança da informação e cibersegurança (SOC, pentest, GRC de segurança da informação);
- análise, implantação, sustentação e consultoria funcional de sistemas e ERP (SAP, TOTVS, Protheus, Salesforce),
  RPA e automação de processos com software, low-code;
- produto digital (product owner, product manager de software), scrum master, agile coach, UX/UI;
- arquitetura de software, de soluções, de dados ou de integração; tech lead; gestão, coordenação e gerência de TI;
- estágios, trainees e aprendizes nessas áreas.

**NAO_TI** (cargos que o TCC exclui, mesmo quando o título cita tecnologia ou informática):
- vendas e área comercial, inclusive de software, informática ou tecnologia (vendedor de informática, consultor ou
  executivo de vendas de software, SDR/BDR, executivo de contas, pré-vendas, inside sales);
- telecomunicações de campo: instalador, técnico de fibra óptica, rede externa, técnico de campo de provedor de internet;
- ensino: professor, instrutor, tutor ou monitor de informática;
- programador de PCP, de produção, de manutenção, de logística, de obras; programador CNC, de usinagem, CAD/CAM, CLP/PLC;
- automação industrial, eletrônica, eletrotécnica, segurança eletrônica (CFTV, alarmes), refrigeração, elétrica, mecânica;
- recrutamento de tecnologia (tech recruiter), cargos administrativos, financeiros ou jurídicos "na área de TI",
  proteção de dados ou privacidade do ponto de vista jurídico;
- marketing digital, redes sociais, e-commerce, tráfego pago, designer gráfico, web designer de marketing, motion, vídeo;
- atendimento, call center (inclusive "suporte receptivo", "suporte ao cliente" por voz ou chat), backoffice,
  digitação/data entry, "atendente backup" (substituto);
- saúde e outros usos de siglas (ex.: "U.T.I." de unidade de terapia intensiva; "IA" de outra coisa).

**LIMITROFE**: genuinamente ambíguo (suporte técnico a um produto que não é de TI; analista de processos que também
automatiza; cargo que mistura TI e outra função em proporções parecidas).

## Como trabalhar

1. Leia TODAS as linhas do lote, na ordem. A grande maioria dos aceitos é mesmo de TI e a grande maioria dos rejeitados
   não é: você só registra as exceções. Não pule linhas nem leia por amostragem.
2. Quando o título não basta para decidir, consulte a descrição (pode passar até 15 ids de uma vez):
   `python "C:/Users/Victhor/Downloads/TCC_EMPREGABILIDADE_TI/tcc_outubro/revisao/ver.py" --curto <id> <id> ...`
   (sem `--curto` mostra mais texto). Consulte sempre antes de marcar um caso que dependa da descrição. Anúncios da
   InfoJobs rejeitados costumam não ter descrição: decida pelo título.
3. Nos lotes de REJEITADOS, um título genérico ("Analista Pleno", "Assistente Administrativo", "Supervisor") só interessa
   se a descrição mostrar que a função principal é de TI. Título que apenas cita um sistema usado no trabalho (ERP, Excel,
   "sistemas") em cargo de outra área continua NAO_TI e não precisa ser registrado.
4. Grave as exceções em `C:/Users/Victhor/Downloads/TCC_EMPREGABILIDADE_TI/tcc_outubro/revisao/respostas/<nome_do_lote>.csv`
   com o módulo `csv` do Python (`delimiter=";"`, `encoding="utf-8-sig"`, com cabeçalho), colunas:
   `id_exemplo;titulo;veredito;consultou_descricao;motivo;termo_para_regra`
   - `veredito`: nos aceitos, `NAO_TI` ou `LIMITROFE`; nos rejeitados, `TI` ou `LIMITROFE`.
   - `consultou_descricao`: `sim` ou `nao`.
   - `motivo`: até 15 palavras.
   - `termo_para_regra`: a palavra ou expressão do título que identificaria esse tipo de caso numa regra
     (ex.: "suporte receptivo", "programador cad", "analista de observabilidade"). Pode ficar vazio.
   Se o lote não tiver nenhuma exceção, grave o arquivo só com o cabeçalho.
5. Não altere nenhum outro arquivo do projeto. Não rode outros scripts além do `ver.py` e do pequeno script que grava o CSV.

## Resposta final (curta)

Quantas linhas leu, quantas exceções registrou por veredito, e a lista dos PADRÕES que se repetem (termo + quantos títulos
+ 1 exemplo), que é o que vai virar ajuste de regra. Diga se ficou alguma parte do lote sem ler.
