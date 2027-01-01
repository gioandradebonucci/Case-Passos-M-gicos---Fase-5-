# Dicionário da camada analítica

> Gerado automaticamente por `scripts/gerar_dicionario.py` a partir de `notebooks/_semantica.py`. Não edite à mão: altere `_semantica.py` e rode o script.

## Sumário

- [`passos_gold.fato_aluno_ano`](#passos_goldfato_aluno_ano) - Tabela principal de análise: uma linha por aluno e ano, com todos os indicadores, Pedra, defasagem, segmento e flags. Filtro padrão: em_escopo_indicadores = true.
- [`passos_gold.fato_transicao_anual`](#passos_goldfato_transicao_anual) - Uma linha por aluno presente em dois anos consecutivos, com valores no ano base e no seguinte e as variações (deltas). Base para evolução, trajetórias e risco.
- [`passos_gold.dim_fase`](#passos_golddim_fase) - Dimensão de fases: equivalência entre a estrutura antiga (2022-2024) e a nova (2025), ano escolar e segmento.
- [`passos_gold.dim_indicador`](#passos_golddim_indicador) - Dimensão de indicadores PEDE: significado, fórmula, escala, pesos no INDE e limitações.
- [`passos_silver.aluno_ano`](#passos_silveraluno_ano) - Uma linha por aluno e ano PEDE (2022-2025), com colunas padronizadas e fases harmonizadas.
- [`passos_silver.crosswalk_ra_2025`](#passos_silvercrosswalk_ra_2025) - Vínculo entre o RA renumerado de 2025 e o RA histórico (2022-2024), por data de nascimento + gênero + INDE 2024.
- [`passos_silver.historico_pedra`](#passos_silverhistorico_pedra) - Histórico de Pedra (2020-2025) e INDE (2022-2025) por aluno, consolidado de todas as abas.
- [`passos_silver.recomendacao_avaliador`](#passos_silverrecomendacao_avaliador) - Recomendações dos avaliadores em formato longo (só 2022 tem dados).
- [`passos_gold.vw_*`](#views) - views agregadas
- [Indicadores](#indicadores)
- [Equivalência de fases](#equivalência-de-fases)

## passos_gold.fato_aluno_ano

Tabela principal de análise: uma linha por aluno e ano, com todos os indicadores, Pedra, defasagem, segmento e flags. Filtro padrão: em_escopo_indicadores = true.

| Coluna | Descrição |
|---|---|
| `id_aluno` | Identificador do aluno estável entre anos. 2022-2024 = RA da planilha. 2025 = RA histórico recuperado pela tabela crosswalk_ra_2025; alunos de 2025 sem histórico recebem 'RA25-<n>'. Use esta coluna para acompanhar o mesmo aluno ao longo do tempo. |
| `ano_pede` | Ano da pesquisa PEDE (2022, 2023, 2024 ou 2025). |
| `ra_planilha` | RA exatamente como está na aba do ano. Atenção: em 2025 o RA foi renumerado e NÃO identifica o mesmo aluno dos anos anteriores. |
| `genero` | Gênero padronizado (Feminino/Masculino). Em 2022 vinha como Menina/Menino. |
| `data_nascimento` | Data de nascimento padronizada (nula em 2022, que só traz o ano). Em 2023 as datas com dia e mês invertidos foram corrigidas. |
| `ano_nascimento` | Ano de nascimento. |
| `idade` | Idade informada na planilha do ano. Em 2023, idades gravadas como data do Excel (1900-01-dd) foram convertidas para o número de anos. |
| `ano_ingresso` | Ano em que o aluno entrou na Passos Mágicos. |
| `anos_no_programa` | ano_pede - ano_ingresso (0 = ingressante no ano). |
| `ingressante` | Verdadeiro se o aluno entrou no próprio ano da pesquisa. |
| `instituicao_ensino` | Instituição de ensino como informada na planilha (texto original, sem padronização). |
| `tipo_instituicao` | Tipo de instituição padronizado: Pública, Privada (bolsa/parceria), Concluiu EM/Universitário, Outros. |
| `escola` | Nome da escola (disponível em 2024 e 2025). |
| `fase_planilha` | Valor original da coluna Fase (formato varia: 0-7 em 2022, 'FASE n' em 2023, fase+turma como '3B' em 2024/2025). |
| `turma` | Turma original da planilha. |
| `esquema_fase` | 'antigo' (estrutura de fases de 2022-2024) ou 'novo' (estrutura reorganizada em 2025). Fases de esquemas diferentes não são comparáveis diretamente: use segmento ou ano_escolar_*. |
| `fase_num` | Número da fase no esquema do próprio ano (0 = ALFA). |
| `fase_nome` | Nome da fase no esquema do próprio ano. |
| `casa_magica` | Verdadeiro para alunos da Casa Mágica (turma 7E em 2023/2024; Fase 11 em 2025). Em 2022 não é identificável. |
| `alfa_grupo` | Subgrupo do ALFA (G0/G1 ou G2/G3), quando informado na turma. |
| `nivel_2025_min` | Fase equivalente na estrutura de 2025 (limite inferior), pela tabela oficial de correspondência. |
| `nivel_2025_max` | Fase equivalente na estrutura de 2025 (limite superior). Difere do mínimo quando uma fase antiga corresponde a duas novas. |
| `ano_escolar_min` | Ano escolar equivalente ao nível do aluno (1-9 = EF, 10-12 = 1º-3º EM), limite inferior. |
| `ano_escolar_max` | Ano escolar equivalente, limite superior. |
| `ano_escolar_rotulo` | Rótulo legível do ano escolar equivalente (ex.: '6º ano EF', '8º ano EF a 9º ano EF'). |
| `segmento` | Segmento educacional harmonizado entre anos: Anos Iniciais, Anos Finais, Ensino Médio, Casa Mágica, Universitários, Formados. Use para comparar fases entre anos. |
| `segmento_ordem` | Ordem de exibição do segmento (1 a 6). |
| `fase_ideal_planilha` | Fase ideal original da planilha (texto com o ano escolar esperado para a idade). |
| `fase_ideal_num` | Número da fase ideal no esquema do próprio ano. |
| `defasagem` | Defasagem oficial = fase efetiva - fase ideal (negativo = atrasado). Calculada dentro do esquema de fases do próprio ano. |
| `faixa_defasagem` | Classificação da defasagem: Adiantado (>0), Em fase (0), Moderada (-1 a -2), Severa (<= -3). |
| `ian` | IAN - Indicador de Adequação de Nível (2,5 / 5 / 10). |
| `ida` | IDA - Indicador de Desempenho Acadêmico (0-10). |
| `ieg` | IEG - Indicador de Engajamento (0-10). |
| `iaa` | IAA - Indicador de Autoavaliação (0-10). Nulo quando a planilha traz 0, que tratamos como não resposta (ver iaa_sem_resposta). Limitado a 10. |
| `iaa_original` | IAA exatamente como na planilha, com os zeros. Só para auditoria e para reproduzir o INDE oficial: não use em médias. |
| `iaa_sem_resposta` | Verdadeiro quando o IAA da planilha é 0 (provável não resposta à autoavaliação). Em 2023 são cerca de 20% dos alunos. |
| `ips` | IPS - Indicador Psicossocial (0-10). |
| `ipp` | IPP - Indicador Psicopedagógico (0-10). Ausente em 2022. Nulo para a Casa Mágica 2025 (ver itp). |
| `ipv` | IPV - Indicador do Ponto de Virada (0-10), limitado a 10. Nulo para a Casa Mágica 2025 (ver oe). |
| `itp` | ITP - Interpessoal e Intrapessoal, só Casa Mágica 2025 (substitui o IPP). |
| `oe` | OE - Orientação de Estudos, só Casa Mágica 2025 (substitui o IPV). |
| `inde` | INDE - Índice do Desenvolvimento Educacional do ano (0-10). |
| `metodologia_inde` | 'Padrão' ou 'Casa Mágica 2025' (pesos diferentes; não comparar diretamente). |
| `pedra` | Pedra do ano padronizada (Quartzo < Ágata < Ametista < Topázio). Nula quando não classificada. |
| `pedra_ordem` | Ordem da pedra (1 = Quartzo ... 4 = Topázio). |
| `pedra_status` | 'Classificada', 'Pendente (INCLUIR)' ou 'Sem classificação'. |
| `nota_mat` | Nota de Matemática. |
| `nota_por` | Nota de Português. |
| `nota_ing` | Nota de Inglês (muitos nulos: não aplicada em todas as fases). |
| `n_avaliacoes` | Quantidade de avaliações do aluno no ano. |
| `rec_psicologia` | Recomendação da equipe de psicologia (só 2022). |
| `indicado_bolsa` | Indicado para bolsa no ano (só 2022). |
| `atingiu_pv` | Atingiu o Ponto de Virada no ano (só 2022; vazio na planilha em 2023-2025). |
| `destaque_ieg` | Comentário do avaliador sobre engajamento (só 2022). |
| `destaque_ida` | Comentário do avaliador sobre desempenho (só 2022). |
| `destaque_ipv` | Comentário do avaliador sobre ponto de virada (só 2022). |
| `ranking_geral` | Classificação geral do aluno no ano (só 2022). |
| `ranking_fase` | Classificação do aluno na fase (só 2022). |
| `ranking_turma` | Classificação do aluno na turma (só 2022). |
| `linha_excel` | Número da linha na aba de origem (rastreabilidade). |
| `em_escopo_indicadores` | Verdadeiro quando o aluno tem INDE e não é Universitário/Formado. Filtro padrão para análises de indicadores. |
| `inde_recalculado` | INDE recalculado a partir dos indicadores com os pesos oficiais (validação). Nulo em 2022 (sem IPP). |
| `inde_ajustado` | INDE sem o efeito da não resposta. Igual ao oficial, exceto para quem tem iaa_sem_resposta: nesses casos a nota ausente entrou como zero, e o índice é refeito com os demais indicadores (INDE / 0,9). Use para comparar 2023 com outros anos. É estimativa. |
| `pedra_ajustada` | Pedra correspondente ao inde_ajustado. Igual à oficial para quem respondeu à autoavaliação. |
| `pedra_pela_regra` | Pedra derivada do INDE pelos cortes observados nos dados: <6 Quartzo, 6-7 Ágata, 7-8 Ametista, >=8 Topázio. |
| `gap_iaa_ida` | IAA - IDA: positivo = aluno se avalia acima do desempenho acadêmico medido. |
| `gap_iaa_ieg` | IAA - IEG: positivo = aluno se avalia acima do engajamento medido. |
| `defasagem_regua_2024` | Defasagem reexpressa na régua de fases 2022-2024. Igual à oficial até 2024 e na Casa Mágica; em 2025 converte fase efetiva e fase ideal para a estrutura antiga. Use SEMPRE esta coluna para comparar 2025 com anos anteriores. É uma estimativa, não o número oficial. |
| `em_atraso` | Verdadeiro se defasagem oficial < 0 (Moderada ou Severa). Use para o retrato de um único ano. |
| `em_atraso_regua_2024` | Verdadeiro se defasagem_regua_2024 < 0. Use para evolução do atraso entre anos. |
| `sinal_engajamento` | Sinal de risco: IEG < 8. |
| `sinal_desempenho` | Sinal de risco: IDA < 5. |
| `sinal_ponto_virada` | Sinal de risco: IPV < 6,5. |
| `sinal_defasagem` | Sinal de risco: defasagem_regua_2024 < 0. |
| `n_sinais_risco` | Quantidade de sinais de risco (0 a 4). Nulo fora do escopo de indicadores e na Casa Mágica 2025 (sem IPV). |
| `prioridade` | Prioridade de acompanhamento: Alta (3 ou 4 sinais), Média (2), Baixa (0 ou 1). É triagem para a equipe olhar primeiro, não diagnóstico. |
| `desfecho_desfavoravel` | No ano seguinte o aluno saiu da base OU ficou com INDE <= 6 (Quartzo). Só para Anos Iniciais e Finais, 2022-2024; nulo nos demais. Usado para avaliar a regra de prioridade. |
| `presente_ano_anterior` | O mesmo aluno (id_aluno) aparece na pesquisa do ano anterior. |
| `presente_ano_seguinte` | O mesmo aluno aparece na pesquisa do ano seguinte (nulo em 2025, último ano). |

## passos_gold.fato_transicao_anual

Uma linha por aluno presente em dois anos consecutivos, com valores no ano base e no seguinte e as variações (deltas). Base para evolução, trajetórias e risco.

| Coluna | Descrição |
|---|---|
| `id_aluno` | Identificador estável do aluno. |
| `ano_base` | Ano inicial do par de anos consecutivos. |
| `ano_seguinte` | ano_base + 1. |
| `segmento_base` | Segmento do aluno no ano base. |
| `segmento_seguinte` | Segmento do aluno no ano seguinte. |
| `fase_nome_base` | Fase no ano base (esquema do ano). |
| `fase_nome_seguinte` | Fase no ano seguinte (esquema do ano). |
| `avancou_nivel` | Verdadeiro se o nível equivalente 2025 aumentou entre os anos. |
| `pedra_base` | Pedra no ano base. |
| `pedra_seguinte` | Pedra no ano seguinte. |
| `movimento_pedra` | Subiu, Manteve ou Caiu (comparando pedra_ordem). |
| `faixa_defasagem_base` | Faixa de defasagem no ano base. |
| `faixa_defasagem_seguinte` | Faixa de defasagem no ano seguinte. |
| `delta_inde_ajustado` | INDE ajustado seguinte - base. Sem o efeito da não resposta à autoavaliação. |
| `movimento_pedra_ajustado` | Subiu, Manteve ou Caiu, pela pedra_ajustada. Use para comparar períodos que envolvem 2023. |
| `comparavel_inde` | Falso quando a metodologia do INDE muda entre os anos (ex.: entrada na Casa Mágica 2025). |
| `inde_base` | INDE no ano base. |
| `inde_seguinte` | INDE no ano seguinte. |
| `delta_inde` | INDE seguinte - base. |
| `ida_base` | IDA no ano base. |
| `ida_seguinte` | IDA no ano seguinte. |
| `delta_ida` | IDA seguinte - base. |
| `ieg_base` | IEG no ano base. |
| `ieg_seguinte` | IEG no ano seguinte. |
| `delta_ieg` | IEG seguinte - base. |
| `iaa_base` | IAA no ano base. |
| `iaa_seguinte` | IAA no ano seguinte. |
| `delta_iaa` | IAA seguinte - base. |
| `ips_base` | IPS no ano base. |
| `ips_seguinte` | IPS no ano seguinte. |
| `delta_ips` | IPS seguinte - base. |
| `ipp_base` | IPP no ano base. |
| `ipp_seguinte` | IPP no ano seguinte. |
| `delta_ipp` | IPP seguinte - base. |
| `ipv_base` | IPV no ano base. |
| `ipv_seguinte` | IPV no ano seguinte. |
| `delta_ipv` | IPV seguinte - base. |
| `ian_base` | IAN no ano base. |
| `ian_seguinte` | IAN no ano seguinte. |
| `delta_ian` | IAN seguinte - base. |
| `defasagem_base` | DEFASAGEM no ano base. |
| `defasagem_seguinte` | DEFASAGEM no ano seguinte. |
| `delta_defasagem` | DEFASAGEM seguinte - base. |

## passos_gold.dim_fase

Dimensão de fases: equivalência entre a estrutura antiga (2022-2024) e a nova (2025), ano escolar e segmento.

| Coluna | Descrição |
|---|---|
| `esquema_fase` | 'antigo' (2022-2024) ou 'novo' (2025). |
| `fase_num` | Número da fase no esquema (0 = ALFA). |
| `casa_magica` | Linha da Casa Mágica. |
| `fase_nome` | Nome da fase. |
| `nivel_2025_min` | Fase equivalente na estrutura 2025 (mín). |
| `nivel_2025_max` | Fase equivalente na estrutura 2025 (máx). |
| `ano_escolar_min` | Ano escolar equivalente (mín; 10-12 = EM). |
| `ano_escolar_max` | Ano escolar equivalente (máx). |
| `ano_escolar_rotulo` | Rótulo do ano escolar. |
| `segmento` | Segmento educacional harmonizado. |
| `segmento_ordem` | Ordem do segmento. |

## passos_gold.dim_indicador

Dimensão de indicadores PEDE: significado, fórmula, escala, pesos no INDE e limitações.

| Coluna | Descrição |
|---|---|
| `sigla` | Sigla do indicador. |
| `nome` | Nome do indicador. |
| `dimensao` | Dimensão PEDE: Acadêmica, Psicossocial, Psicopedagógica ou Global. |
| `descricao` | O que o indicador mede. |
| `formula` | Regra de cálculo. |
| `escala` | Escala de valores. |
| `peso_inde_padrao` | Peso no INDE padrão. |
| `peso_inde_casa_magica` | Peso no INDE da Casa Mágica 2025. |
| `anos` | Anos com o indicador disponível na base. |
| `observacoes` | Limitações de interpretação. |

## passos_silver.aluno_ano

Uma linha por aluno e ano PEDE (2022-2025), com colunas padronizadas e fases harmonizadas.

| Coluna | Descrição |
|---|---|
| `id_aluno` | Identificador do aluno estável entre anos. 2022-2024 = RA da planilha. 2025 = RA histórico recuperado pela tabela crosswalk_ra_2025; alunos de 2025 sem histórico recebem 'RA25-<n>'. Use esta coluna para acompanhar o mesmo aluno ao longo do tempo. |
| `ano_pede` | Ano da pesquisa PEDE (2022, 2023, 2024 ou 2025). |
| `ra_planilha` | RA exatamente como está na aba do ano. Atenção: em 2025 o RA foi renumerado e NÃO identifica o mesmo aluno dos anos anteriores. |
| `genero` | Gênero padronizado (Feminino/Masculino). Em 2022 vinha como Menina/Menino. |
| `data_nascimento` | Data de nascimento padronizada (nula em 2022, que só traz o ano). Em 2023 as datas com dia e mês invertidos foram corrigidas. |
| `ano_nascimento` | Ano de nascimento. |
| `idade` | Idade informada na planilha do ano. Em 2023, idades gravadas como data do Excel (1900-01-dd) foram convertidas para o número de anos. |
| `ano_ingresso` | Ano em que o aluno entrou na Passos Mágicos. |
| `anos_no_programa` | ano_pede - ano_ingresso (0 = ingressante no ano). |
| `ingressante` | Verdadeiro se o aluno entrou no próprio ano da pesquisa. |
| `instituicao_ensino` | Instituição de ensino como informada na planilha (texto original, sem padronização). |
| `tipo_instituicao` | Tipo de instituição padronizado: Pública, Privada (bolsa/parceria), Concluiu EM/Universitário, Outros. |
| `escola` | Nome da escola (disponível em 2024 e 2025). |
| `fase_planilha` | Valor original da coluna Fase (formato varia: 0-7 em 2022, 'FASE n' em 2023, fase+turma como '3B' em 2024/2025). |
| `turma` | Turma original da planilha. |
| `esquema_fase` | 'antigo' (estrutura de fases de 2022-2024) ou 'novo' (estrutura reorganizada em 2025). Fases de esquemas diferentes não são comparáveis diretamente: use segmento ou ano_escolar_*. |
| `fase_num` | Número da fase no esquema do próprio ano (0 = ALFA). |
| `fase_nome` | Nome da fase no esquema do próprio ano. |
| `casa_magica` | Verdadeiro para alunos da Casa Mágica (turma 7E em 2023/2024; Fase 11 em 2025). Em 2022 não é identificável. |
| `alfa_grupo` | Subgrupo do ALFA (G0/G1 ou G2/G3), quando informado na turma. |
| `nivel_2025_min` | Fase equivalente na estrutura de 2025 (limite inferior), pela tabela oficial de correspondência. |
| `nivel_2025_max` | Fase equivalente na estrutura de 2025 (limite superior). Difere do mínimo quando uma fase antiga corresponde a duas novas. |
| `ano_escolar_min` | Ano escolar equivalente ao nível do aluno (1-9 = EF, 10-12 = 1º-3º EM), limite inferior. |
| `ano_escolar_max` | Ano escolar equivalente, limite superior. |
| `ano_escolar_rotulo` | Rótulo legível do ano escolar equivalente (ex.: '6º ano EF', '8º ano EF a 9º ano EF'). |
| `segmento` | Segmento educacional harmonizado entre anos: Anos Iniciais, Anos Finais, Ensino Médio, Casa Mágica, Universitários, Formados. Use para comparar fases entre anos. |
| `segmento_ordem` | Ordem de exibição do segmento (1 a 6). |
| `fase_ideal_planilha` | Fase ideal original da planilha (texto com o ano escolar esperado para a idade). |
| `fase_ideal_num` | Número da fase ideal no esquema do próprio ano. |
| `defasagem` | Defasagem oficial = fase efetiva - fase ideal (negativo = atrasado). Calculada dentro do esquema de fases do próprio ano. |
| `faixa_defasagem` | Classificação da defasagem: Adiantado (>0), Em fase (0), Moderada (-1 a -2), Severa (<= -3). |
| `ian` | IAN - Indicador de Adequação de Nível (2,5 / 5 / 10). |
| `ida` | IDA - Indicador de Desempenho Acadêmico (0-10). |
| `ieg` | IEG - Indicador de Engajamento (0-10). |
| `iaa` | IAA - Indicador de Autoavaliação (0-10). Nulo quando a planilha traz 0, que tratamos como não resposta (ver iaa_sem_resposta). Limitado a 10. |
| `iaa_original` | IAA exatamente como na planilha, com os zeros. Só para auditoria e para reproduzir o INDE oficial: não use em médias. |
| `iaa_sem_resposta` | Verdadeiro quando o IAA da planilha é 0 (provável não resposta à autoavaliação). Em 2023 são cerca de 20% dos alunos. |
| `ips` | IPS - Indicador Psicossocial (0-10). |
| `ipp` | IPP - Indicador Psicopedagógico (0-10). Ausente em 2022. Nulo para a Casa Mágica 2025 (ver itp). |
| `ipv` | IPV - Indicador do Ponto de Virada (0-10), limitado a 10. Nulo para a Casa Mágica 2025 (ver oe). |
| `itp` | ITP - Interpessoal e Intrapessoal, só Casa Mágica 2025 (substitui o IPP). |
| `oe` | OE - Orientação de Estudos, só Casa Mágica 2025 (substitui o IPV). |
| `inde` | INDE - Índice do Desenvolvimento Educacional do ano (0-10). |
| `metodologia_inde` | 'Padrão' ou 'Casa Mágica 2025' (pesos diferentes; não comparar diretamente). |
| `pedra` | Pedra do ano padronizada (Quartzo < Ágata < Ametista < Topázio). Nula quando não classificada. |
| `pedra_ordem` | Ordem da pedra (1 = Quartzo ... 4 = Topázio). |
| `pedra_status` | 'Classificada', 'Pendente (INCLUIR)' ou 'Sem classificação'. |
| `nota_mat` | Nota de Matemática. |
| `nota_por` | Nota de Português. |
| `nota_ing` | Nota de Inglês (muitos nulos: não aplicada em todas as fases). |
| `n_avaliacoes` | Quantidade de avaliações do aluno no ano. |
| `rec_psicologia` | Recomendação da equipe de psicologia (só 2022). |
| `indicado_bolsa` | Indicado para bolsa no ano (só 2022). |
| `atingiu_pv` | Atingiu o Ponto de Virada no ano (só 2022; vazio na planilha em 2023-2025). |
| `destaque_ieg` | Comentário do avaliador sobre engajamento (só 2022). |
| `destaque_ida` | Comentário do avaliador sobre desempenho (só 2022). |
| `destaque_ipv` | Comentário do avaliador sobre ponto de virada (só 2022). |
| `ranking_geral` | Classificação geral do aluno no ano (só 2022). |
| `ranking_fase` | Classificação do aluno na fase (só 2022). |
| `ranking_turma` | Classificação do aluno na turma (só 2022). |
| `linha_excel` | Número da linha na aba de origem (rastreabilidade). |

## passos_silver.crosswalk_ra_2025

Vínculo entre o RA renumerado de 2025 e o RA histórico (2022-2024), por data de nascimento + gênero + INDE 2024.

| Coluna | Descrição |
|---|---|
| `ra_2025` | RA como aparece na aba PEDE2025. |
| `id_aluno` | RA histórico (2022-2024) do mesmo aluno, ou 'RA25-<n>' se não houver histórico. |
| `status_vinculo` | 'vinculado' (par único encontrado), 'sem_historico' (sem INDE 24, aluno novo) ou 'nao_encontrado/ambiguo'. |
| `metodo` | Regra usada no vínculo. |

## passos_silver.historico_pedra

Histórico de Pedra (2020-2025) e INDE (2022-2025) por aluno, consolidado de todas as abas.

| Coluna | Descrição |
|---|---|
| `id_aluno` | Identificador estável do aluno. |
| `ano_referencia` | Ano a que a Pedra/INDE se refere (2020-2025). |
| `pedra` | Pedra no ano de referência (padronizada). |
| `inde` | INDE no ano de referência (disponível a partir de 2022). |
| `aba_origem` | Aba de onde o valor foi lido (prioridade: aba do próprio ano; depois a mais recente). |

## passos_silver.recomendacao_avaliador

Recomendações dos avaliadores em formato longo (só 2022 tem dados).

| Coluna | Descrição |
|---|---|
| `id_aluno` | Identificador estável do aluno. |
| `ano_pede` | Ano (só 2022 tem recomendações preenchidas). |
| `avaliacao_seq` | Ordem da avaliação (1 a 4). |
| `avaliador` | Código anonimizado do avaliador. |
| `recomendacao` | Recomendação do avaliador (promoção, manutenção, bolsa...). |

## Views

Todas em `passos_gold`, filtrando `em_escopo_indicadores = true` (exceto a de permanência).

| View | Conteúdo |
|---|---|
| `vw_resumo_ano` | KPIs por ano: alunos, médias dos indicadores, % defasagem severa/moderada, % Quartzo/Topázio, % ingressantes |
| `vw_indicadores_ano_segmento` | Médias dos indicadores por ano e segmento |
| `vw_distribuicao_pedra` | Alunos e % por Pedra, ano e segmento |
| `vw_distribuicao_defasagem` | Alunos e % por faixa de defasagem, ano e segmento |
| `vw_prioridade_2025` | Alunos de 2025 com a prioridade de acompanhamento e os sinais que a explicam |
| `vw_permanencia_anual` | % de alunos que aparecem no ano seguinte, por segmento |

## Indicadores

| Sigla | Nome | Dimensão | Fórmula | Peso INDE (padrão / Casa Mágica) | Anos | Observações |
|---|---|---|---|---|---|---|
| INDE | Índice do Desenvolvimento Educacional | Global | Fases ALFA-10: 0,1*IAN + 0,2*IDA + 0,2*IEG + 0,1*IAA + 0,1*IPS + 0,1*IPP + 0,2*IPV. Casa Mágica (2025): 0,5*IDA + 0,1*IEG + 0,1*IAA + 0,1*IPS + 0,1*ITP + 0,1*OE. |  /  | 2022-2025 | Pesos confirmados por regressão nos dados 2023-2025 (erro zero). Em 2022 a base não traz IPP. |
| IAN | Indicador de Adequação de Nível | Acadêmica | Defasagem = fase efetiva - fase ideal. IAN = 10 se defasagem >= 0; 5 se -1 ou -2; 2,5 se <= -3. | 0.1 / 0.0 | 2022-2025 | Regra verificada em 100% das linhas. Não entra no INDE da Casa Mágica. |
| IDA | Indicador de Desempenho Acadêmico | Acadêmica | (Matemática + Português + Inglês) / 3. Casa Mágica (2025): média de todas as disciplinas do boletim. | 0.2 / 0.5 | 2022-2025 | Inglês só existe para parte das fases (muitos nulos). |
| IEG | Indicador de Engajamento | Acadêmica | Soma das pontuações das tarefas realizadas e registradas / número de tarefas. | 0.2 / 0.1 | 2022-2025 |  |
| IAA | Indicador de Autoavaliação | Psicossocial | Soma das pontuações das respostas / número de perguntas (cada pergunta 0 a 10). | 0.1 / 0.1 | 2022-2025 | Zero na planilha é tratado como não resposta (259 casos, 190 em 2023) e fica nulo. O INDE oficial contou esses zeros. |
| IPS | Indicador Psicossocial | Psicossocial | Soma das pontuações dos avaliadores / número de avaliadores. | 0.1 / 0.1 | 2022-2025 | Assume poucos valores distintos (escala discreta). |
| IPP | Indicador Psicopedagógico | Psicopedagógica | Soma das avaliações psicopedagógicas / número de avaliações. | 0.1 / 0.0 | 2023-2025 | Ausente na aba 2022. Na Casa Mágica é substituído pelo ITP. |
| IPV | Indicador do Ponto de Virada | Psicopedagógica | Análise longitudinal dos avaliadores (média das notas de ponto de virada). | 0.2 / 0.0 | 2022-2025 | O rótulo binário 'Atingiu PV' só existe em 2022. Na Casa Mágica é substituído pelo OE. |
| ITP | Indicador Interpessoal e Intrapessoal | Psicopedagógica | Nota de avaliação interpessoal e intrapessoal. |  / 0.1 | 2025 | Na planilha vem na coluna IPP das linhas da Fase 11; separado na camada silver. |
| OE | Orientação de Estudos | Psicopedagógica | Nota de avaliação de orientação de estudos. |  / 0.1 | 2025 | Na planilha vem na coluna IPV das linhas da Fase 11; separado na camada silver. |

Pedra (cortes observados nos dados): INDE <= 6 Quartzo; 6-7 Ágata; 7-8 Ametista; >= 8 Topázio. O dicionário antigo da FIAP traz outros cortes (5,506 / 6,868 / 8,230), que não correspondem aos dados 2022-2025.

## Equivalência de fases

| Esquema | Fase | Casa Mágica | Fase equivalente 2025 | Ano escolar | Segmento |
|---|---|---|---|---|---|
| antigo | ALFA |  | 0 e 1 | 1º ano EF a 3º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| antigo | Fase 1 |  | 2 | 4º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| antigo | Fase 2 |  | 3 | 5º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| antigo | Fase 3 |  | 4 | 6º ano EF | Anos Finais (6º ao 9º ano EF) |
| antigo | Fase 4 |  | 5 | 7º ano EF | Anos Finais (6º ao 9º ano EF) |
| antigo | Fase 5 |  | 6 e 7 | 8º ano EF a 9º ano EF | Anos Finais (6º ao 9º ano EF) |
| antigo | Fase 6 |  | 8 e 9 | 1º EM a 2º EM | Ensino Médio |
| antigo | Fase 7 |  | 10 | 3º EM | Ensino Médio |
| antigo | Fase 7 (turma 7E - Casa Mágica) | sim | 11 | 1º EM a 3º EM | Casa Mágica (EM técnico com bolsa) |
| antigo | Fase 8 |  | 12 | Universitários | Universitários |
| antigo | Fase 9 |  | 13 | Formados | Formados |
| novo | ALFA |  | 0 | 1º ano EF a 2º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| novo | Fase 1 |  | 1 | 3º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| novo | Fase 2 |  | 2 | 4º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| novo | Fase 3 |  | 3 | 5º ano EF | Anos Iniciais (1º ao 5º ano EF) |
| novo | Fase 4 |  | 4 | 6º ano EF | Anos Finais (6º ao 9º ano EF) |
| novo | Fase 5 |  | 5 | 7º ano EF | Anos Finais (6º ao 9º ano EF) |
| novo | Fase 6 |  | 6 | 8º ano EF | Anos Finais (6º ao 9º ano EF) |
| novo | Fase 7 |  | 7 | 9º ano EF | Anos Finais (6º ao 9º ano EF) |
| novo | Fase 8 |  | 8 | 1º EM | Ensino Médio |
| novo | Fase 9 |  | 9 | 2º EM | Ensino Médio |
| novo | Fase 10 |  | 10 | 3º EM | Ensino Médio |
| novo | Fase 11 | sim | 11 | 1º EM a 3º EM | Casa Mágica (EM técnico com bolsa) |
| novo | Fase 12 |  | 12 | Universitários | Universitários |
| novo | Fase 13 |  | 13 | Formados | Formados |
