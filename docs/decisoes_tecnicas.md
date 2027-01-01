# Decisões técnicas e qualidade dos dados

Este documento registra **o que encontramos na base, o que decidimos fazer e por quê**. Cada decisão
tem a evidência que a sustenta e a checagem automática correspondente em `notebooks/04_qualidade_dados.py`
(tabela `passos_gold.dq_resultados`).

**Fonte dos dados:** `BASE DE DADOS PEDE - DATATHON.xlsx` do repositório oficial
[FIAP/Pos_Tech_DTAT · Fase 5/Datathon](https://github.com/FIAP/Pos_Tech_DTAT/tree/main/Fase%205/Datathon),
com 4 abas: PEDE2022 (860 alunos), PEDE2023 (1.014), PEDE2024 (1.156) e PEDE2025 (1.062).
**Referência metodológica:** `PEDE_ Pontos importantes - 2025.pdf` (mesma pasta). O "Dicionário de dados antigo"
cobre colunas de 2020-2022 e serve apenas de apoio conceitual.

---

## 1. Arquitetura

Medalhão em três camadas no Unity Catalog (catálogo `workspace` do Free Edition):

```
Volume passos_raw.arquivos (xlsx original, intocado)
        │  01_bronze_ingestao
        ▼
passos_bronze.pede_2022..2025  (1 tabela por aba, tudo texto, + arquivo/aba/linha/data de ingestão)
        │  02_silver_padronizacao
        ▼
passos_silver.aluno_ano · crosswalk_ra_2025 · historico_pedra · recomendacao_avaliador
        │  03_gold_camada_analitica
        ▼
passos_gold.fato_aluno_ano · fato_transicao_anual · dim_fase · dim_indicador · vw_*
        │  04_qualidade_dados (36 checagens) · 05_analises_negocio · 06_avaliacao_regra_risco
        ▼
AI/BI Dashboard (08)  +  Genie (07)  ──►  09_validar_genie (Genie x SQL de referência)
```

| Decisão | Motivo |
|---|---|
| Bronze 100% texto | A planilha mistura tipos na mesma coluna (`INDE 2024` tem números e `INCLUIR`; datas como texto e como data). Gravar como texto evita perda silenciosa e deixa toda conversão explícita e testável na silver. |
| Uma tabela bronze por aba | As abas têm colunas diferentes (42 a 51). Unir só depois do de-para explícito (`MAPA_COLUNAS`). |
| Formato longo na silver/gold (aluno × ano) | Permite comparar anos com `GROUP BY ano_pede` em vez de colunas `INDE_22`, `INDE_23`..., o que simplifica o SQL e o Genie. |
| `fato_transicao_anual` separada | Perguntas de evolução (Q2, Q7, Q9, Q10) precisam do mesmo aluno em dois anos. A tabela pronta evita self-joins no dashboard e reduz erros do Genie. |
| Comentários de tabela e coluna gravados no UC a partir de um único arquivo (`_semantica.py`) | São o contexto semântico que o Genie lê (Requisito 1). O dicionário em `docs/` é gerado do mesmo arquivo, então documentação e catálogo não divergem. |
| Pandas só na leitura do xlsx; transformações em PySpark/SQL | O Spark não lê xlsx nativamente. Daí em diante tudo roda no Spark, como no ambiente de produção. |

---

## 2. Problemas encontrados na base e tratamento

### 2.1 RA renumerado em 2025 (crítico para qualquer análise longitudinal)

**Evidência.** Comparando o mesmo RA em anos consecutivos:

| Par de anos | RAs em comum | Gênero coincide | Data de nascimento coincide |
|---|---|---|---|
| 2023 → 2024 | 765 | 100% | 98,8% (após a correção do item 2.4) |
| 2024 → 2025 | 621 | **48,6%** | **0,2%** |

Gênero coincidindo em ~50% é exatamente o esperado por acaso: em 2025 o `RA-1` não é o mesmo aluno que o `RA-1` de 2024.
A aba 2025 recomeça a numeração (`RA-1`, `RA-2`...) e o campo `Nome` (`Aluno-1`...) acompanha o RA novo.

**Tratamento.** A aba 2025 traz o `INDE 24` de cada aluno. O vínculo é feito por
**data de nascimento + gênero + INDE 2024 arredondado a 3 casas**, aceitando apenas pares 1-para-1 (`silver.crosswalk_ra_2025`).

| Resultado | Alunos 2025 |
|---|---|
| Vinculado ao RA histórico | 751 |
| Sem histórico (sem `INDE 24`, majoritariamente ingressantes de 2025) | 308 |
| Não encontrado / ambíguo (descartado) | 3 |

**Validação independente (C13):** para os 751 vinculados, a coluna `Pedra 24` da aba 2025 bate com a Pedra oficial
de 2024 do aluno vinculado em **100%** dos casos; gênero e ano de nascimento também coincidem em 100% (C14_2024).

**Consequência para a análise.** Use sempre `id_aluno` (nunca `ra_planilha`) para seguir alunos entre anos.
Alunos de 2025 sem histórico recebem `id_aluno = 'RA25-<n>'`, que não colide com RAs antigos.

### 2.2 Estrutura de fases diferente em 2025

**Evidência.** O PDF de 2025 documenta a reorganização (ALFA a Fase 10, mais 11 Casa Mágica, 12 Universitários,
13 Formados) e a tabela "Correspondência das Fases 2024 x 2025". O formato da coluna também muda: `0..7` (2022),
`FASE n` (2023), fase + turma como `3B` (2024 e 2025).

**Tratamento.**
1. `fase_num` extraído por uma regra única (`ALFA` = 0; senão o número inicial).
2. `dim_fase` aplica a correspondência oficial para obter `nivel_2025_min/max`, `ano_escolar_min/max` e `segmento`.
3. **Segmento** (Anos Iniciais, Anos Finais, Ensino Médio, Casa Mágica, Universitários, Formados) é o nível de
   comparação recomendado entre anos: toda correspondência 1-para-2 da tabela oficial (ex.: Fase 5 → Fases 6 e 7)
   fica dentro do mesmo segmento, então a classificação não é ambígua.

**Validação empírica.** Com o vínculo do item 2.1, os alunos presentes em 2024 e 2025 avançam de forma coerente
com a tabela + 1 ano de promoção (ex.: Fase 1/2024 → Fase 3/2025 em 112 de 143 casos; todos os 15 alunos da turma 7E
de 2024 que foram vinculados estão na Fase 11/Casa Mágica em 2025).

**Premissa documentada.** A tabela oficial compara 2024 x 2025; assumimos que 2022 e 2023 usam a mesma estrutura de
2024. Suporte: as transições 2022→2023 e 2023→2024 são quase todas "mesma fase ou +1".

**Atenção.** `fase_num` de anos com esquemas diferentes **não** deve ser comparado diretamente. A `defasagem` oficial vale para o
retrato de cada ano, mas **não** para comparar 2025 com os anteriores: ver item 2.11.

### 2.3 Casa Mágica (EM técnico com bolsa)

| Ano | Como identificar | Alunos |
|---|---|---|
| 2022 | Não identificável (turmas só por letra) | - |
| 2023 | Fase 7, turma `7E` | 13 |
| 2024 | Fase 7, turma `7E` | 25 |
| 2025 | Fase 11 | 30 |

Em 2025 o INDE da Casa Mágica usa outra fórmula: `0,5·IDA + 0,1·(IEG + IAA + IPS + ITP + OE)`, sem IAN.
**Na planilha, ITP e OE vêm nas colunas `IPP` e `IPV`** (confirmado por regressão: pesos 0,1 e 0,1 com erro zero).
A silver move esses valores para `itp` e `oe` e deixa `ipp`/`ipv` nulos nessas linhas, para que médias de IPP/IPV não
misturem indicadores diferentes. A coluna `metodologia_inde` marca essas linhas (C11).

### 2.4 Datas e idades em 2023

* **Datas de nascimento**: 461 linhas vêm como texto `M/D/AAAA` (corretas); 304 vêm como data do Excel com **dia e mês
  invertidos** (só 5,9% coincidem com 2024; após inverter, 92,1% coincidem). A silver inverte essas datas. Datas
  inválidas após a inversão (dia > 12) ficam nulas.
* **Idade**: 399 células gravadas como data do Excel (`1900-01-11` = 11 anos). Convertidas para o número de anos.
* 2022 só tem `Ano nasc` (`data_nascimento` nula).

### 2.5 Pedra

* Grafias diferentes (`Ágata`/`Agata`) padronizadas para `Ágata`; ordem 1 = Quartzo ... 4 = Topázio.
* 2024: 38 alunos (Fase 9, Formados) com `INCLUIR` em Pedra e INDE → `pedra_status = 'Pendente (INCLUIR)'` e INDE nulo.
* **Cortes do INDE**: o dicionário antigo indica 5,506 / 6,868 / 8,230, mas os dados 2022-2025 seguem **6 / 7 / 8**
  (Quartzo ≤ 6; Ágata ≤ 7; Ametista < 8; Topázio ≥ 8). Divergem 23 de 3.907 linhas (C10), quase todas de 2022,
  com INDE entre 7,00 e 7,03 ou 8,00 e 8,06 (arredondamento diferente naquele ano). **Usamos a Pedra oficial da planilha**;
  `pedra_pela_regra` existe só para validação.

### 2.6 INDE e pesos

Regressão linear do INDE sobre os indicadores, por ano:

| Ano | Pesos estimados | Erro (RMSE) |
|---|---|---|
| 2023, 2024, 2025 | IAN 0,1 · IDA 0,2 · IEG 0,2 · IAA 0,1 · IPS 0,1 · IPP 0,1 · IPV 0,2 | ≈ 0 |
| 2022 | aproximado (a aba não traz IPP) | 0,11 |

`inde_recalculado` reproduz o INDE da planilha em todas as 3.047 linhas de 2023-2025 com diferença máxima de 0,015 (C09),
usando `iaa_original`. Ou seja, o INDE oficial contou como zero a autoavaliação de quem não respondeu (ver 2.8).

### 2.7 Campos que só existem em alguns anos

| Campo | Disponível | Implicação |
|---|---|---|
| `atingiu_pv` (Ponto de Virada sim/não) | só 2022 (113 "Sim" de 860) | Q7/Q9: o rótulo binário só permite modelo supervisionado em 2022; nos demais anos usar o IPV numérico |
| `indicado_bolsa`, `rec_psicologia`, destaques, rankings | só 2022 | análises qualitativas restritas a 2022 |
| `ipp` | 2023-2025 (aba 2022 não tem IPP) | IPP não entra em comparações com 2022 |
| `escola` | 2024-2025 | - |
| Recomendações de avaliadores | só 2022 tem texto | `silver.recomendacao_avaliador` |

### 2.8 Valores atípicos e autoavaliação sem resposta

| Caso | Volume | Decisão | Motivo |
|---|---|---|---|
| IAA = 0 | 259 linhas: 39, **190**, 20 e 10 (2022 a 2025); 255 no escopo | `iaa` nulo; `iaa_original` e `iaa_sem_resposta` guardam a origem; **o aluno fica** | É provável não resposta, e o INDE oficial a contou como zero |
| IAA 10,002 (2024) e IPV 10,01 (2023) | 122 e 26 alunos | limitar a 10 | Sobra de arredondamento. Efeito nas médias menor que 0,001 |
| IDA = 0 e IEG = 0 | 24 e 8 linhas | manter | Não dá para separar nota zero de prova não feita. Sem eles, a queda do IDA nos Anos Iniciais é a mesma (`q2_sensibilidade_ida_zero`) |
| IPS em degraus (2,52 / 5,0 / 7,52) | todos | manter | É a escala do indicador, não erro |

**Por que o zero de 2023 parece não resposta.** Atinge 20,0% dos alunos, entre 17% e 24% em todas as fases. Esses alunos têm IDA e IEG próximos dos demais
(6,41 contra 6,74; 8,40 contra 8,78) e, nos outros anos, se dão notas acima de 8. É uma inferência: a planilha não informa o motivo.

**Por que não remover os alunos.** Compare as três opções (`q10_alternativas_de_tratamento`, `q10_sensibilidade_autoavaliacao`):

| 2023 | Manter o zero | Remover o aluno | Anular só o IAA (adotado) |
|---|---|---|---|
| Alunos na análise | 931 | 745 | 931 |
| IAA médio | 6,91 | 8,63 | 8,63 |
| IDA médio | 6,67 | 6,74 | 6,67 |
| Correlação IAA x INDE | 0,53 (inflada) | 0,28 | 0,28 |

Remover custaria um quinto do ano e apagaria IDA, IEG e Pedra válidos. Também criaria viés: em 2022, 2024 e 2025, quem não respondeu tem desempenho bem menor
(por exemplo, IDA de 3,87 contra 6,40 em 2024). São justamente alunos que a equipe precisa enxergar.

**Efeito no INDE.** O IAA pesa 0,1. Para quem não respondeu, `inde_ajustado = INDE / 0,9` refaz o índice com os demais indicadores; para os outros, é igual ao oficial.

| | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| INDE oficial | 7,04 | 7,34 | 7,40 | 7,38 |
| INDE ajustado | 7,06 | 7,49 | 7,41 | 7,39 |
| % Quartzo oficial | 15,3 | 7,7 | 10,6 | 11,8 |
| % Quartzo ajustado | 14,7 | 4,1 | 10,2 | 11,6 |

**O que muda.** 2023 foi melhor do que o número oficial mostra: 131 alunos mudariam de Pedra. De 2023 a 2025 o INDE recua um pouco, em vez de ficar estável.
**O que não muda.** O retrato de 2025, a queda do IDA, a regra de prioridade (não usa IAA) e a lista de 168 alunos. Com a Pedra ajustada no desfecho,
a regra acerta 77,8% em 2024, contra 78,4% (`q9_sensibilidade_desfecho`).

INDE e Pedra **oficiais** seguem como número principal, porque são os que a associação divulga. O ajustado é uma estimativa nossa e aparece ao lado quando a comparação envolve 2023.
Checagens: C18 (tratamento), I00 e I03 (volumes e efeito).

### 2.9 Escopo das análises de indicadores

`em_escopo_indicadores = true` quando o aluno tem INDE e não é Universitário/Formado (esses não têm indicadores).
Ficam de fora 83 linhas em 2023 (63 universitários, 13 da Casa Mágica e 7 de outras fases sem INDE) e 102 em 2024
(64 universitários e 38 formados).

**Limitação de permanência:** a aba 2025 não traz Universitários nem Formados. A permanência 2024→2025 do Ensino Médio
(35%) está subestimada, porque quem foi para a universidade sai da base. Compare permanência só dentro dos segmentos
do Ensino Fundamental.

### 2.10 Privacidade

A aba 2025 traz **nomes reais de avaliadores** (as abas anteriores usam `Avaliador-N`). As colunas de avaliador ficam
só na bronze, com acesso restrito; não vão para silver/gold nem para o Genie. Os nomes de alunos já vêm anonimizados.

---

### 2.11 Régua única de defasagem (`defasagem_regua_2024`)

**Problema.** O rótulo da fase ideal mostra que a régua mudou: até 2024, "Fase 2 (5º e 6º ano)" e "Fase 3 (7º e 8º ano)" cobriam dois anos
escolares; em 2025, cada fase cobre um ("Fase 3 (5º ano)", "Fase 4 (6º ano)"). Com degraus menores, a mesma criança soma mais fases de atraso.
Nos Anos Finais, o atraso oficial salta de 41,1% para 73,3% em um ano.

**Tratamento.** Reexpressamos 2025 na régua antiga com duas fontes oficiais: a fase efetiva pela tabela "Correspondência das Fases 2024 x 2025"
e a fase ideal pelo ano escolar escrito no rótulo da planilha. Até 2024 a coluna é igual à oficial (C15).

| % em atraso | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Oficial | 69,9 | 58,4 | 50,7 | 58,1 |
| Régua 2024 | 69,9 | 58,4 | 50,7 | 33,4 |
| Só pela idade (fases regulares) | 69,9 | 58,4 | 58,7 | 42,5 |

**Teste de robustez.** A terceira linha refaz a fase ideal só com a idade, usando a regra que reproduz 100% de 2022 e 2023
(`q1_sensibilidade_idade`). Ela coincide com o oficial em 71% dos casos de 2024, provavelmente porque a idade foi apurada em outra data.

**Conclusão.** O valor exato depende do método (33% a 43%), mas a direção não: na régua antiga, 2025 não mostra piora. É uma **estimativa nossa**
e não substitui o número oficial.

### 2.12 Regra de prioridade

Um ponto para cada sinal: IEG < 8, IDA < 5, IPV < 6,5 e `defasagem_regua_2024` < 0. Alta = 3 ou 4; Média = 2; Baixa = 0 ou 1.

| Decisão | Motivo |
|---|---|
| Regra de pontos, e não modelo | No teste de 2024, com a mesma lista de 185 alunos, acerta 78,4%, contra 80,5% da regressão logística, e explica o motivo de cada caso. |
| Desfecho = saiu da base ou ficou com INDE até 6 | São os dois resultados que a equipe quer evitar e que os dados permitem observar. O motivo da saída não existe na base. |
| Só Anos Iniciais e Finais na avaliação | No Ensino Médio, a saída se confunde com conclusão e ida à universidade. |
| Régua 2024 no sinal de defasagem | Com a régua oficial de 2025, o sinal dispararia para 58% dos alunos e perderia poder de separação. |

**Limitação.** Os limites foram escolhidos com base nesta mesma amostra; o desempenho pode estar um pouco otimista. Reavaliar com 2026.

### 2.13 Dashboard e Genie como código

O painel (`dashboard/passos_magicos.lvdash.json`) e o Genie (`notebooks/_genie_config.py`) ficam no repositório. Isso permite revisar, recriar
em outro workspace e registrar cada ajuste. Os conjuntos de dados do painel são no nível do aluno, para que os filtros recalculem os percentuais.

---

## 3. Como reproduzir

Rode `notebooks/executar_tudo` no Databricks. Passo a passo no [README](../README.md). O `04` interrompe a execução se uma checagem crítica falhar.

Teste local, sem Databricks: `python tests/run_local.py` com `PASSOS_XLSX` apontando para a planilha. Executa os notebooks 00 a 06 em PySpark e confere
o SQL do painel e do Genie. Resultados em `docs/evidencias/`.
