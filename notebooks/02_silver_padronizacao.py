# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver: padronização e integração
# MAGIC
# MAGIC Transforma as 4 tabelas bronze em uma base única e consistente (`aluno_ano`: uma linha por
# MAGIC aluno e ano). Principais regras (detalhes e evidências em `docs/decisoes_tecnicas.md`):
# MAGIC
# MAGIC | # | Problema na origem | Tratamento |
# MAGIC |---|---|---|
# MAGIC | 1 | Nomes de colunas mudam a cada ano (`Matem`/`Mat`, `Defas`/`Defasagem`, `INDE 22`/`INDE 2023`...) | De-para explícito `MAPA_COLUNAS` |
# MAGIC | 2 | Formato da fase muda (0-7; `FASE n`; fase+turma `3B`) | `fase_num` extraído por regra única |
# MAGIC | 3 | Estrutura de fases reorganizada em 2025 | Join com `dim_fase` (tabela oficial de correspondência), gerando ano escolar e segmento |
# MAGIC | 4 | **RA renumerado em 2025** (não identifica o mesmo aluno) | Vínculo por data de nascimento + gênero + INDE 2024 (`crosswalk_ra_2025`) |
# MAGIC | 5 | Datas de nascimento de 2023 com dia/mês invertidos; idades gravadas como data | Correção explícita |
# MAGIC | 6 | Casa Mágica 2025 grava ITP/OE nas colunas IPP/IPV | Movidos para `itp`/`oe` |
# MAGIC | 7 | Pedra com grafias diferentes e valor `INCLUIR` | Padronizada; `pedra_status` |
# MAGIC | 8 | IAA = 0 (não resposta) e notas de 10,002 ou 10,01 | IAA nulo com `iaa_original` e `iaa_sem_resposta`; teto de 10 |
# MAGIC | 9 | Nomes reais de avaliadores na aba 2025 | Colunas de avaliador não passam para a silver (privacidade) |

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

# MAGIC %run ./_semantica

# COMMAND ----------

from functools import reduce

from pyspark.sql import Window
from pyspark.sql import functions as F

# ---------------------------------------------------------------------------
# 1. De-para de colunas: nome canônico -> coluna bronze em cada ano
# ---------------------------------------------------------------------------
def _todos(col):
    return {a: col for a in ANOS_PEDE}

MAPA_COLUNAS = {
    "ra": _todos("ra"),
    "fase_raw": _todos("fase"),
    "turma_raw": _todos("turma"),
    "genero_raw": _todos("genero"),
    "ano_nasc_raw": {2022: "ano_nasc"},
    "data_nasc_raw": {2023: "data_de_nasc", 2024: "data_de_nasc", 2025: "data_de_nasc"},
    "idade_raw": {2022: "idade_22", 2023: "idade", 2024: "idade", 2025: "idade"},
    "ano_ingresso_raw": _todos("ano_ingresso"),
    "instituicao_raw": _todos("instituicao_de_ensino"),
    "escola_raw": {2024: "escola", 2025: "escola"},
    "inde_raw": {2022: "inde_22", 2023: "inde_2023", 2024: "inde_2024", 2025: "inde_2025"},
    "pedra_raw": {2022: "pedra_22", 2023: "pedra_2023", 2024: "pedra_2024", 2025: "pedra_2025"},
    "inde_ano_anterior_raw": {2025: "inde_24"},       # usado no vínculo de RA 2025
    "iaa_raw": _todos("iaa"), "ieg_raw": _todos("ieg"), "ips_raw": _todos("ips"),
    "ipp_raw": {2023: "ipp", 2024: "ipp", 2025: "ipp"},
    "ida_raw": _todos("ida"), "ipv_raw": _todos("ipv"), "ian_raw": _todos("ian"),
    "mat_raw": {2022: "matem", 2023: "mat", 2024: "mat", 2025: "mat"},
    "por_raw": {2022: "portug", 2023: "por", 2024: "por", 2025: "por"},
    "ing_raw": {2022: "ingles", 2023: "ing", 2024: "ing", 2025: "ing"},
    "n_av_raw": _todos("no_av"),
    "rec_psicologia": {2022: "rec_psicologia"},
    "indicado_raw": {2022: "indicado"},
    "atingiu_pv_raw": {2022: "atingiu_pv"},
    "fase_ideal_planilha": _todos("fase_ideal"),
    "defasagem_raw": {2022: "defas", 2023: "defasagem", 2024: "defasagem", 2025: "defasagem"},
    "destaque_ieg": {2022: "destaque_ieg"},
    "destaque_ida": {2022: "destaque_ida"},
    "destaque_ipv": {2022: "destaque_ipv"},
    "cg_raw": {2022: "cg"}, "cf_raw": {2022: "cf"}, "ct_raw": {2022: "ct"},
}


