# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - Respostas às 11 perguntas de negócio
# MAGIC
# MAGIC Cada bloco traz **a pergunta, a resposta em uma frase, o SQL que a sustenta e a leitura para a gestão**.
# MAGIC
# MAGIC * Filtro padrão: `em_escopo_indicadores` (alunos com INDE, sem Universitários e Formados).
# MAGIC * Os números citados no texto são os da execução sobre a base oficial; rode a célula para conferir.
# MAGIC * Associação não é causa: nenhum resultado aqui vem de experimento ou grupo de controle.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

import os

FATO = tabela(SCHEMA_GOLD, "fato_aluno_ano")
TRANS = tabela(SCHEMA_GOLD, "fato_transicao_anual")
PASTA_EVIDENCIAS = os.environ.get("PASSOS_EVIDENCIAS")   # só na execução local: salva cada resultado em CSV


def consulta(nome, sql):
    """Executa, exibe e (localmente) guarda o resultado como evidência."""
    df = spark.sql(sql)
    display(df)
    if PASTA_EVIDENCIAS:
        os.makedirs(PASTA_EVIDENCIAS, exist_ok=True)
        df.toPandas().to_csv(f"{PASTA_EVIDENCIAS}/{nome}.csv", index=False)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q1. Adequação do nível (IAN): qual é o perfil de defasagem e como evolui?
# MAGIC
# MAGIC **Resposta.** Em 2025, **617 de 1.062 alunos (58,1%) estão em atraso**: 543 moderados e 74 severos. Entre 2022 e 2024 o atraso
# MAGIC caiu de 69,9% para 50,7%. A alta aparente de 2025 **não deve ser lida como piora**, porque a régua mudou.
# MAGIC
# MAGIC **Por quê.** Até 2024 uma fase ideal cobria até dois anos escolares; em 2025 cada fase vale um. Com 2025 reexpresso na régua antiga,
# MAGIC o atraso fica em **33,4%**. Refazendo a conta só pela idade, fica em 42,5% (fases regulares). As duas estimativas ficam abaixo de 2024.
# MAGIC
# MAGIC **Atenção prioritária.** Fases 3, 4, 5 e 7 de 2025 (68,9% a 83,2% em atraso oficial). A Fase 5 concentra 20 dos 74 casos severos.
# MAGIC
# MAGIC **Cuidado.** A régua 2024 é uma estimativa nossa para comparar anos. Para o retrato de 2025, o número oficial continua sendo 58,1%.

# COMMAND ----------

consulta("q1_faixas_por_ano", f"""
SELECT ano_pede, COUNT(*) AS alunos,
       SUM(CASE WHEN faixa_defasagem = 'Adiantado' THEN 1 ELSE 0 END) AS adiantado,
       SUM(CASE WHEN faixa_defasagem = 'Em fase'   THEN 1 ELSE 0 END) AS em_fase,
       SUM(CASE WHEN faixa_defasagem = 'Moderada'  THEN 1 ELSE 0 END) AS moderada,
       SUM(CASE WHEN faixa_defasagem = 'Severa'    THEN 1 ELSE 0 END) AS severa,
       ROUND(AVG(ian), 2) AS ian_medio,
       ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1)            AS pct_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN em_atraso_regua_2024 THEN 1 ELSE 0 END), 1) AS pct_atraso_regua_2024
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

consulta("q1_segmento", f"""
SELECT segmento_ordem, segmento, ano_pede, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1)            AS pct_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN em_atraso_regua_2024 THEN 1 ELSE 0 END), 1) AS pct_atraso_regua_2024
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ALL ORDER BY segmento_ordem, ano_pede""")

# COMMAND ----------

consulta("q1_fase_2025", f"""
SELECT fase_num, fase_nome, COUNT(*) AS alunos,
       SUM(CASE WHEN em_atraso THEN 1 ELSE 0 END) AS em_atraso,
       SUM(CASE WHEN faixa_defasagem = 'Severa' THEN 1 ELSE 0 END) AS severa,
       ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1) AS pct_atraso_oficial,
       ROUND(AVG(ida), 2) AS ida_medio
FROM {FATO} WHERE em_escopo_indicadores AND ano_pede = 2025 GROUP BY ALL ORDER BY fase_num""")

# COMMAND ----------

consulta("q1_sensibilidade_idade", f"""
-- Teste de robustez: fase ideal refeita só pela IDADE, com a regra que reproduz 100% de 2022 e 2023
WITH base AS (
  SELECT ano_pede, defasagem,
         CASE WHEN ano_pede < 2025 THEN fase_num
              ELSE CASE fase_num WHEN 0 THEN 0 WHEN 1 THEN 0 WHEN 2 THEN 1 WHEN 3 THEN 2 WHEN 4 THEN 3 WHEN 5 THEN 4
                                 WHEN 6 THEN 5 WHEN 7 THEN 5 WHEN 8 THEN 6 WHEN 9 THEN 6 WHEN 10 THEN 7 END END
         - CASE WHEN idade <= 8 THEN 0 WHEN idade = 9 THEN 1 WHEN idade <= 11 THEN 2 WHEN idade <= 13 THEN 3
                WHEN idade = 14 THEN 4 WHEN idade = 15 THEN 5 WHEN idade = 16 THEN 6 WHEN idade = 17 THEN 7 ELSE 8 END AS d_idade
  FROM {FATO} WHERE em_escopo_indicadores AND NOT casa_magica)
