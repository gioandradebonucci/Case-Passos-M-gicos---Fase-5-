# Databricks notebook source
# MAGIC %md
# MAGIC # Funções de publicação
# MAGIC Acesso à API do workspace e registro dos links criados (`passos_gold.artefatos`). Só funciona no Databricks.

# COMMAND ----------

import json
import time

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
ARTEFATOS = tabela(SCHEMA_GOLD, "artefatos")
spark.sql(f"CREATE TABLE IF NOT EXISTS {ARTEFATOS} (nome STRING, id STRING, url STRING) "
          "COMMENT 'Links do dashboard e do Genie publicados por este projeto.'")


def api(metodo, caminho, corpo=None):
    return w.api_client.do(metodo, caminho, body=corpo)


def nao_encontrado(erro):
    return any(t in str(erro).lower() for t in ("not found", "does not exist", "not_found", "trashed"))


def host():
    return w.config.host.rstrip("/")


def warehouse_id():
    """Primeiro SQL warehouse disponível (o Free Edition tem um)."""
    lista = list(w.warehouses.list())
    assert lista, "Nenhum SQL warehouse encontrado. Crie um em SQL Warehouses e rode de novo."
    return lista[0].id


def ler_artefato(nome):
    linha = spark.sql(f"SELECT id FROM {ARTEFATOS} WHERE nome = '{nome}'").collect()
    return linha[0]["id"] if linha else None


def salvar_artefato(nome, id_, url):
    spark.sql(f"DELETE FROM {ARTEFATOS} WHERE nome = '{nome}'")
    spark.sql(f"INSERT INTO {ARTEFATOS} VALUES ('{nome}', '{id_}', '{url}')")