def ler_ano(ano):
    df = spark.table(tabela(SCHEMA_BRONZE, f"pede_{ano}"))
    faltando = [c for m in MAPA_COLUNAS.values() for a, c in m.items() if a == ano and c not in df.columns]
    assert not faltando, f"{ano}: colunas esperadas não encontradas na bronze: {faltando}"
    cols = [
        (F.col(m[ano]) if ano in m else F.lit(None).cast("string")).alias(canon)
        for canon, m in MAPA_COLUNAS.items()
    ]
    return df.select(F.lit(ano).alias("ano_pede"), *cols, F.col("_linha_excel").alias("linha_excel"))


base = reduce(lambda a, b: a.unionByName(b), [ler_ano(a) for a in ANOS_PEDE])

# COMMAND ----------

# ---------------------------------------------------------------------------
# 2. Conversões de tipo e padronizações
# ---------------------------------------------------------------------------
def num(c):
    return F.expr(f"try_cast(trim({c}) as double)")

def inteiro(c):
    return F.expr(f"try_cast(try_cast(trim({c}) as double) as int)")

def sim_nao(c):
    return (F.when(F.lower(F.trim(F.col(c))) == "sim", F.lit(True))
             .when(F.lower(F.trim(F.col(c))).isin("não", "nao"), F.lit(False)))

fase_up = F.upper(F.trim(F.col("fase_raw")))
ideal_up = F.upper(F.trim(F.col("fase_ideal_planilha")))
data_raw = F.trim(F.col("data_nasc_raw"))
ts_iso = F.expr("try_to_timestamp(trim(data_nasc_raw), 'yyyy-MM-dd HH:mm:ss')")
ts_mdy = F.expr("try_to_timestamp(trim(data_nasc_raw), 'M/d/yyyy')")