SELECT ano_pede, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN d_idade = defasagem THEN 1 ELSE 0 END), 1) AS pct_igual_ao_oficial,
       ROUND(100 * AVG(CASE WHEN defasagem < 0 THEN 1 ELSE 0 END), 1) AS pct_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN d_idade < 0 THEN 1 ELSE 0 END), 1)   AS pct_atraso_por_idade
FROM base GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q2. Desempenho acadêmico (IDA): melhora, estagna ou cai?
# MAGIC
# MAGIC **Resposta.** O IDA geral subiu em 2023 (6,67) e **caiu dois anos seguidos**, até 5,98 em 2025. A queda está nos **Anos Iniciais**:
# MAGIC de 7,02 para 5,84 entre 2023 e 2025, em Matemática e em Português. Nos Anos Finais o IDA oscila perto de 5,8.
# MAGIC
# MAGIC **Tendência ou oscilação?** Seguimos os mesmos alunos e calculamos a margem de 95%. Nos Anos Iniciais a queda é consistente
# MAGIC (-0,77 em 2023-24 e -1,13 em 2024-25, margem de 0,17). Nos Anos Finais, só 2024-25 passa da margem, e por pouco (+0,21, margem de 0,19).
# MAGIC
# MAGIC **Pista.** A queda acontece na **passagem de nível**, e isso se repete nos três períodos: quem avançou caiu 0,33, 1,10 e 1,33 ponto; quem ficou no mesmo
# MAGIC nível subiu ou não mudou (+0,82, +0,18 e +0,01). Parte disso é esperada, porque o conteúdo fica mais difícil. O que preocupa é a queda ter quadruplicado.
# MAGIC Hipótese alternativa: as provas dos novos níveis ficaram mais exigentes. Os dados não separam as duas.

# COMMAND ----------

consulta("q2_ida_segmento", f"""
SELECT ano_pede, segmento_ordem, segmento, COUNT(*) AS alunos, ROUND(AVG(ida), 2) AS ida_medio,
       ROUND(AVG(nota_mat), 2) AS matematica, ROUND(AVG(nota_por), 2) AS portugues
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ALL ORDER BY segmento_ordem, ano_pede""")

# COMMAND ----------

