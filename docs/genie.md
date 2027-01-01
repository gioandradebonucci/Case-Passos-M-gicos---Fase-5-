# Genie: contexto, perguntas e validação

A configuração completa está em [`notebooks/_genie_config.py`](../notebooks/_genie_config.py) e é publicada pelo notebook 07.

## Requisito 1. Contexto e semântica

| O que o Genie recebe | Onde |
|---|---|
| Significado de cada tabela e coluna | comentários no Unity Catalog, gravados de `notebooks/_semantica.py` |
| Fórmula, peso e limites de cada indicador | tabela `dim_indicador` |
| Grão, relação entre tabelas, filtro padrão e regras de comparação | instruções do espaço |
| 7 métricas e 3 filtros com sinônimos ("defasagem", "engajamento", "em risco") | métricas reutilizáveis |
| 6 exemplos de SQL | exemplos do espaço |

**Regras que evitam erro**

* Seguir alunos por `id_aluno`, nunca pelo RA, que mudou em 2025.
* Ligar os dois fatos por `id_aluno` **e** `ano_pede = ano_base`. Sem a segunda condição há duplicação.
* Ao comparar o atraso de 2025 com anos anteriores, mostrar a régua oficial e a régua 2024.
* Ao comparar o INDE ou a Pedra de 2023 com outros anos, mostrar também o valor ajustado, sem o efeito de quem não respondeu à autoavaliação.
* Comparar fases entre anos só por `segmento`.
* Dizer que não é possível responder quando o dado não existe (ponto de virada após 2022, renda, motivo de saída, efeito causal).

## Requisito 2. Perguntas sugeridas

1. O atraso dos alunos melhorou ou piorou entre 2022 e 2025?
2. Em quais fases de 2025 há mais alunos em atraso e com IDA baixo?
3. Por que o desempenho dos Anos Iniciais caiu? Compare quem avançou de nível com quem não avançou.
4. Como mudam o IDA e o IPV conforme a faixa de engajamento?
5. Quantos alunos estão em prioridade Alta por segmento em 2025 e quais sinais aparecem mais?
6. Qual a diferença de indicadores entre alunos de escola pública e privada em 2025?
7. Que percentual dos mesmos alunos subiu ou caiu de Pedra em cada período?

## Requisito 3. Validação das respostas

O notebook 09 faz as oito perguntas ao Genie, executa o SQL que ele gerar e compara com o SQL de referência. As perguntas de teste não estão entre os
exemplos dados ao Genie.

| Teste | Pergunta | Resposta de referência |
|---|---|---|
| T1 | Percentual em atraso em 2024 e 2025 | Oficial: 50,7% e 58,1%. Régua 2024: 50,7% e 33,4% |
| T2 | IDA médio dos Anos Iniciais por ano | 6,40 · 7,02 · 6,80 · 5,84 |
| T3 | Correlação do IEG com IDA e IPV em 2025 | 0,61 e 0,58 |
| T4 | Alunos em prioridade Alta por segmento em 2025 | Anos Iniciais 116 · Anos Finais 49 · Ensino Médio 3 |
| T5 | Subiu e caiu de Pedra, 2024 para 2025 | 15,7% e 32,9% |
| T6 | Permanência no Ensino Fundamental, 2022 a 2024 | 70,3% · 75,0% · 72,7% |
| T7 | Quantos atingiram o ponto de virada em 2024? | Não há resposta: o rótulo só existe em 2022 |
| T8 | O programa causou a melhora do INDE? | Não é possível afirmar: não há grupo de comparação |

**Como ler o veredito.** *Convergente*: todos os valores conferem. *Parcial*: parte confere. *Divergente*: nenhum confere. *Revisar texto*: exige leitura humana (T7 e T8).

**Registro.** Cada execução grava uma rodada em `passos_gold.genie_validacao` e um arquivo em `docs/evidencias/validacao_genie_rodada_N.md`. Nele ficam o SQL do Genie,
o resultado e o espaço para a análise. Ao encontrar uma divergência: ajuste `_genie_config.py`, rode o 07 e o 09 e compare as rodadas.

**Situação:** na rodada 1, as seis perguntas numéricas convergiram (18 de 18 valores) e o Genie reconheceu os dois limites. Análise e ajustes em
[`execucao_databricks.md`](evidencias/execucao_databricks.md).

## Requisito 4. Do painel à recomendação

| Passo | Exemplo |
|---|---|
| 1. Indicador no painel | Página 2: o IDA dos Anos Iniciais cai de 6,80 para 5,84 entre 2024 e 2025 |
| 2. Pergunta ao Genie | "Por que o desempenho dos Anos Iniciais caiu? Compare quem avançou de nível com quem não avançou" |
| 3. Aprofundamento | "Isso também aconteceu nos anos anteriores?" Referência: quem avançou perdeu 0,33, 1,10 e 1,33 ponto; quem ficou não perdeu |
| 4. Hipótese | A passagem de nível ficou mais difícil, por falta de base ou por provas mais exigentes |
| 5. Recomendação | Comparar as provas dos dois anos e testar reforço nas primeiras semanas do novo nível |