df = (base
    # --- fases ---
    .withColumn("esquema_fase", F.when(F.col("ano_pede") >= 2025, "novo").otherwise("antigo"))
    .withColumn("fase_num", F.when(fase_up.startswith("ALFA"), F.lit(0))
                             .otherwise(F.expr(r"try_cast(regexp_extract(upper(trim(fase_raw)), '^(?:FASE\\s*)?(\\d+)', 1) as int)")))
    .withColumn("fase_ideal_num", F.when(ideal_up.startswith("ALFA"), F.lit(0))
                                   .otherwise(F.expr(r"try_cast(regexp_extract(upper(fase_ideal_planilha), 'FASE\\s*(\\d+)', 1) as int)")))
    .withColumn("casa_magica",
                ((F.col("esquema_fase") == "antigo") & (F.col("fase_num") == 7) & (F.upper(F.trim("turma_raw")) == "7E"))
                | ((F.col("esquema_fase") == "novo") & (F.col("fase_num") == 11)))
    .withColumn("alfa_grupo", F.nullif(F.regexp_extract(F.upper(F.col("turma_raw")), r"(G\d/G\d)", 1), F.lit("")))
    # --- pessoa ---
    .withColumn("genero", F.when(F.lower("genero_raw").isin("menina", "feminino"), "Feminino")
                           .when(F.lower("genero_raw").isin("menino", "masculino"), "Masculino"))
    .withColumn("data_nascimento",
                F.when((F.col("ano_pede") == 2023) & data_raw.rlike(r"^\d{1,2}/\d{1,2}/\d{4}$"), F.to_date(ts_mdy))
                 # 2023: células que o Excel converteu em data estão com dia e mês invertidos
                 .when((F.col("ano_pede") == 2023) & ts_iso.isNotNull() & (F.dayofmonth(ts_iso) <= 12),
                       F.make_date(F.year(ts_iso), F.dayofmonth(ts_iso), F.month(ts_iso)))
                 .when(F.col("ano_pede") == 2023, F.lit(None).cast("date"))
                 .otherwise(F.to_date(ts_iso)))
    .withColumn("ano_nascimento", F.coalesce(inteiro("ano_nasc_raw"), F.year("data_nascimento")))
    .withColumn("idade",
                # 2023: idade gravada como data do Excel (1900-01-dd) -> dd anos
                F.when(F.trim("idade_raw").startswith("1900-01-"), F.dayofmonth(F.expr("try_to_timestamp(trim(idade_raw), 'yyyy-MM-dd HH:mm:ss')")))
                 .otherwise(inteiro("idade_raw")))
    .withColumn("ano_ingresso", inteiro("ano_ingresso_raw"))
    .withColumn("anos_no_programa", F.col("ano_pede") - F.col("ano_ingresso"))
    .withColumn("ingressante", F.col("ano_pede") == F.col("ano_ingresso"))
    .withColumn("instituicao_ensino", F.trim("instituicao_raw"))
    .withColumn("tipo_instituicao",
                F.when(F.col("instituicao_ensino").isin("Pública", "Escola Pública"), "Pública")
                 .when(F.col("instituicao_ensino").startswith("Privada")
                       | F.col("instituicao_ensino").isin("Rede Decisão", "Escola JP II"), "Privada (bolsa/parceria)")
                 .when(F.col("instituicao_ensino").startswith("Concluiu")
                       | F.col("instituicao_ensino").startswith("Bolsista Universit"), "Concluiu EM / Universitário")
                 .otherwise("Outros / não informado"))
    .withColumn("escola", F.trim("escola_raw"))
    # --- indicadores ---
    .withColumn("inde", num("inde_raw"))
    # IAA = 0 é tratado como não resposta: vira nulo, com o valor original guardado. Sobras de arredondamento acima de 10 viram 10.
    .withColumn("iaa_original", num("iaa_raw"))
    .withColumn("iaa_sem_resposta", F.coalesce(F.col("iaa_original") == 0, F.lit(False)))
    .withColumn("iaa", F.when(F.col("iaa_original") > 0, F.least(F.col("iaa_original"), F.lit(10.0))))
    .withColumn("ieg", num("ieg_raw"))
    .withColumn("ips", num("ips_raw")).withColumn("ida", num("ida_raw"))
    .withColumn("ian", num("ian_raw"))
    .withColumn("ipp_lido", num("ipp_raw")).withColumn("ipv_lido", num("ipv_raw"))
    # o teste de nulo é necessário: least() ignora nulos e devolveria 10
    .withColumn("ipv_lido", F.when(F.col("ipv_lido").isNotNull(), F.least(F.col("ipv_lido"), F.lit(10.0))))
    # Casa Mágica 2025: as colunas IPP/IPV da planilha contêm ITP e OE
    .withColumn("cm25", (F.col("ano_pede") == 2025) & F.col("casa_magica"))
    .withColumn("itp", F.when(F.col("cm25"), F.col("ipp_lido")))
    .withColumn("oe", F.when(F.col("cm25"), F.col("ipv_lido")))
    .withColumn("ipp", F.when(~F.col("cm25"), F.col("ipp_lido")))
    .withColumn("ipv", F.when(~F.col("cm25"), F.col("ipv_lido")))
    .withColumn("metodologia_inde", F.when(F.col("cm25"), "Casa Mágica 2025").otherwise("Padrão"))
    .withColumn("nota_mat", num("mat_raw")).withColumn("nota_por", num("por_raw")).withColumn("nota_ing", num("ing_raw"))
    .withColumn("n_avaliacoes", inteiro("n_av_raw"))
    .withColumn("defasagem", inteiro("defasagem_raw"))
    .withColumn("faixa_defasagem",
                F.when(F.col("defasagem") > 0, "Adiantado")
                 .when(F.col("defasagem") == 0, "Em fase")
                 .when(F.col("defasagem") >= -2, "Moderada")
                 .when(F.col("defasagem") <= -3, "Severa"))
    # --- pedra ---
    .withColumn("pedra_lida", F.trim("pedra_raw"))
    .withColumn("pedra", F.when(F.lower("pedra_lida").isin("agata", "ágata"), "Ágata")
                          .when(F.lower("pedra_lida") == "quartzo", "Quartzo")
                          .when(F.lower("pedra_lida") == "ametista", "Ametista")
                          .when(F.lower("pedra_lida").isin("topazio", "topázio"), "Topázio"))
    .withColumn("pedra_ordem", F.when(F.col("pedra") == "Quartzo", 1).when(F.col("pedra") == "Ágata", 2)
                                .when(F.col("pedra") == "Ametista", 3).when(F.col("pedra") == "Topázio", 4))
    .withColumn("pedra_status", F.when(F.col("pedra").isNotNull(), "Classificada")
                                 .when(F.upper("pedra_lida") == "INCLUIR", "Pendente (INCLUIR)")
                                 .otherwise("Sem classificação"))
    # --- campos só de 2022 ---
    .withColumn("indicado_bolsa", sim_nao("indicado_raw"))
    .withColumn("atingiu_pv", sim_nao("atingiu_pv_raw"))
    .withColumn("ranking_geral", inteiro("cg_raw")).withColumn("ranking_fase", inteiro("cf_raw"))
    .withColumn("ranking_turma", inteiro("ct_raw"))
    .withColumn("inde_ano_anterior", num("inde_ano_anterior_raw"))
)