consulta("q2_ida_geral", f"""
SELECT ano_pede, COUNT(*) AS alunos, ROUND(AVG(ida), 2) AS ida_medio, ROUND(AVG(inde), 2) AS inde_medio,
       ROUND(AVG(ieg), 2) AS ieg_medio
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

consulta("q2_mesmos_alunos", f"""
-- Tendência x oscilação: variação dos MESMOS alunos, com intervalo de confiança de 95%
SELECT segmento_base, ano_base, ano_seguinte, COUNT(delta_ida) AS alunos,
       ROUND(AVG(delta_ida), 2) AS variacao_ida,
       ROUND(1.96 * STDDEV(delta_ida) / SQRT(COUNT(delta_ida)), 2) AS margem_95,
       CASE WHEN ABS(AVG(delta_ida)) > 1.96 * STDDEV(delta_ida) / SQRT(COUNT(delta_ida))
            THEN 'mudança consistente' ELSE 'dentro da oscilação' END AS leitura
FROM {TRANS} WHERE segmento_base LIKE 'Anos%' GROUP BY ALL ORDER BY segmento_base, ano_base""")

# COMMAND ----------

consulta("q2_sensibilidade_ida_zero", f"""
-- IDA = 0 (notas zeradas) pode ser prova não feita. A tendência muda sem esses casos?
SELECT segmento_base, ano_base, COUNT(delta_ida) AS alunos, ROUND(AVG(delta_ida), 2) AS variacao_ida,
       SUM(CASE WHEN ida_base = 0 OR ida_seguinte = 0 THEN 1 ELSE 0 END) AS com_ida_zero,
       ROUND(AVG(CASE WHEN ida_base > 0 AND ida_seguinte > 0 THEN delta_ida END), 2) AS variacao_sem_ida_zero
FROM {TRANS} WHERE segmento_base LIKE 'Anos%' GROUP BY ALL ORDER BY 1, 2""")

# COMMAND ----------

consulta("q2_avanco_de_nivel", f"""
-- A queda dos Anos Iniciais acontece na passagem de nível?
SELECT ano_base, CASE WHEN avancou_nivel THEN 'Avançou de nível' ELSE 'Ficou no mesmo nível' END AS grupo,
       COUNT(delta_ida) AS alunos, ROUND(AVG(ida_base), 2) AS ida_antes, ROUND(AVG(delta_ida), 2) AS variacao_ida,
       ROUND(1.96 * STDDEV(delta_ida) / SQRT(COUNT(delta_ida)), 2) AS margem_95
FROM {TRANS} WHERE segmento_base LIKE 'Anos Iniciais%' GROUP BY ALL ORDER BY 1, 2""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q3. Engajamento (IEG): como se relaciona com IDA e IPV?
# MAGIC
# MAGIC **Resposta.** Mais engajamento anda junto com melhor resultado, em todos os anos. A correlação do IEG com o IDA vai de 0,46 a 0,61, e com
# MAGIC o IPV de 0,45 a 0,59. Alunos com IEG 9 ou mais têm IDA médio de 7,14, contra 3,99 de quem está abaixo de 6.
# MAGIC
# MAGIC **Padrão favorável.** Quase metade (49,4%) de quem tem IEG 9 ou mais é Topázio. Abaixo de 6, nenhum dos 343 registros é Topázio.
# MAGIC
# MAGIC **Cuidado.** O IEG pesa 20% no INDE, que define a Pedra, então parte da relação com Topázio é matemática. A relação com o IDA não tem esse efeito.

# COMMAND ----------

consulta("q3_faixas_ieg", f"""
SELECT CASE WHEN ieg < 6 THEN '1. abaixo de 6' WHEN ieg < 8 THEN '2. 6 a 8'
            WHEN ieg < 9 THEN '3. 8 a 9' ELSE '4. 9 ou mais' END AS faixa_ieg,
       COUNT(*) AS alunos, ROUND(AVG(ida), 2) AS ida_medio, ROUND(AVG(ipv), 2) AS ipv_medio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS pct_topazio
FROM {FATO} WHERE em_escopo_indicadores AND ieg IS NOT NULL GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q3_correlacao", f"""
SELECT ano_pede, ROUND(CORR(ieg, ida), 2) AS ieg_x_ida, ROUND(CORR(ieg, ipv), 2) AS ieg_x_ipv
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q4. Autoavaliação (IAA): a percepção do aluno é coerente com o resultado?
# MAGIC
# MAGIC **Resposta.** Pouco coerente. A correlação da autoavaliação com o desempenho fica entre 0,11 e 0,15, e com o engajamento entre 0,12 e 0,19.
# MAGIC
# MAGIC **O que investigar.** Em 2025, **208 alunos (19,8%) se avaliam com 8 ou mais e têm IDA abaixo de 5**. O oposto é raro: 8 alunos têm IDA 7 ou mais
# MAGIC e se avaliam abaixo de 7. Uma nota alta no IAA não deve tranquilizar a equipe; serve para abrir conversa com o aluno.
# MAGIC
# MAGIC **Cuidado.** IAA igual a 0 foi tratado como não resposta: fica nulo e sai da conta, mas o aluno continua na base. Em 2023 foram 186 alunos (20,0%), espalhados por todas as fases.
# MAGIC Nos outros anos são poucos (39, 20 e 10), com IDA e engajamento bem menores que os demais: deixar de responder já é um sinal de atenção.

# COMMAND ----------

consulta("q4_coerencia", f"""
SELECT ano_pede, COUNT(*) AS alunos_com_resposta, ROUND(CORR(iaa, ida), 2) AS iaa_x_ida, ROUND(CORR(iaa, ieg), 2) AS iaa_x_ieg,
       SUM(CASE WHEN iaa >= 8 AND ida < 5 THEN 1 ELSE 0 END) AS se_ve_bem_com_ida_baixo,
       ROUND(100 * AVG(CASE WHEN iaa >= 8 AND ida < 5 THEN 1 ELSE 0 END), 1) AS pct_se_ve_bem_com_ida_baixo,
       SUM(CASE WHEN iaa < 7 AND ida >= 7 THEN 1 ELSE 0 END) AS se_ve_mal_com_ida_alto
FROM {FATO} WHERE em_escopo_indicadores AND iaa IS NOT NULL GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

consulta("q4_sem_resposta", f"""
-- Quem não respondeu à autoavaliação? (IAA = 0 na planilha)
SELECT ano_pede, CASE WHEN iaa_sem_resposta THEN 'Não respondeu' ELSE 'Respondeu' END AS grupo, COUNT(*) AS alunos,
       ROUND(AVG(ida), 2) AS ida_medio, ROUND(AVG(ieg), 2) AS ieg_medio,
       ROUND(AVG(inde), 2) AS inde_oficial, ROUND(AVG(inde_ajustado), 2) AS inde_ajustado,
       SUM(CASE WHEN pedra <> pedra_ajustada THEN 1 ELSE 0 END) AS mudam_de_pedra
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ALL ORDER BY 1, 2""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q5. Aspectos psicossociais (IPS): há padrões ligados a mudanças?
# MAGIC
# MAGIC **Resposta.** O IPS sozinho **não antecipa** mudança de desempenho ou engajamento: as correlações com a variação do ano seguinte ficam entre -0,08 e 0,06.
# MAGIC
# MAGIC **O que merece atenção.** Em 2025, 20,5% dos alunos têm IPS abaixo de 5, contra 8,1% em 2024. O acompanhamento psicossocial se justifica por si, não como previsor de nota.
# MAGIC
# MAGIC **Cuidado.** O IPS médio foi de 6,91 (2022) para 5,13 (2023) e voltou a 6,83 (2024). Um vaivém desse tamanho sugere mudança de critério de avaliação.
# MAGIC Vale confirmar com a equipe de psicologia antes de comparar anos. Em 2022, só 15 alunos do painel têm IPS abaixo de 5.

# COMMAND ----------

consulta("q5_ips_baixo", f"""
SELECT ano_base, CASE WHEN ips_base < 5 THEN 'IPS abaixo de 5' ELSE 'IPS 5 ou mais' END AS grupo, COUNT(*) AS alunos,
       ROUND(AVG(delta_ida), 2) AS variacao_ida_ano_seguinte, ROUND(AVG(delta_ieg), 2) AS variacao_ieg_ano_seguinte
FROM {TRANS} WHERE ips_base IS NOT NULL AND delta_ida IS NOT NULL GROUP BY ALL ORDER BY 1, 2""")

# COMMAND ----------

consulta("q5_correlacao", f"""
SELECT a.ano_pede, a.ips_medio, a.pct_ips_abaixo_5, a.ips_x_ida, b.ips_x_variacao_ida, b.ips_x_variacao_ieg
FROM (SELECT ano_pede, ROUND(AVG(ips), 2) AS ips_medio,
             ROUND(100 * AVG(CASE WHEN ips < 5 THEN 1 ELSE 0 END), 1) AS pct_ips_abaixo_5, ROUND(CORR(ips, ida), 2) AS ips_x_ida
      FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1) a
LEFT JOIN (SELECT ano_base, ROUND(CORR(ips_base, delta_ida), 2) AS ips_x_variacao_ida,
                  ROUND(CORR(ips_base, delta_ieg), 2) AS ips_x_variacao_ieg FROM {TRANS} GROUP BY 1) b
  ON a.ano_pede = b.ano_base ORDER BY 1""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q6. Aspectos psicopedagógicos (IPP): reforçam ou divergem do IAN?
# MAGIC
# MAGIC **Resposta.** Em geral reforçam: quanto maior o atraso, menor o IPP. Em 2025 a média vai de 8,12 (adiantados) a 6,83 (atraso severo). Mas a diferença
# MAGIC é pequena, e os dois indicadores medem coisas distintas.
# MAGIC
# MAGIC **Situações para aprofundar (2025).**
# MAGIC * **Alerta oculto:** 142 alunos estão em fase e têm IPP abaixo de 7. O IDA deles (4,70) é tão baixo quanto o dos 108 com atraso confirmado (4,63). O IAN sozinho não os enxerga.
# MAGIC * **Atraso com bom preparo:** 247 alunos estão defasados e têm IPP 7 ou mais, com IDA médio de 6,24. São candidatos a avaliação para avanço de fase.

# COMMAND ----------

consulta("q6_ipp_x_atraso", f"""
SELECT ano_pede, faixa_defasagem, COUNT(*) AS alunos, ROUND(AVG(ipp), 2) AS ipp_medio
FROM {FATO} WHERE em_escopo_indicadores AND ipp IS NOT NULL GROUP BY ALL
ORDER BY ano_pede, CASE faixa_defasagem WHEN 'Severa' THEN 1 WHEN 'Moderada' THEN 2 WHEN 'Em fase' THEN 3 ELSE 4 END""")

# COMMAND ----------

consulta("q6_quadrantes_2025", f"""
SELECT CASE WHEN em_atraso_regua_2024 AND ipp < 7 THEN '1. Atraso confirmado: defasado e IPP baixo'
            WHEN NOT em_atraso_regua_2024 AND ipp < 7 THEN '2. Alerta oculto: em fase, mas IPP baixo'
            WHEN em_atraso_regua_2024 THEN '3. Atraso com bom preparo: defasado e IPP 7 ou mais'
            ELSE '4. Sem alerta: em fase e IPP 7 ou mais' END AS situacao,
       COUNT(*) AS alunos, ROUND(AVG(ida), 2) AS ida_medio, ROUND(AVG(ieg), 2) AS ieg_medio
FROM {FATO} WHERE em_escopo_indicadores AND ano_pede = 2025 AND ipp IS NOT NULL GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q7. Ponto de virada (IPV): o que mais se associa a ele?
# MAGIC
# MAGIC **Resposta.** O IPV se associa mais ao **IPP** (0,52 a 0,83), ao **IDA** (0,51 a 0,66) e ao **IEG** (0,45 a 0,59). IPS, IAA e IAN têm relação fraca.
# MAGIC
# MAGIC **Trajetórias.** Quem atingiu o ponto de virada em 2022 tinha IDA de 7,87, contra 5,82 dos demais. No ano seguinte seguia à frente (7,56 contra 6,43) e permaneceu mais no programa (87,6% contra 67,1%).
# MAGIC
# MAGIC **Cuidado.** IPV e IPP vêm de avaliações da equipe, possivelmente dos mesmos avaliadores, o que infla a relação. O rótulo "Atingiu PV" só existe em 2022.

# COMMAND ----------

consulta("q7_correlacao_ipv", f"""
SELECT ano_pede, ROUND(CORR(ipv, ida), 2) AS ida, ROUND(CORR(ipv, ieg), 2) AS ieg, ROUND(CORR(ipv, ipp), 2) AS ipp,
       ROUND(CORR(ipv, ips), 2) AS ips, ROUND(CORR(ipv, iaa), 2) AS iaa, ROUND(CORR(ipv, ian), 2) AS ian
FROM {FATO} WHERE em_escopo_indicadores GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

consulta("q7_atingiu_pv_2022", f"""
SELECT CASE WHEN f.atingiu_pv THEN 'Atingiu PV em 2022' ELSE 'Não atingiu' END AS grupo, COUNT(*) AS alunos,
       ROUND(AVG(f.ida), 2) AS ida_2022, ROUND(AVG(f.ieg), 2) AS ieg_2022, ROUND(AVG(f.ips), 2) AS ips_2022,
       ROUND(AVG(t.ida_seguinte), 2) AS ida_2023, ROUND(AVG(t.inde_seguinte), 2) AS inde_2023,
       ROUND(100 * AVG(CASE WHEN f.presente_ano_seguinte THEN 1 ELSE 0 END), 1) AS pct_permaneceu
FROM {FATO} f LEFT JOIN {TRANS} t ON t.id_aluno = f.id_aluno AND t.ano_base = f.ano_pede
WHERE f.ano_pede = 2022 GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q8. Visão multidimensional: como IDA, IEG, IPS e IPP se combinam no INDE?
# MAGIC
# MAGIC **Resposta.** IDA e IEG são os que mais acompanham o INDE (0,73 a 0,82 e 0,65 a 0,80). O IPP vem em seguida e ganhou força (0,44 para 0,75). O IPS é o mais fraco (0,22 a 0,48).
# MAGIC
# MAGIC **Combinações.** O que pesa é o conjunto. Com as quatro dimensões acima da mediana, 80,6% são Topázio e nenhum é Quartzo. Sem nenhuma, 52,3% são Quartzo.
# MAGIC IDA abaixo de 7 **com** engajamento alto resulta em 3,8% de Quartzo; **sem** engajamento, 37,2%.
# MAGIC
# MAGIC **Cuidado.** O INDE é calculado a partir desses indicadores, então a correlação é esperada. O valor está em ver quais combinações separam os alunos.

# COMMAND ----------

consulta("q8_correlacao_inde", f"""
SELECT ano_pede, ROUND(CORR(inde, ida), 2) AS ida, ROUND(CORR(inde, ieg), 2) AS ieg,
       ROUND(CORR(inde, ips), 2) AS ips, ROUND(CORR(inde, ipp), 2) AS ipp
FROM {FATO} WHERE em_escopo_indicadores AND metodologia_inde = 'Padrão' GROUP BY ano_pede ORDER BY ano_pede""")

# COMMAND ----------

consulta("q8_combinacoes", f"""
-- "Alto" = acima da mediana do próprio ano. 2023 a 2025 (2022 não tem IPP)
WITH m AS (SELECT ano_pede, PERCENTILE(ida, 0.5) ida, PERCENTILE(ieg, 0.5) ieg, PERCENTILE(ipp, 0.5) ipp, PERCENTILE(ips, 0.5) ips
           FROM {FATO} WHERE em_escopo_indicadores AND ipp IS NOT NULL GROUP BY 1),
c AS (SELECT f.inde, f.pedra, (CASE WHEN f.ida >= m.ida THEN 1 ELSE 0 END) + (CASE WHEN f.ieg >= m.ieg THEN 1 ELSE 0 END)
             + (CASE WHEN f.ipp >= m.ipp THEN 1 ELSE 0 END) + (CASE WHEN f.ips >= m.ips THEN 1 ELSE 0 END) AS dimensoes_altas
      FROM {FATO} f JOIN m USING (ano_pede) WHERE em_escopo_indicadores AND f.ipp IS NOT NULL)
SELECT dimensoes_altas, COUNT(*) AS alunos, ROUND(AVG(inde), 2) AS inde_medio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS pct_topazio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1) AS pct_quartzo
FROM c GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q8_ida_x_ieg", f"""
SELECT CASE WHEN ida >= 7 THEN 'IDA 7 ou mais' ELSE 'IDA abaixo de 7' END AS desempenho,
       CASE WHEN ieg >= 8 THEN 'IEG 8 ou mais' ELSE 'IEG abaixo de 8' END AS engajamento,
       COUNT(*) AS alunos, ROUND(AVG(inde), 2) AS inde_medio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS pct_topazio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1) AS pct_quartzo
FROM {FATO} WHERE em_escopo_indicadores AND ida IS NOT NULL AND ieg IS NOT NULL GROUP BY ALL ORDER BY inde_medio DESC""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q9. Risco: quem precisa de acompanhamento adicional?
# MAGIC
# MAGIC **Resposta.** Propomos uma regra simples, com **1 ponto por sinal**: IEG abaixo de 8, IDA abaixo de 5, IPV abaixo de 6,5 e atraso de fase (régua 2024).
# MAGIC Prioridade **Alta** = 3 ou 4 sinais; **Média** = 2; **Baixa** = 0 ou 1.
# MAGIC
# MAGIC **Ela separa bem.** No ano seguinte, saiu da base ou ficou em Quartzo: 16,0% de quem tinha 0 sinais e 81,4% de quem tinha 4.
# MAGIC
# MAGIC **Para agir agora.** Em 2025 são **168 alunos em prioridade Alta**: 116 nos Anos Iniciais, 49 nos Anos Finais e 3 no Ensino Médio. A lista, com os sinais de cada um, está em `vw_prioridade_2025`.
# MAGIC
# MAGIC **Modelo preditivo.** É viável, mas não compensa por enquanto: ver notebook 06.
# MAGIC
# MAGIC **Cuidado.** "Saiu da base" não informa o motivo (mudança, conclusão, desistência). A Casa Mágica 2025 fica fora porque não tem IPV.

# COMMAND ----------

consulta("q9_desfecho_por_sinais", f"""
SELECT n_sinais_risco, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN desfecho_desfavoravel THEN 1 ELSE 0 END), 1) AS pct_desfecho_desfavoravel
FROM {FATO} WHERE desfecho_desfavoravel IS NOT NULL AND n_sinais_risco IS NOT NULL GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q9_prioridade_por_ano", f"""
SELECT ano_pede, prioridade, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN desfecho_desfavoravel THEN 1 WHEN NOT desfecho_desfavoravel THEN 0 END), 1) AS pct_desfecho_desfavoravel
FROM {FATO} WHERE desfecho_desfavoravel IS NOT NULL AND prioridade IS NOT NULL GROUP BY ALL
ORDER BY ano_pede, CASE prioridade WHEN 'Alta' THEN 1 WHEN 'Média' THEN 2 ELSE 3 END""")

# COMMAND ----------

consulta("q9_sensibilidade_desfecho", f"""
-- A regra continua funcionando se o desfecho usar a Pedra ajustada? E a IDA = 0?
SELECT f.ano_pede, COUNT(*) AS alunos_prioridade_alta,
       ROUND(100 * AVG(CASE WHEN f.desfecho_desfavoravel THEN 1 ELSE 0 END), 1) AS pct_desfecho_oficial,
       ROUND(100 * AVG(CASE WHEN NOT f.presente_ano_seguinte OR n.pedra_ajustada = 'Quartzo' THEN 1 ELSE 0 END), 1) AS pct_desfecho_ajustado
FROM {FATO} f LEFT JOIN {FATO} n ON n.id_aluno = f.id_aluno AND n.ano_pede = f.ano_pede + 1
WHERE f.desfecho_desfavoravel IS NOT NULL AND f.prioridade = 'Alta' GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q9_prioridade_2025", f"""
SELECT segmento_ordem, segmento, COUNT(*) AS alunos,
       SUM(CASE WHEN prioridade = 'Alta' THEN 1 ELSE 0 END) AS alta, SUM(CASE WHEN prioridade = 'Média' THEN 1 ELSE 0 END) AS media,
       SUM(CASE WHEN prioridade = 'Baixa' THEN 1 ELSE 0 END) AS baixa,
       ROUND(100 * AVG(CASE WHEN prioridade = 'Alta' THEN 1 ELSE 0 END), 1) AS pct_alta
FROM {FATO} WHERE ano_pede = 2025 AND prioridade IS NOT NULL GROUP BY ALL ORDER BY segmento_ordem""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q10. Efetividade: há evolução positiva de Quartzo a Topázio?
# MAGIC
# MAGIC **Resposta.** O retrato melhora: Topázio foi de 15,1% para 32,0% entre 2022 e 2025, e Quartzo caiu de 15,3% para 11,8%. **Mas boa parte vem de quem entra e sai**,
# MAGIC não da evolução de cada aluno.
# MAGIC
# MAGIC **Evidência.** Os 321 alunos presentes nos quatro anos praticamente não mudaram de INDE (7,52 para 7,45). Neles, Topázio subiu de 27,7% para 37,4%, mas Quartzo também, de 4,4% para 13,7%: o grupo se polarizou.
# MAGIC **Ajuste de 2023.** O INDE oficial contou como zero a autoavaliação de quem não respondeu. Sem esse efeito, o INDE de 2023 sobe de 7,34 para 7,49, e a série de 2023 a 2025 passa de
# MAGIC estável (7,34, 7,40 e 7,38) para levemente decrescente (7,49, 7,41 e 7,39). Quartzo em 2023 seria 4,1%, e não 7,7%. Os mesmos alunos sobem em 2022-23 (28,6% subiram e 16,7% caíram de Pedra) e recuam em 2023-24 (17,8% e 31,7%).
# MAGIC
# MAGIC **O recuo mais recente não depende do ajuste.** Entre 2024 e 2025, 32,9% caíram de Pedra e 15,7% subiram. Quem sai já tinha INDE menor (6,84 contra 7,58 em 2024), o que eleva a média de quem fica.
# MAGIC
# MAGIC **Por que não atribuir ao programa.** Não há grupo de comparação, a permanência não é aleatória, e a estrutura de fases e a métrica do INDE mudaram no período.

# COMMAND ----------

consulta("q10_pedras_por_ano", f"""
SELECT ano_pede, ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1) AS quartzo,
       ROUND(100 * AVG(CASE WHEN pedra = 'Ágata' THEN 1 ELSE 0 END), 1) AS agata,
       ROUND(100 * AVG(CASE WHEN pedra = 'Ametista' THEN 1 ELSE 0 END), 1) AS ametista,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS topazio
FROM {FATO} WHERE em_escopo_indicadores AND pedra IS NOT NULL GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q10_movimento", f"""
SELECT ano_base, ano_seguinte, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN movimento_pedra = 'Subiu' THEN 1 ELSE 0 END), 1) AS pct_subiu,
       ROUND(100 * AVG(CASE WHEN movimento_pedra = 'Manteve' THEN 1 ELSE 0 END), 1) AS pct_manteve,
       ROUND(100 * AVG(CASE WHEN movimento_pedra = 'Caiu' THEN 1 ELSE 0 END), 1) AS pct_caiu,
       ROUND(AVG(delta_inde), 2) AS variacao_inde
FROM {TRANS} WHERE movimento_pedra IS NOT NULL GROUP BY ALL ORDER BY 1""")

# COMMAND ----------

consulta("q10_painel_4_anos", f"""
-- Os MESMOS alunos presentes nos quatro anos: neutraliza entradas e saídas
WITH p AS (SELECT id_aluno FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1 HAVING COUNT(DISTINCT ano_pede) = 4)
SELECT ano_pede, COUNT(*) AS alunos, ROUND(AVG(inde), 2) AS inde_medio, ROUND(AVG(ida), 2) AS ida_medio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS pct_topazio,
       ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1) AS pct_quartzo
FROM {FATO} JOIN p USING (id_aluno) WHERE em_escopo_indicadores GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q10_sensibilidade_autoavaliacao", f"""
-- O que muda quando a não resposta à autoavaliação deixa de contar como zero no INDE?
WITH ano AS (
  SELECT ano_pede, COUNT(*) AS alunos, ROUND(AVG(inde), 2) AS inde_oficial, ROUND(AVG(inde_ajustado), 2) AS inde_ajustado,
         ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1) AS quartzo_oficial,
         ROUND(100 * AVG(CASE WHEN pedra_ajustada = 'Quartzo' THEN 1 ELSE 0 END), 1) AS quartzo_ajustado,
         ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1) AS topazio_oficial,
         ROUND(100 * AVG(CASE WHEN pedra_ajustada = 'Topázio' THEN 1 ELSE 0 END), 1) AS topazio_ajustado
  FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1),
