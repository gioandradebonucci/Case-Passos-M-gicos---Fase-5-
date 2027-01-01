# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Setup do ambiente
# MAGIC
# MAGIC Cria os schemas da arquitetura medalhão e o Volume que recebe o arquivo bruto.
# MAGIC
# MAGIC | Schema | Papel |
# MAGIC |---|---|
# MAGIC | `passos_raw` | Volume `arquivos` com a planilha original, sem alteração |
# MAGIC | `passos_bronze` | Cópia fiel de cada aba, tudo como texto, com metadados de origem |
# MAGIC | `passos_silver` | Dados padronizados e integrados (uma linha por aluno e ano) |
# MAGIC | `passos_gold` | Camada analítica: fatos, dimensões, views e checagens de qualidade (usada pelo Dashboard e pelo Genie) |
# MAGIC
# MAGIC A planilha é baixada do repositório público da FIAP. Se a rede do workspace bloquear o download, o notebook avisa e basta
# MAGIC subir o arquivo em *Catalog > workspace > passos_raw > arquivos > Upload to this volume*.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

for s, desc in [
    (SCHEMA_RAW, "Arquivos brutos do Datathon Passos Mágicos"),
    (SCHEMA_BRONZE, "Camada bronze: abas da base PEDE como texto"),
    (SCHEMA_SILVER, "Camada silver: dados padronizados e integrados"),
    (SCHEMA_GOLD, "Camada gold: tabelas analíticas para Dashboard e Genie"),
]:
    if IS_DATABRICKS:
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {schema_qualificado(s)} COMMENT '{_sql_str(desc)}'")
    else:
        spark.sql(f"CREATE DATABASE IF NOT EXISTS {schema_qualificado(s)}")
    print(f"[ok] schema {schema_qualificado(s)}")

if IS_DATABRICKS:
    spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOGO}.{SCHEMA_RAW}.{VOLUME} COMMENT 'Planilha original da base PEDE'")
    print(f"[ok] volume /Volumes/{CATALOGO}/{SCHEMA_RAW}/{VOLUME}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Base de dados

# COMMAND ----------

import shutil
import urllib.request

URL_BASE = ("https://raw.githubusercontent.com/FIAP/Pos_Tech_DTAT/main/Fase%205/Datathon/"
            "BASE%20DE%20DADOS%20PEDE%20-%20DATATHON.xlsx")

if not os.path.exists(CAMINHO_ARQUIVO) and IS_DATABRICKS:
    try:
        with urllib.request.urlopen(URL_BASE, timeout=60) as origem, open("/tmp/base_pede.xlsx", "wb") as destino:
            shutil.copyfileobj(origem, destino)
        shutil.copyfile("/tmp/base_pede.xlsx", CAMINHO_ARQUIVO)
    except Exception as erro:
        print(f"[!] Download automático não funcionou: {erro}")

if os.path.exists(CAMINHO_ARQUIVO):
    print(f"[ok] base encontrada: {CAMINHO_ARQUIVO} ({os.path.getsize(CAMINHO_ARQUIVO):,} bytes)")
else:
    raise FileNotFoundError(f"Suba 'BASE DE DADOS PEDE - DATATHON.xlsx' em {CAMINHO_ARQUIVO} e rode de novo.")