# COMMAND ----------

# ---------------------------------------------------------------------------
# 3. Harmonização de fases (dim_fase)
# ---------------------------------------------------------------------------
dim_fase = spark.createDataFrame(linhas_dim_fase(), SCHEMA_DIM_FASE)
df = df.join(dim_fase, on=["esquema_fase", "fase_num", "casa_magica"], how="left")

# COMMAND ----------

# ---------------------------------------------------------------------------
# 4. Vínculo do RA de 2025 com o histórico (crosswalk)
# ---------------------------------------------------------------------------
# Evidência: entre os RAs iguais em 2024 e 2025 o gênero só coincide em ~49% (acaso),
# enquanto 2022->2023->2024 coincide em 100%. Portanto o RA de 2025 foi renumerado.
# A aba 2025 traz o INDE 2024 de cada aluno; combinando data de nascimento + gênero +
# INDE 2024 (3 casas) obtemos pares únicos.
chave_24 = (df.filter(F.col("ano_pede") == 2024)
              .select(F.col("ra").alias("ra_historico"), "data_nascimento", "genero",
                      F.round("inde", 3).alias("inde_chave"))
              .filter(F.col("inde_chave").isNotNull() & F.col("data_nascimento").isNotNull()))
chave_25 = (df.filter(F.col("ano_pede") == 2025)
              .select(F.col("ra").alias("ra_2025"), "data_nascimento", "genero",
                      F.round("inde_ano_anterior", 3).alias("inde_chave")))

pares = chave_25.join(chave_24, on=["data_nascimento", "genero", "inde_chave"], how="inner")
w25 = Window.partitionBy("ra_2025")
whist = Window.partitionBy("ra_historico")
pares_unicos = (pares.withColumn("n25", F.count("*").over(w25))
                     .withColumn("nh", F.count("*").over(whist))
                     .filter((F.col("n25") == 1) & (F.col("nh") == 1))
                     .select("ra_2025", "ra_historico"))

crosswalk = (chave_25.select("ra_2025", "inde_chave")
    .join(pares_unicos, "ra_2025", "left")
    .withColumn("status_vinculo",
                F.when(F.col("ra_historico").isNotNull(), "vinculado")
                 .when(F.col("inde_chave").isNull(), "sem_historico")
                 .otherwise("nao_encontrado/ambiguo"))
    .withColumn("id_aluno", F.coalesce("ra_historico",
                                       F.concat(F.lit("RA25-"), F.regexp_extract("ra_2025", r"(\d+)", 1))))
    .withColumn("metodo", F.lit("data_nascimento + genero + round(INDE 2024, 3); somente pares 1-1"))
    .select("ra_2025", "id_aluno", "status_vinculo", "metodo"))

salvar_tabela(crosswalk, SCHEMA_SILVER, "crosswalk_ra_2025",
              DESCRICOES_TABELAS["silver.crosswalk_ra_2025"], COL_CROSSWALK)
display_cw = spark.table(tabela(SCHEMA_SILVER, "crosswalk_ra_2025")).groupBy("status_vinculo").count()
display_cw.show()

# COMMAND ----------

# ---------------------------------------------------------------------------
# 5. Tabela aluno_ano
# ---------------------------------------------------------------------------
cw = spark.table(tabela(SCHEMA_SILVER, "crosswalk_ra_2025")).select(
    F.col("ra_2025").alias("ra"), F.col("id_aluno").alias("id_2025"))

aluno_ano = (df.join(cw.withColumn("ano_pede", F.lit(2025)), on=["ano_pede", "ra"], how="left")
    .withColumn("id_aluno", F.when(F.col("ano_pede") == 2025, F.col("id_2025")).otherwise(F.col("ra")))
    .withColumnRenamed("ra", "ra_planilha")
    .withColumnRenamed("fase_raw", "fase_planilha")
    .withColumnRenamed("turma_raw", "turma")
    .select(*[c for c in COL_ALUNO_ANO.keys()])
    .orderBy("ano_pede", "id_aluno"))

