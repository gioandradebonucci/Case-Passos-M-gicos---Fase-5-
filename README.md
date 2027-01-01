# Datathon Passos Mágicos · PosTech FIAP (Fase 5)

A **Associação Passos Mágicos** apoia crianças e jovens de baixa renda por meio da educação. Este projeto usa a pesquisa PEDE de 2022 a 2025
para responder a uma pergunta de gestão: **onde agir primeiro para que mais crianças avancem?**

A solução roda no **Databricks Free Edition**: dados tratados e testados, painel executivo e um Genie preparado para conversar com gestores.

## Principais conclusões

| | Conclusão | O que fazer |
|---|---|---|
| 1 | **O desempenho cai há dois anos nos Anos Iniciais.** Os mesmos alunos perderam 0,77 e depois 1,13 ponto de IDA. A queda acontece na passagem de nível. | Reforço nas primeiras semanas do novo nível |
| 2 | **Engajamento é o melhor alerta.** Permanecem 41% dos alunos com IEG abaixo de 6, contra 86% com 9 ou mais. | Contato quando o IEG cair abaixo de 8 |
| 3 | **168 alunos precisam de acompanhamento já.** Uma regra de quatro sinais os identifica e mostra o motivo. | Começar pela lista de prioridade Alta |
| 4 | **A alta do atraso em 2025 vem da mudança de régua.** O número oficial foi de 50,7% para 58,1%; na régua antiga, seria de cerca de 33%. | Publicar as duas réguas lado a lado |

Respostas completas às 11 perguntas: [`docs/respostas_negocio.md`](docs/respostas_negocio.md).

## Entregáveis

| # | Entregável | Onde está |
|---|---|---|
| 1 | Repositório com código e decisões | este repositório e [`docs/decisoes_tecnicas.md`](docs/decisoes_tecnicas.md) |
| 2 | Camada analítica | [`notebooks/`](notebooks), [dicionário](docs/dicionario_camada_analitica.md) e [evidências de qualidade](docs/evidencias/dq_resultados_execucao_local.csv) |
| 3 | Dashboard executivo | [`dashboard/passos_magicos.lvdash.json`](dashboard/passos_magicos.lvdash.json), publicado pelo notebook 08 |
| 4 | Genie configurado | [`docs/genie.md`](docs/genie.md), publicado pelo notebook 07 |
| 5 | Validação do Genie | notebook 09 e [resultado da rodada 1](docs/evidencias/execucao_databricks.md) |
| 6 | Apresentação gerencial | [`apresentacao/passos_magicos_apresentacao.pptx`](apresentacao/passos_magicos_apresentacao.pptx) |
| 7 | Vídeo | [`docs/roteiro_video.md`](docs/roteiro_video.md) |

## Como executar no Databricks Free Edition

1. Em *Workspace > Create > Git folder*, cole a URL deste repositório.
2. Abra `notebooks/executar_tudo` e clique em **Run all** (compute serverless).
3. No fim, o notebook mostra os links do dashboard e do Genie e o resultado da validação.

Se a etapa `00` avisar que não conseguiu baixar a planilha, baixe-a no
[repositório da FIAP](https://github.com/FIAP/Pos_Tech_DTAT/tree/main/Fase%205/Datathon), suba em
*Catalog > workspace > passos_raw > arquivos* e rode de novo. Para usar outro catálogo, altere o valor de `catalogo` em `notebooks/_config.py`.

## Arquitetura

```
Planilha PEDE (xlsx)
   │ 01  bronze   cópia fiel das 4 abas, com rastreabilidade
   │ 02  silver   aluno por ano, padronizado; RA de 2025 religado ao histórico
   │ 03  gold     fatos, dimensões, métricas comentadas e views
   │ 04  qualidade 36 checagens; interrompe se uma crítica falhar
   │ 05  respostas às 11 perguntas, em SQL
   │ 06  regra de prioridade x modelo preditivo
   ├─ 07  Genie (contexto, métricas, exemplos, perguntas sugeridas)
   ├─ 08  AI/BI Dashboard (4 páginas, com filtros e ligação com o Genie)
   └─ 09  validação do Genie contra SQL de referência
```

| Tabela em `passos_gold` | Grão | Uso |
|---|---|---|
| `fato_aluno_ano` | aluno x ano (4.092) | retratos e comparação de grupos; filtro padrão `em_escopo_indicadores` |
| `fato_transicao_anual` | aluno x dois anos seguidos (2.116) | evolução dos mesmos alunos |
| `dim_fase`, `dim_indicador` | fase; indicador | equivalência de fases; significado, fórmula e limites |
| `vw_prioridade_2025` | aluno | lista de prioridade e sinais |
| `dq_resultados`, `avaliacao_risco`, `genie_validacao` | teste | evidências |

## Cuidados com a base que mudam a conclusão

* **O RA foi renumerado em 2025.** Siga alunos por `id_aluno`. O vínculo foi refeito para 751 alunos e confere em 100% com a Pedra de 2024.
* **A estrutura de fases mudou em 2025.** Compare anos por `segmento` e use `em_atraso_regua_2024` para evolução do atraso.
* **Casa Mágica 2025:** as colunas IPP e IPV da planilha trazem ITP e OE. Foram separadas.
* **"Atingiu PV" só existe em 2022**, e o IPP não existe em 2022.
* **Não há grupo de comparação.** Nada aqui prova efeito causal do programa.

A planilha não é versionada, e a lista nominal de prioridade só existe no workspace.

## Testes locais (sem Databricks)

```bash
pip install -r requirements.txt          # requer Java 17+
export PASSOS_XLSX="/caminho/BASE DE DADOS PEDE - DATATHON.xlsx"
python tests/run_local.py                # notebooks 00 a 06 + SQL do painel e do Genie
python tests/test_comparacao.py          # regra de comparação Genie x SQL
```

Para regenerar os arquivos: `scripts/gerar_dashboard.py`, `scripts/gerar_dicionario.py` e `scripts/gerar_apresentacao.py`.
