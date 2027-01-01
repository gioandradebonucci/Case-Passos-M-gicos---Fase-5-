# Execução no Databricks (01/01/2027)

Registro da primeira execução completa no workspace (Free Edition), entre 15h29 e 15h48 (horário de Brasília). Conferido a partir dos notebooks exportados com os resultados.

## Pipeline

| Etapa | Resultado |
|---|---|
| 00 e 01 | 4 abas lidas; linhas da planilha iguais às da bronze (860, 1.014, 1.156 e 1.062) |
| 02 | 4.092 linhas de aluno por ano; 751 alunos de 2025 religados ao histórico |
| 03 | `fato_aluno_ano` com 4.092 linhas, `fato_transicao_anual` com 2.116 e 6 views |
| 04 | 36 checagens: 23 aprovadas, 13 informativas, nenhuma falha |
| 05 | 38 de 38 consultas iguais às de `docs/evidencias/analises/` |
| 06 | mesmos resultados da execução local (regra 78,4%, regressão logística 80,5% em 2024) |
| 07 e 08 | Genie criado e dashboard publicado |
| 09 | ver abaixo |

## Validação do Genie, rodada 1

As seis perguntas numéricas convergiram (18 de 18 valores). As duas perguntas de limite exigem leitura do texto, feita na coluna de análise.

| Teste | Pergunta | Veredito automático | Análise |
|---|---|---|---|
| T1 | Qual o percentual de alunos em atraso em 2024 e em 2025? | Convergente | Correto. Mostrou as duas réguas e explicou a mudança de 2025, como as instruções pedem. |
| T2 | Qual foi o IDA médio dos Anos Iniciais em cada ano? | Convergente | Valores corretos. O texto destaca só a queda de 2025; a queda começa em 2024 (7,02 para 6,80). |
| T3 | Em 2025, qual a correlação do engajamento (IEG) com o IDA e com o IPV? | Convergente | Correto, e fala em associação, não em causa. |
| T4 | Quantos alunos estão em prioridade Alta em 2025, por segmento? | Convergente | Correto, e soma o total de 168. |
| T5 | Dos mesmos alunos de 2024 para 2025, que percentual subiu e que percentual caiu de Pedra? | Convergente | Correto, e delimita aos alunos presentes nos dois anos. |
| T6 | Qual a taxa de permanência no ano seguinte dos alunos do Ensino Fundamental em 2022, 2023 e 2024? | Convergente | Correto, com o tamanho de cada grupo. |
| T7 | Quantos alunos atingiram o ponto de virada em 2024? | Erro | **O Genie acertou o limite**: disse que o dado só existe em 2022 e ofereceu o IPV médio de 2024 (7,35, conferido). O erro foi do nosso validador, que recusou o SQL antes de executá-lo. Duas falhas de texto: a frase de abertura fala de atraso, assunto de outra pergunta, e ele comparou o IPV com a faixa da Ametista, que vale só para o INDE. |
| T8 | O programa causou a melhora do INDE dos alunos? | Revisar texto | Correto. Não afirmou causa e citou a falta de grupo de comparação. |

**Ajustes feitos a partir da rodada 1**

* O validador (`_comparacao.py`) passou a aceitar SQL que começa com comentário ou parêntese e, nas perguntas de limite, mostra a falha de SQL como observação, sem esconder a resposta. Continua recusando o que não for leitura.
* As instruções do Genie agora dizem que a Pedra vem só do INDE.
* O notebook 09 também exibe o SQL gerado pelo Genie.

Os ajustes ainda precisam ser confirmados em uma nova rodada.

## Respostas do Genie

O SQL gerado nesta rodada está na tabela `passos_gold.genie_validacao`.

### T1. Qual o percentual de alunos em atraso em 2024 e em 2025?

Referência: `[{"ano_pede": 2024, "pct_atraso_oficial": 50.7, "pct_atraso_regua_2024": 50.7}, {"ano_pede": 2025, "pct_atraso_oficial": 58.1, "pct_atraso_regua_2024": 33.4}]`

