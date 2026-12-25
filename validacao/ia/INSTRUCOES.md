# Instruções da leitura assistida (validação por amostragem, coleta de 24/10/2026)

Cada lote em `lotes/` é lido por inteiro e gera um arquivo de respostas em `respostas/`, com o mesmo nome do lote e
extensão `.csv` (ex.: `lotes/filtro_R1_02.md` -> `respostas/filtro_R1_02.csv`). Os critérios abaixo são os do TCC; a
leitura não deve usar uma definição própria. Os textos já têm e-mails e telefones trocados por marcadores.

O arquivo de respostas é gravado com o módulo `csv` do Python (`delimiter=";"`, `encoding="utf-8-sig"`, com cabeçalho),
uma linha para cada item do lote, na ordem do lote, sem pular nenhum. Justificativas curtas (até 15 palavras).
Não use amostragem nem regras automáticas para decidir: leia cada item. Não altere nenhum outro arquivo.

## 1. Lotes `filtro_*`: o anúncio é vaga da área de TI?

Colunas: `id;rotulo;justificativa`, com `rotulo` igual a `TI`, `NAO_TI` ou `LIMITROFE`. O `id` é o texto depois de `###`.

**TI** é a vaga cuja função principal é de tecnologia da informação:
- desenvolvimento e programação de software, web e mobile; testes e QA de software;
- dados: análise de dados, BI, engenharia e ciência de dados, banco de dados (DBA), IA e machine learning;
- infraestrutura: servidores, cloud, DevOps/SRE, virtualização, backup de TI, datacenter, observabilidade;
- redes de computadores (administração, NOC, analista ou técnico de redes de TI);
- suporte técnico de TI, help desk, service desk, técnico de informática, manutenção de computadores e notebooks;
- segurança da informação e cibersegurança (SOC, pentest, GRC de segurança da informação);
- análise, implantação, sustentação e consultoria funcional de sistemas e ERP (SAP, TOTVS, Protheus, Salesforce),
  RPA e automação de processos com software, low-code;
- produto digital (product owner, product manager de software, product designer), scrum master, agile coach, UX/UI;
- arquitetura de software, de soluções, de dados ou de integração; tech lead; gestão, coordenação e gerência de TI;
- estágios, trainees e aprendizes nessas áreas.

**NAO_TI** (cargos que o TCC exclui, mesmo quando o título cita tecnologia ou informática):
- vendas e área comercial, inclusive de software, informática ou tecnologia (vendedor, consultor ou executivo de vendas,
  SDR/BDR, executivo de contas, pré-vendas, inside sales);
- telecomunicações de campo: instalador, técnico de fibra óptica, rede externa, técnico de campo de provedor de internet;
- ensino: professor, instrutor, tutor ou monitor de informática;
- programador de PCP, de produção, de manutenção, de logística, de obras; programador CNC, de usinagem, CAD/CAM, CLP/PLC;
- automação industrial, eletrônica, eletrotécnica, segurança eletrônica (CFTV, alarmes), refrigeração, elétrica, mecânica;
- recrutamento de tecnologia, cargos administrativos, financeiros ou jurídicos "na área de TI", proteção de dados ou
  privacidade do ponto de vista jurídico;
- marketing digital, redes sociais, e-commerce, tráfego pago, designer gráfico, web designer de marketing, vídeo;
- atendimento, call center (inclusive "suporte receptivo" e "suporte ao cliente" por voz ou chat), backoffice,
  digitação/data entry, "atendente backup" (substituto);
- saúde e outros usos de siglas (ex.: "U.T.I." de unidade de terapia intensiva).

**LIMITROFE**: genuinamente ambíguo (suporte técnico a um produto que não é de TI; suporte remoto a assinantes de
provedor de internet; analista de processos que também automatiza; cargo que mistura TI e outra função em proporções
parecidas).

Decida pelo título e pela descrição mostrada. Anúncios sem descrição são decididos pelo título. Títulos genéricos
("Analista Pleno", "Banco de talentos") são decididos pela descrição: só são TI se a função principal descrita for de TI;
usar um sistema, Excel ou Power BI como ferramenta em cargo de outra área não torna a vaga de TI.