p AS (SELECT id_aluno FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1 HAVING COUNT(DISTINCT ano_pede) = 4),
painel AS (SELECT ano_pede, ROUND(AVG(inde_ajustado), 2) AS painel_inde_ajustado,
                  ROUND(100 * AVG(CASE WHEN pedra_ajustada = 'Quartzo' THEN 1 ELSE 0 END), 1) AS painel_quartzo_ajustado
           FROM {FATO} JOIN p USING (id_aluno) WHERE em_escopo_indicadores GROUP BY 1)
SELECT * FROM ano JOIN painel USING (ano_pede) ORDER BY ano_pede""")

# COMMAND ----------

consulta("q10_movimento_ajustado", f"""
SELECT ano_base, ano_seguinte, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN movimento_pedra_ajustado = 'Subiu' THEN 1 ELSE 0 END), 1) AS pct_subiu,
       ROUND(100 * AVG(CASE WHEN movimento_pedra_ajustado = 'Manteve' THEN 1 ELSE 0 END), 1) AS pct_manteve,
       ROUND(100 * AVG(CASE WHEN movimento_pedra_ajustado = 'Caiu' THEN 1 ELSE 0 END), 1) AS pct_caiu,
       ROUND(AVG(delta_inde_ajustado), 2) AS variacao_inde
