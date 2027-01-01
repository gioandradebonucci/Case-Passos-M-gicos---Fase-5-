# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Gold: camada analítica
# MAGIC
# MAGIC Tabelas consumidas pelo **AI/BI Dashboard** e pelo **Genie**. Todas têm comentário de tabela e de
# MAGIC colunas (contexto semântico do Requisito 1).
# MAGIC
# MAGIC | Objeto | Grão | Uso principal |
# MAGIC |---|---|---|
# MAGIC | `fato_aluno_ano` | aluno x ano | KPIs, distribuições, comparações entre grupos (Q1-Q8) |
# MAGIC | `fato_transicao_anual` | aluno x par de anos consecutivos | evolução, trajetórias, risco (Q2, Q7, Q9, Q10) |
# MAGIC | `dim_fase` | fase x esquema | equivalência de fases 2024 x 2025, ano escolar, segmento |
# MAGIC | `dim_indicador` | indicador | significado, fórmula, pesos e limitações |
# MAGIC | `vw_*` | agregados | atalhos para o dashboard e SQLs de referência do Genie |
# MAGIC
# MAGIC Relacionamentos: `fato_aluno_ano.id_aluno = fato_transicao_anual.id_aluno`;
# MAGIC `fato_aluno_ano (esquema_fase, fase_num, casa_magica) = dim_fase (esquema_fase, fase_num, casa_magica)`.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

# MAGIC %run ./_semantica

# COMMAND ----------

from pyspark.sql import functions as F

aluno_ano = spark.table(tabela(SCHEMA_SILVER, "aluno_ano"))

# ---------------------------------------------------------------------------
# Dimensões
# ---------------------------------------------------------------------------
salvar_tabela(spark.createDataFrame(linhas_dim_fase(), SCHEMA_DIM_FASE),
              SCHEMA_GOLD, "dim_fase", DESCRICOES_TABELAS["gold.dim_fase"], COL_DIM_FASE)

schema_ind = ("sigla STRING, nome STRING, dimensao STRING, descricao STRING, formula STRING, escala STRING, "
              "peso_inde_padrao DOUBLE, peso_inde_casa_magica DOUBLE, anos STRING, observacoes STRING")
salvar_tabela(spark.createDataFrame(INDICADORES, schema_ind),
              SCHEMA_GOLD, "dim_indicador", DESCRICOES_TABELAS["gold.dim_indicador"], COL_DIM_INDICADOR)

# COMMAND ----------

# ---------------------------------------------------------------------------
# fato_aluno_ano
# ---------------------------------------------------------------------------
c = F.col
inde_padrao = (0.1 * c("ian") + 0.2 * c("ida") + 0.2 * c("ieg") + 0.1 * c("iaa_original")
               + 0.1 * c("ips") + 0.1 * c("ipp") + 0.2 * c("ipv"))
inde_cm = 0.5 * c("ida") + 0.1 * (c("ieg") + c("iaa_original") + c("ips") + c("itp") + c("oe"))

presenca = aluno_ano.select("id_aluno", "ano_pede").distinct()
ant = presenca.select("id_aluno", (c("ano_pede") + 1).alias("ano_pede")).withColumn("presente_ano_anterior", F.lit(True))
seg = presenca.select("id_aluno", (c("ano_pede") - 1).alias("ano_pede")).withColumn("presente_ano_seguinte", F.lit(True))
ULTIMO_ANO, PRIMEIRO_ANO = max(ANOS_PEDE), min(ANOS_PEDE)