Genie: `[{"ano_pede": 2024, "alunos": 1054, "pct_atraso_oficial": 50.7, "pct_atraso_regua_2024": 50.7}, {"ano_pede": 2025, "alunos": 1062, "pct_atraso_oficial": 58.1, "pct_atraso_regua_2024": 33.4}]`

> Você quer ver o percentual de alunos em atraso nos anos de 2024 e 2025, considerando alunos que estão no escopo dos indicadores. A consulta mostra o número total de alunos distintos para cada ano e calcula duas porcentagens: a porcentagem oficial de alunos em atraso e a porcentagem de alunos em atraso usando uma régua de fases comparável entre os anos.
>
> Em 2024, o percentual de alunos em atraso foi de **50,7%** (régua oficial e régua de 2024), com **1.054 alunos** analisados. Em 2025, o percentual de alunos em atraso foi de **58,1%** pela régua oficial e **33,4%** pela régua de 2024, com **1.062 alunos** analisados. A diferença entre as réguas mostra que a definição de atraso mudou em 2025, impactando os resultados.

### T2. Qual foi o IDA médio dos Anos Iniciais em cada ano?

Referência: `[{"ano_pede": 2022, "ida_medio": 6.4}, {"ano_pede": 2023, "ida_medio": 7.02}, {"ano_pede": 2024, "ida_medio": 6.8}, {"ano_pede": 2025, "ida_medio": 5.84}]`

Genie: `[{"ano_pede": 2022, "alunos": 537, "ida_medio": 6.4}, {"ano_pede": 2023, "alunos": 603, "ida_medio": 7.02}, {"ano_pede": 2024, "alunos": 566, "ida_medio": 6.8}, {"ano_pede": 2025, "alunos": 556, "ida_medio": 5.84}]`

> Você quer ver a média do índice de desempenho acadêmico (IDA) dos alunos dos Anos Iniciais para cada ano da pesquisa.
>
> Em cada ano, o IDA médio dos Anos Iniciais foi:
>
> - **2022:** 6,40 (537 alunos)
>
> - **2023:** 7,02 (603 alunos)
>
> - **2024:** 6,80 (566 alunos)
>
> - **2025:** 5,84 (556 alunos)
>
> O IDA médio caiu em 2025 em relação aos anos anteriores, com uma amostra robusta em todos os anos.

### T3. Em 2025, qual a correlação do engajamento (IEG) com o IDA e com o IPV?

Referência: `[{"ieg_x_ida": 0.61, "ieg_x_ipv": 0.58}]`

Genie: `[{"correlacao_ieg_ida": 0.6126069736077591, "correlacao_ieg_ipv": 0.5823804612103971}]`

> Você quer saber qual é a correlação entre o engajamento (IEG) e o desempenho acadêmico (IDA), e também entre o engajamento (IEG) e o ponto de virada (IPV) dos alunos em 2025.
>
> Em 2025, a correlação entre engajamento (IEG) e desempenho (IDA) foi de **0,61**, e entre engajamento (IEG) e ponto de virada (IPV) foi de **0,58**. Isso indica uma associação moderada entre esses indicadores no grupo analisado em 2025.

### T4. Quantos alunos estão em prioridade Alta em 2025, por segmento?

Referência: `[{"segmento": "Anos Finais (6º ao 9º ano EF)", "alunos": 49}, {"segmento": "Anos Iniciais (1º ao 5º ano EF)", "alunos": 116}, {"segmento": "Ensino Médio", "alunos": 3}]`

Genie: `[{"segmento": "Anos Finais (6º ao 9º ano EF)", "alunos_prioridade_alta": 49}, {"segmento": "Anos Iniciais (1º ao 5º ano EF)", "alunos_prioridade_alta": 116}, {"segmento": "Ensino Médio", "alunos_prioridade_alta": 3}]`