FROM {TRANS} WHERE movimento_pedra_ajustado IS NOT NULL GROUP BY ALL ORDER BY 1""")

# COMMAND ----------

consulta("q10_alternativas_de_tratamento", f"""
-- Por que não remover os alunos? Comparação das três opções
SELECT ano_pede, COUNT(*) AS alunos, SUM(CASE WHEN iaa_sem_resposta THEN 1 ELSE 0 END) AS alunos_removidos,
       ROUND(AVG(iaa_original), 2) AS iaa_com_zeros, ROUND(AVG(iaa), 2) AS iaa_sem_zeros,
       ROUND(AVG(ida), 2) AS ida_todos, ROUND(AVG(CASE WHEN NOT iaa_sem_resposta THEN ida END), 2) AS ida_removendo,
       ROUND(CORR(iaa_original, inde), 2) AS corr_iaa_inde_com_zeros, ROUND(CORR(iaa, inde), 2) AS corr_iaa_inde_sem_zeros
FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q10_quem_sai", f"""
SELECT ano_pede, CASE WHEN presente_ano_seguinte THEN 'Permaneceu' ELSE 'Saiu' END AS grupo, COUNT(*) AS alunos,
       ROUND(AVG(inde), 2) AS inde_medio, ROUND(AVG(ieg), 2) AS ieg_medio, ROUND(AVG(ida), 2) AS ida_medio