fato = (aluno_ano
    .withColumn("em_escopo_indicadores",
                c("inde").isNotNull() & ~c("segmento").isin("Universitários", "Formados"))
    .withColumn("inde_recalculado",
                F.when(c("metodologia_inde") == "Casa Mágica 2025", inde_cm)
                 .when(c("ano_pede") >= 2023, inde_padrao))
    .withColumn("pedra_pela_regra",
                F.when(c("inde").isNull(), None)
                 .when(c("inde") <= 6.0, "Quartzo").when(c("inde") <= 7.0, "Ágata")
                 .when(c("inde") < 8.0, "Ametista").otherwise("Topázio"))
    # INDE oficial contou a não resposta como zero. O peso do IAA é 0,1: refazemos com os 0,9 restantes
    .withColumn("inde_ajustado", F.when(c("iaa_sem_resposta"), c("inde") / 0.9).otherwise(c("inde")))
    .withColumn("pedra_ajustada",
                F.when(~c("iaa_sem_resposta") | c("inde").isNull(), c("pedra"))
                 .when(c("inde_ajustado") <= 6.0, "Quartzo").when(c("inde_ajustado") <= 7.0, "Ágata")
                 .when(c("inde_ajustado") < 8.0, "Ametista").otherwise("Topázio"))
    .withColumn("gap_iaa_ida", F.round(c("iaa") - c("ida"), 3))
    .withColumn("gap_iaa_ieg", F.round(c("iaa") - c("ieg"), 3))
    .join(ant, ["id_aluno", "ano_pede"], "left")
    .join(seg, ["id_aluno", "ano_pede"], "left")
    .withColumn("presente_ano_anterior",
                F.when(c("ano_pede") == PRIMEIRO_ANO, None).otherwise(F.coalesce(c("presente_ano_anterior"), F.lit(False))))
    .withColumn("presente_ano_seguinte",
                F.when(c("ano_pede") == ULTIMO_ANO, None).otherwise(F.coalesce(c("presente_ano_seguinte"), F.lit(False))))
)

# --- Régua única de defasagem e regra de priorização (definições em _semantica) ---
def _de_para(coluna, mapa):
    return F.expr(f"CASE {coluna} " + " ".join(f"WHEN {k} THEN {v}" for k, v in mapa.items()) + " END")

fato = (fato
    .withColumn("defasagem_regua_2024",
                F.when((c("ano_pede") == 2025) & ~c("casa_magica"),
                       _de_para("fase_num", REGUA_2024_FASE_EFETIVA) - _de_para("fase_ideal_num", REGUA_2024_FASE_IDEAL))
                 .otherwise(c("defasagem")))
    .withColumn("em_atraso", c("defasagem") < 0)
    .withColumn("em_atraso_regua_2024", c("defasagem_regua_2024") < 0)
    .withColumn("sinal_engajamento", c("ieg") < LIMITES_RISCO["ieg"])
    .withColumn("sinal_desempenho", c("ida") < LIMITES_RISCO["ida"])
    .withColumn("sinal_ponto_virada", c("ipv") < LIMITES_RISCO["ipv"])
    .withColumn("sinal_defasagem", c("em_atraso_regua_2024"))
    .withColumn("n_sinais_risco",
                F.when(c("em_escopo_indicadores"),
                       c("sinal_engajamento").cast("int") + c("sinal_desempenho").cast("int")
                       + c("sinal_ponto_virada").cast("int") + c("sinal_defasagem").cast("int")))
    .withColumn("prioridade", F.when(c("n_sinais_risco") >= 3, "Alta").when(c("n_sinais_risco") == 2, "Média")
                               .when(c("n_sinais_risco") <= 1, "Baixa"))
)
proximo = fato.filter(c("em_escopo_indicadores")).select(
    "id_aluno", (c("ano_pede") - 1).alias("ano_pede"), c("inde").alias("inde_prox"))
fato = (fato.join(proximo, ["id_aluno", "ano_pede"], "left")
    .withColumn("desfecho_desfavoravel",
                F.when(c("em_escopo_indicadores") & (c("segmento_ordem") <= 2) & c("presente_ano_seguinte").isNotNull(),
                       F.when(~c("presente_ano_seguinte"), F.lit(True)).otherwise(c("inde_prox") <= 6.0)))
    .drop("inde_prox"))

colunas_fato = list(COL_ALUNO_ANO.keys()) + list(COL_GOLD_EXTRA.keys())
fato = fato.select(*colunas_fato).orderBy("ano_pede", "id_aluno")
salvar_tabela(fato, SCHEMA_GOLD, "fato_aluno_ano", DESCRICOES_TABELAS["gold.fato_aluno_ano"],
              {**COL_ALUNO_ANO, **COL_GOLD_EXTRA})

# COMMAND ----------

# ---------------------------------------------------------------------------
# fato_transicao_anual (aluno presente em anos consecutivos)
# ---------------------------------------------------------------------------
f = spark.table(tabela(SCHEMA_GOLD, "fato_aluno_ano"))
ind = ["inde", "ida", "ieg", "iaa", "ips", "ipp", "ipv", "ian", "defasagem"]
base_cols = ["segmento", "fase_nome", "nivel_2025_min", "pedra", "pedra_ajustada", "inde_ajustado",
             "pedra_ordem", "faixa_defasagem", "metodologia_inde"] + ind