salvar_tabela(aluno_ano, SCHEMA_SILVER, "aluno_ano", DESCRICOES_TABELAS["silver.aluno_ano"], COL_ALUNO_ANO)

# COMMAND ----------

# ---------------------------------------------------------------------------
# 6. Histórico de Pedra/INDE (inclui 2020 e 2021, que só existem como colunas históricas)
# ---------------------------------------------------------------------------
ids = spark.table(tabela(SCHEMA_SILVER, "aluno_ano")).select("ano_pede", F.col("ra_planilha").alias("ra"), "id_aluno")

def pedra_padrao(c):
    return (F.when(F.lower(F.trim(c)).isin("agata", "ágata"), "Ágata")
             .when(F.lower(F.trim(c)) == "quartzo", "Quartzo")
             .when(F.lower(F.trim(c)) == "ametista", "Ametista")
             .when(F.lower(F.trim(c)).isin("topazio", "topázio"), "Topázio"))

partes = []
for ano in ANOS_PEDE:
    b = spark.table(tabela(SCHEMA_BRONZE, f"pede_{ano}"))
    for ref in range(2020, ano + 1):
        aa = str(ref)[2:]
        col_pedra = next((c for c in (f"pedra_{ref}", f"pedra_{aa}") if c in b.columns
                          and b.filter(F.col(c).isNotNull()).limit(1).count() > 0), None)
        col_inde = next((c for c in (f"inde_{ref}", f"inde_{aa}") if c in b.columns
                         and b.filter(F.col(c).isNotNull()).limit(1).count() > 0), None)
        if not col_pedra and not col_inde:
            continue
        partes.append(b.select(
            F.lit(ano).alias("ano_pede"), F.col("ra"), F.lit(ref).alias("ano_referencia"),
            (pedra_padrao(F.col(col_pedra)) if col_pedra else F.lit(None).cast("string")).alias("pedra"),
            (F.expr(f"try_cast({col_inde} as double)") if col_inde else F.lit(None).cast("double")).alias("inde"),
            F.lit(f"PEDE{ano}").alias("aba_origem")))

hist = (reduce(lambda a, b: a.unionByName(b), partes)
        .filter(F.col("pedra").isNotNull() | F.col("inde").isNotNull())
        .join(ids, ["ano_pede", "ra"], "inner"))
w = Window.partitionBy("id_aluno", "ano_referencia").orderBy(
    F.when(F.col("ano_pede") == F.col("ano_referencia"), 0).otherwise(1), F.col("ano_pede").desc())
historico = (hist.withColumn("rk", F.row_number().over(w)).filter("rk = 1")
                 .select("id_aluno", "ano_referencia", "pedra", "inde", "aba_origem")
                 .orderBy("id_aluno", "ano_referencia"))
salvar_tabela(historico, SCHEMA_SILVER, "historico_pedra", DESCRICOES_TABELAS["silver.historico_pedra"], COL_HISTORICO)

# COMMAND ----------

# ---------------------------------------------------------------------------
# 7. Recomendações dos avaliadores (formato longo; só 2022 tem conteúdo)
# ---------------------------------------------------------------------------
recs = []
for ano in ANOS_PEDE:
    b = spark.table(tabela(SCHEMA_BRONZE, f"pede_{ano}"))
    for i in range(1, 5):
        if f"rec_av{i}" in b.columns:
            av = F.col(f"avaliador{i}") if (ano < 2025 and f"avaliador{i}" in b.columns) else F.lit(None).cast("string")
            recs.append(b.select(F.lit(ano).alias("ano_pede"), "ra", F.lit(i).alias("avaliacao_seq"),
                                 av.alias("avaliador"), F.trim(F.col(f"rec_av{i}")).alias("recomendacao")))
rec = (reduce(lambda a, b: a.unionByName(b), recs)
       .filter(F.col("recomendacao").isNotNull())
       .join(ids, ["ano_pede", "ra"], "inner")
       .select("id_aluno", "ano_pede", "avaliacao_seq", "avaliador", "recomendacao"))
salvar_tabela(rec, SCHEMA_SILVER, "recomendacao_avaliador",
              DESCRICOES_TABELAS["silver.recomendacao_avaliador"], COL_RECOMENDACAO)