FROM {FATO} WHERE em_escopo_indicadores AND segmento_ordem <= 2 AND presente_ano_seguinte IS NOT NULL GROUP BY ALL ORDER BY 1, 2""")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Q11. Achados adicionais e oportunidades
# MAGIC
# MAGIC **1. Engajamento baixo antecede a saída.** Permanecem no ano seguinte 40,6% dos alunos com IEG abaixo de 6, contra 85,5% com IEG 9 ou mais (Ensino Fundamental, 2022-2024).
# MAGIC
# MAGIC **2. A vantagem da escola privada é, em boa parte, seleção.** Bolsistas têm INDE de 8,42, contra 7,20 na rede pública. Mas quem migrou da pública em 2024-25 já tinha 8,37 antes da mudança.
# MAGIC
# MAGIC **3. A régua de 2025 infla o atraso.** Sem esse ajuste, a gestão poderia concluir que o programa piorou (ver Q1).
# MAGIC
# MAGIC **4. Há dispersão entre escolas.** Entre as 14 escolas com 25 alunos ou mais, o IDA médio vai de 5,05 a 7,53. Serve para organizar o apoio por território, não para ranquear escolas.
# MAGIC
# MAGIC **Ações, por ordem de prioridade**
# MAGIC
# MAGIC | # | Ação | Evidência | Impacto | Viabilidade |
# MAGIC |---|---|---|---|---|
# MAGIC | 1 | Acompanhar já os 168 alunos em prioridade Alta | 78,4% dos marcados em 2024 tiveram desfecho desfavorável | Alto | Alta: lista pronta |
# MAGIC | 2 | Alerta de engajamento: contato quando o IEG cair abaixo de 8 | permanência de 61,4% ou menos abaixo de 8 | Alto | Alta: dado já coletado |
# MAGIC | 3 | Reforço na passagem de nível dos Anos Iniciais | quem avançou de nível perdeu 1,33 ponto de IDA em 2024-25 (era 0,33 em 2022-23) | Alto | Média: exige horas de professor |
# MAGIC | 4 | Conversa de devolutiva com os 208 alunos que se veem bem com IDA baixo | distância entre IAA e IDA | Médio | Alta |
# MAGIC | 5 | Registrar o motivo de saída e publicar as duas réguas de defasagem | hoje não dá para separar conclusão de desistência | Médio (destrava análises) | Alta |

# COMMAND ----------

consulta("q11_permanencia_ieg", f"""
SELECT CASE WHEN ieg < 6 THEN '1. abaixo de 6' WHEN ieg < 8 THEN '2. 6 a 8'
            WHEN ieg < 9 THEN '3. 8 a 9' ELSE '4. 9 ou mais' END AS faixa_ieg, COUNT(*) AS alunos,
       ROUND(100 * AVG(CASE WHEN presente_ano_seguinte THEN 1 ELSE 0 END), 1) AS pct_permanece