a = f.select("id_aluno", c("ano_pede").alias("ano_base"), *[c(x).alias(f"{x}_base") for x in base_cols])
b = f.select("id_aluno", (c("ano_pede") - 1).alias("ano_base"), *[c(x).alias(f"{x}_seguinte") for x in base_cols])

def ordem(coluna):
    return F.array_position(F.array(*[F.lit(p) for p, *_ in PEDRAS]), c(coluna))


t = (a.join(b, ["id_aluno", "ano_base"], "inner")
      .withColumn("ano_seguinte", c("ano_base") + 1)
      .withColumn("avancou_nivel", c("nivel_2025_min_seguinte") > c("nivel_2025_min_base"))
      .withColumn("movimento_pedra",
                  F.when(c("pedra_ordem_base").isNull() | c("pedra_ordem_seguinte").isNull(), None)
                   .when(c("pedra_ordem_seguinte") > c("pedra_ordem_base"), "Subiu")
                   .when(c("pedra_ordem_seguinte") < c("pedra_ordem_base"), "Caiu")
                   .otherwise("Manteve"))
      .withColumn("delta_inde_ajustado", F.round(c("inde_ajustado_seguinte") - c("inde_ajustado_base"), 4))
      .withColumn("movimento_pedra_ajustado",
                  F.when(c("pedra_ajustada_base").isNull() | c("pedra_ajustada_seguinte").isNull(), None)
                   .when(ordem("pedra_ajustada_seguinte") > ordem("pedra_ajustada_base"), "Subiu")
                   .when(ordem("pedra_ajustada_seguinte") < ordem("pedra_ajustada_base"), "Caiu")
                   .otherwise("Manteve"))
      .withColumn("comparavel_inde", c("metodologia_inde_base") == c("metodologia_inde_seguinte")))
for x in ind:
    t = t.withColumn(f"delta_{x}", F.round(c(f"{x}_seguinte") - c(f"{x}_base"), 4))

col_t = (["id_aluno", "ano_base", "ano_seguinte", "segmento_base", "segmento_seguinte", "fase_nome_base",
          "fase_nome_seguinte", "avancou_nivel", "pedra_base", "pedra_seguinte", "movimento_pedra",
          "movimento_pedra_ajustado", "delta_inde_ajustado", "faixa_defasagem_base", "faixa_defasagem_seguinte", "comparavel_inde"]
         + [f"{x}_{s}" for x in ind for s in ("base", "seguinte")] + [f"delta_{x}" for x in ind])
salvar_tabela(t.select(*col_t).orderBy("ano_base", "id_aluno"), SCHEMA_GOLD, "fato_transicao_anual",
              DESCRICOES_TABELAS["gold.fato_transicao_anual"], COL_TRANSICAO)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Views agregadas (dashboard e SQL de referência)
# MAGIC Todas filtram `em_escopo_indicadores = true` (alunos com INDE, fora Universitários/Formados).

# COMMAND ----------

FATO = tabela(SCHEMA_GOLD, "fato_aluno_ano")

criar_view("vw_resumo_ano", f"""
SELECT ano_pede,
       COUNT(*)                                                   AS alunos,
       ROUND(AVG(inde), 3)                                        AS inde_medio,
       ROUND(AVG(ida), 3) AS ida_medio, ROUND(AVG(ieg), 3) AS ieg_medio,
       ROUND(AVG(inde_ajustado), 3) AS inde_ajustado_medio,
       ROUND(100 * AVG(CASE WHEN iaa_sem_resposta THEN 1 ELSE 0 END), 1) AS pct_sem_autoavaliacao,
       ROUND(AVG(iaa), 3) AS iaa_medio, ROUND(AVG(ips), 3) AS ips_medio,
       ROUND(AVG(ipp), 3) AS ipp_medio, ROUND(AVG(ipv), 3) AS ipv_medio,
       ROUND(AVG(ian), 3) AS ian_medio,
       ROUND(100 * AVG(CASE WHEN faixa_defasagem = 'Severa' THEN 1 ELSE 0 END), 1)   AS pct_defasagem_severa,
       ROUND(100 * AVG(CASE WHEN faixa_defasagem = 'Moderada' THEN 1 ELSE 0 END), 1) AS pct_defasagem_moderada,
       ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1)            AS pct_em_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN em_atraso_regua_2024 THEN 1 ELSE 0 END), 1) AS pct_em_atraso_regua_2024,
       ROUND(100 * AVG(CASE WHEN pedra = 'Quartzo' THEN 1 ELSE 0 END), 1)  AS pct_quartzo,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1 ELSE 0 END), 1)  AS pct_topazio,
       ROUND(100 * AVG(CASE WHEN ingressante THEN 1 ELSE 0 END), 1)        AS pct_ingressantes
FROM {FATO}
WHERE em_escopo_indicadores
GROUP BY ano_pede
""", "KPIs por ano (alunos em escopo de indicadores).")