## 2. Lotes `trechos_*`: a competência é exigida do candidato?

Colunas: `chave;rotulo;justificativa`, com `rotulo` igual a `SIM` ou `NAO`. A `chave` é o texto depois de `###`.

O trecho marca entre `<< >>` o termo que a regra reconheceu. Responda `SIM` quando o trecho mostra que a competência
nomeada é exigida, desejada ou faz parte das atividades do cargo. Responda `NAO` quando o termo aparece com outro
sentido (ex.: "redes de lojas", "atendimento ágil"), descreve a empresa e não o candidato ("somos uma empresa
colaborativa"), descreve benefícios, nomeia outra equipe com quem o candidato apenas conversa, é só o nome de um curso
de formação aceito, ou é o nome de uma ferramenta diferente da competência.

O nome da competência resume o que a regra reconhece; consulte `dicionario.md` para ver a expressão regular de cada
uma. "API REST", por exemplo, reúne as menções a APIs em geral, REST ou não, e isso conta como `SIM`. "Liderança"
inclui gestão de pessoas e de equipes.

## 3. Lotes `completa_*`: quais competências a vaga exige?

Colunas: `id;competencias_leitura`, em que `competencias_leitura` lista, separados por ` | `, os nomes exatos das
competências de `dicionario.md` (técnicas e comportamentais) que o texto exige, deseja ou atribui ao candidato.
Use somente nomes do dicionário, escritos exatamente como lá. Para as comportamentais, considere apenas o que é pedido
ao candidato, não a descrição da empresa. Não olhe as expressões regulares para decidir: leia o texto como uma
pessoa leria e marque a competência quando ela aparece com qualquer redação (ex.: "trabalhar bem com outras áreas" pode
ser Trabalho em equipe). Se nenhuma se aplicar, deixe o campo vazio (a linha continua existindo).

## 4. Lotes `experiencia_marcadas_*`: a experiência é exigida?

Colunas: `id;rotulo;justificativa`, com `rotulo` igual a:
- `EXIGE`: a experiência prévia é requisito (ex.: "experiência com suporte técnico", "2 anos de experiência");
- `DESEJAVEL`: é diferencial ou desejável ("será um diferencial experiência em...", "desejável vivência");
- `OFERECE`: é algo que a vaga proporciona ("você vai adquirir experiência"), ou a frase diz que não é necessária;
- `OUTRO`: a palavra aparece com outro sentido ("experiência do cliente", "experiência do usuário").
Se houver mais de uma frase, vale a mais forte (EXIGE > DESEJAVEL > OFERECE > OUTRO).

## 5. Lotes `experiencia_sem_marca_*`: o anúncio exige experiência prévia?

Colunas: `id;rotulo;justificativa`, com `rotulo` igual a `SIM` (o texto exige experiência prévia com qualquer redação
que a regra não reconheceu) ou `NAO`.

## 6. Lotes `requisitos_*`: o requisito se confirma?

Colunas: `chave;rotulo;justificativa`, com `rotulo` igual a `SIM` ou `NAO`, conforme o requisito indicado no item:
- **Diploma concluído**: `SIM` se o trecho pede graduação ou ensino superior concluído (ou cita a graduação sem aceitar
  quem ainda está cursando); `NAO` se a graduação é só desejável, se aceita cursando, ou se o trecho trata de outra coisa
  (curso técnico, pós-graduação opcional, formação da equipe).
- **Graduação em andamento**: `SIM` se o trecho aceita ou pede candidato com graduação em curso; `NAO` se o que está em
  andamento é outra coisa (curso técnico, projeto, ensino médio).
- **Inglês**: `SIM` se o trecho menciona conhecimento da língua inglesa como exigência ou desejo; `NAO` se "inglês"
  aparece com outro sentido (benefício de curso de inglês, nome de empresa).

## Resposta final (curta)

Quantos itens leu, a contagem por rótulo e os padrões de erro das regras que notou (com 1 exemplo cada). Diga se
ficou algum item sem resposta.