FROM {FATO} WHERE em_escopo_indicadores AND segmento_ordem <= 2 AND presente_ano_seguinte IS NOT NULL AND ieg IS NOT NULL
GROUP BY 1 ORDER BY 1""")

# COMMAND ----------

consulta("q11_tipo_instituicao_2025", f"""
SELECT tipo_instituicao, COUNT(*) AS alunos, ROUND(AVG(inde), 2) AS inde_medio, ROUND(AVG(ida), 2) AS ida_medio,
       ROUND(AVG(ieg), 2) AS ieg_medio, ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1) AS pct_atraso_oficial
FROM {FATO} WHERE em_escopo_indicadores AND ano_pede = 2025 GROUP BY 1 HAVING COUNT(*) >= 25 ORDER BY 2 DESC""")

# COMMAND ----------

consulta("q11_bolsa_antes_depois", f"""
-- Quem migrou da escola pública para a privada já era mais forte ANTES da mudança (seleção)
SELECT t.ano_base, a.tipo_instituicao AS antes, d.tipo_instituicao AS depois, COUNT(*) AS alunos,
       ROUND(AVG(t.inde_base), 2) AS inde_antes, ROUND(AVG(t.delta_inde), 2) AS variacao_inde
FROM {TRANS} t JOIN {FATO} a ON a.id_aluno = t.id_aluno AND a.ano_pede = t.ano_base
JOIN {FATO} d ON d.id_aluno = t.id_aluno AND d.ano_pede = t.ano_seguinte
WHERE a.tipo_instituicao = 'Pública' AND t.delta_inde IS NOT NULL AND (d.tipo_instituicao = 'Pública' OR d.tipo_instituicao LIKE 'Privada%')
GROUP BY ALL ORDER BY 1, 3""")

# COMMAND ----------

consulta("q11_escolas_2025", f"""
-- Dispersão entre escolas com 25 alunos ou mais (uso interno: não é ranking de qualidade da escola)
WITH e AS (SELECT escola, COUNT(*) AS alunos, AVG(ida) AS ida, AVG(inde) AS inde FROM {FATO}
           WHERE em_escopo_indicadores AND ano_pede = 2025 AND escola IS NOT NULL GROUP BY 1 HAVING COUNT(*) >= 25)
SELECT COUNT(*) AS escolas, SUM(alunos) AS alunos, ROUND(MIN(ida), 2) AS menor_ida, ROUND(MAX(ida), 2) AS maior_ida,
       ROUND(MIN(inde), 2) AS menor_inde, ROUND(MAX(inde), 2) AS maior_inde FROM e""")

# COMMAND ----------

consulta("q11_notas_anos_iniciais", f"""
SELECT ano_pede, COUNT(*) AS alunos, ROUND(AVG(nota_mat), 2) AS matematica, ROUND(AVG(nota_por), 2) AS portugues
FROM {FATO} WHERE em_escopo_indicadores AND segmento_ordem = 1 GROUP BY 1 ORDER BY 1""")
