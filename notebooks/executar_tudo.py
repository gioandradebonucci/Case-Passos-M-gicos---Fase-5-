# Databricks notebook source
# MAGIC %md
# MAGIC # Executar tudo
# MAGIC
# MAGIC Clique em **Run all**. Este notebook roda o projeto inteiro, na ordem, e mostra no fim os links do dashboard e do Genie.
# MAGIC
# MAGIC Se a etapa 00 avisar que não conseguiu baixar a planilha, suba o arquivo no Volume indicado e rode de novo.

# COMMAND ----------

ETAPAS = ["00_setup", "01_bronze_ingestao", "02_silver_padronizacao", "03_gold_camada_analitica", "04_qualidade_dados",
          "05_analises_negocio", "06_avaliacao_regra_risco", "07_configurar_genie", "08_publicar_dashboard", "09_validar_genie"]

for etapa in ETAPAS:
    print(f"> {etapa} ...", end=" ", flush=True)
    dbutils.notebook.run(f"./{etapa}", 3600)
    print("ok")

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

display(spark.table(tabela(SCHEMA_GOLD, "artefatos")))
display(spark.sql(f"SELECT teste, veredito, pergunta, detalhe FROM {tabela(SCHEMA_GOLD, 'genie_validacao')} "
                  f"QUALIFY rodada = MAX(rodada) OVER () ORDER BY teste"))