criar_view("vw_indicadores_ano_segmento", f"""
SELECT ano_pede, segmento_ordem, segmento, COUNT(*) AS alunos,
       ROUND(AVG(inde), 3) AS inde_medio, ROUND(AVG(ida), 3) AS ida_medio, ROUND(AVG(ieg), 3) AS ieg_medio,
       ROUND(AVG(iaa), 3) AS iaa_medio, ROUND(AVG(ips), 3) AS ips_medio, ROUND(AVG(ipp), 3) AS ipp_medio,
       ROUND(AVG(ipv), 3) AS ipv_medio, ROUND(AVG(ian), 3) AS ian_medio, ROUND(AVG(defasagem), 3) AS defasagem_media
FROM {FATO}
WHERE em_escopo_indicadores
GROUP BY ano_pede, segmento_ordem, segmento
""", "Médias dos indicadores por ano e segmento harmonizado.")

criar_view("vw_distribuicao_pedra", f"""
SELECT ano_pede, segmento, pedra, COUNT(*) AS alunos,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano_pede, segmento), 1) AS pct_no_segmento,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano_pede), 1)           AS pct_no_ano
FROM {FATO}
WHERE em_escopo_indicadores AND pedra IS NOT NULL
GROUP BY ano_pede, segmento, pedra
""", "Distribuição de alunos por Pedra, ano e segmento.")

criar_view("vw_distribuicao_defasagem", f"""
SELECT ano_pede, segmento, faixa_defasagem, COUNT(*) AS alunos,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano_pede, segmento), 1) AS pct_no_segmento,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano_pede), 1)           AS pct_no_ano
FROM {FATO}
WHERE em_escopo_indicadores AND faixa_defasagem IS NOT NULL
GROUP BY ano_pede, segmento, faixa_defasagem
""", "Distribuição da defasagem (Adiantado, Em fase, Moderada, Severa) por ano e segmento.")

criar_view("vw_prioridade_2025", f"""
SELECT id_aluno, segmento, fase_nome, turma, tipo_instituicao, prioridade, n_sinais_risco,
       CONCAT_WS(', ', CASE WHEN sinal_engajamento THEN 'Engajamento' END, CASE WHEN sinal_desempenho THEN 'Desempenho' END,
                 CASE WHEN sinal_ponto_virada THEN 'Ponto de virada' END, CASE WHEN sinal_defasagem THEN 'Defasagem' END) AS sinais,
       ROUND(inde, 2) AS inde, ROUND(ida, 2) AS ida, ROUND(ieg, 2) AS ieg, ROUND(ipv, 2) AS ipv, pedra
FROM {FATO}
WHERE ano_pede = 2025 AND prioridade IS NOT NULL
""", "Alunos de 2025 com a prioridade de acompanhamento e os sinais que a explicam (Q9).")

criar_view("vw_permanencia_anual", f"""
SELECT ano_pede AS ano_base, segmento, COUNT(*) AS alunos,
       SUM(CASE WHEN presente_ano_seguinte THEN 1 ELSE 0 END) AS presentes_ano_seguinte,
       ROUND(100 * AVG(CASE WHEN presente_ano_seguinte THEN 1 ELSE 0 END), 1) AS pct_permanencia
FROM {FATO}
WHERE presente_ano_seguinte IS NOT NULL AND segmento NOT IN ('Universitários', 'Formados')
GROUP BY ano_pede, segmento
""", "Percentual de alunos que aparecem na pesquisa do ano seguinte (2024->2025 depende do vínculo de RA).")