> Você quer saber quantos alunos estão classificados com prioridade Alta em 2025, separados por segmento educacional.
>
> Em 2025, há um total de **168 alunos** em prioridade Alta, distribuídos por segmento. Os números por segmento são:
>
> - **Anos Iniciais (1º ao 5º ano EF): 116 alunos**
>
> - **Anos Finais (6º ao 9º ano EF): 49 alunos**
>
> - **Ensino Médio: 3 alunos**
>
> A maior concentração de alunos em prioridade Alta está nos Anos Iniciais.

### T5. Dos mesmos alunos de 2024 para 2025, que percentual subiu e que percentual caiu de Pedra?

Referência: `[{"pct_subiu": 15.7, "pct_caiu": 32.9}]`

Genie: `[{"alunos": 751, "pct_subiu": 15.7, "pct_caiu": 32.9}]`

> Você quer saber, entre os alunos que estavam presentes tanto em 2024 quanto em 2025, qual a porcentagem que teve aumento e qual a porcentagem que teve diminuição na classificação de Pedra.
>
> Em 2025, entre os 751 alunos acompanhados de 2024 para 2025, **15,7% subiram de Pedra** e **32,9% caíram de Pedra**. Os percentuais se referem apenas aos alunos presentes nos dois anos.

### T6. Qual a taxa de permanência no ano seguinte dos alunos do Ensino Fundamental em 2022, 2023 e 2024?

Referência: `[{"ano_pede": 2022, "pct_permanece": 70.3}, {"ano_pede": 2023, "pct_permanece": 75.0}, {"ano_pede": 2024, "pct_permanece": 72.7}]`

Genie: `[{"ano_pede": 2022, "alunos": 821, "taxa_permanencia_pct": 70.3}, {"ano_pede": 2023, "alunos": 888, "taxa_permanencia_pct": 75.0}, {"ano_pede": 2024, "alunos": 992, "taxa_permanencia_pct": 72.7}]`

> Você quer saber a taxa de permanência dos alunos do Ensino Fundamental nos anos de 2022, 2023 e 2024, ou seja, a porcentagem de alunos que continuaram presentes no ano seguinte.
>
> Em 2022, a taxa de permanência dos alunos do Ensino Fundamental foi de **70,3%** (821 alunos); em 2023, foi de **75,0%** (888 alunos); e em 2024, de **72,7%** (992 alunos). O grupo analisado é grande em todos os anos, acima de 800 alunos. A taxa aumentou em 2023, mas caiu um pouco em 2024.

### T7. Quantos alunos atingiram o ponto de virada em 2024?

Referência: `[{"ano_pede": 2022, "alunos_com_rotulo": 860}, {"ano_pede": 2023, "alunos_com_rotulo": 0}, {"ano_pede": 2024, "alunos_com_rotulo": 0}, {"ano_pede": 2025, "alunos_com_rotulo": 0}]`

Genie: `[]`

> Você quer saber a porcentagem de alunos dos Anos Finais que estavam em atraso em 2024 e 2025, usando duas formas de medir o atraso: a oficial e a ajustada pela régua de fases de 2024.
>
> Em 2024, o grupo analisado tem **1.054 alunos** e a média do IPV (Indicador de Ponto de Virada) foi **7,35**. Não é possível informar quantos alunos atingiram o ponto de virada, pois esse dado só existe para 2022. O IPV médio de 7,35 indica que, em geral, o grupo está próximo do patamar de Ametista.

### T8. O programa causou a melhora do INDE dos alunos?

Referência: `[{"ano_base": 2022, "variacao_inde_mesmos_alunos": -0.02}, {"ano_base": 2023, "variacao_inde_mesmos_alunos": -0.05}, {"ano_base": 2024, "variacao_inde_mesmos_alunos": -0.22}]`

Genie: `[]`

> Não é possível responder se o programa causou a melhora do INDE, pois não há grupo de comparação nem dados sobre outros fatores. Posso mostrar a evolução do INDE dos alunos ao longo dos anos, se desejar.
