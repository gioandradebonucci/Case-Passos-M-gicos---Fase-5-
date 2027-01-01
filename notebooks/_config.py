# Databricks notebook source
# MAGIC %md
# MAGIC # Configuração compartilhada
# MAGIC
# MAGIC Incluído nos outros notebooks com `%run ./_config`. Centraliza nomes de catálogo/schemas,
# MAGIC caminho do arquivo de origem e as funções utilitárias de escrita.
# MAGIC
# MAGIC **Ajuste aqui (ou pelos widgets) se o seu workspace usar outro catálogo.**
# MAGIC No Databricks Free Edition o catálogo padrão se chama `workspace`.

# COMMAND ----------

import os
from datetime import datetime, timezone

IS_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ

# ---- Parâmetros (widgets no Databricks; variáveis de ambiente na execução local) ----
_PADROES = {
    "catalogo": "workspace",
    "arquivo": "BASE DE DADOS PEDE - DATATHON.xlsx",
}

def _param(nome):
    if IS_DATABRICKS:
        try:
            dbutils.widgets.text(nome, _PADROES[nome])  # noqa: F821  (dbutils existe no Databricks)
            return dbutils.widgets.get(nome)            # noqa: F821
        except Exception:
            return _PADROES[nome]
    return os.environ.get(f"PASSOS_{nome.upper()}", "" if nome == "catalogo" else _PADROES[nome])

CATALOGO = _param("catalogo")          # localmente fica vazio -> usa o catálogo padrão do Spark
ARQUIVO_ORIGEM = _param("arquivo")

SCHEMA_RAW = "passos_raw"              # schema que guarda o Volume com o arquivo bruto
SCHEMA_BRONZE = "passos_bronze"
SCHEMA_SILVER = "passos_silver"
SCHEMA_GOLD = "passos_gold"
VOLUME = "arquivos"

ANOS_PEDE = [2022, 2023, 2024, 2025]
ABA_POR_ANO = {ano: f"PEDE{ano}" for ano in ANOS_PEDE}

if IS_DATABRICKS:
    CAMINHO_ARQUIVO = f"/Volumes/{CATALOGO}/{SCHEMA_RAW}/{VOLUME}/{ARQUIVO_ORIGEM}"
else:
    CAMINHO_ARQUIVO = os.environ.get("PASSOS_XLSX", ARQUIVO_ORIGEM)

FORMATO_TABELA = "delta" if IS_DATABRICKS else "parquet"


def tabela(schema: str, nome: str) -> str:
    """Nome totalmente qualificado de uma tabela (catalogo.schema.tabela)."""
    return f"{CATALOGO}.{schema}.{nome}" if CATALOGO else f"{schema}.{nome}"


def schema_qualificado(schema: str) -> str:
    return f"{CATALOGO}.{schema}" if CATALOGO else schema


def _sql_str(texto: str) -> str:
    return (texto or "").replace("\\", "\\\\").replace("'", "\\'")


def salvar_tabela(df, schema: str, nome: str, descricao: str = None, colunas: dict = None):
    """Grava (overwrite) uma tabela gerenciada e registra comentários de tabela e de colunas.

    Os comentários são lidos pelo Genie e pelo Catalog Explorer: são parte do contexto semântico.
    """
    from pyspark.sql import functions as F  # noqa: F401

    colunas = colunas or {}
    for c in df.columns:
        if c in colunas:
            df = df.withMetadata(c, {"comment": colunas[c]})

    nome_completo = tabela(schema, nome)
    (df.write.format(FORMATO_TABELA)
       .mode("overwrite")
       .option("overwriteSchema", "true")
       .saveAsTable(nome_completo))

    if descricao:
        if IS_DATABRICKS:
            spark.sql(f"COMMENT ON TABLE {nome_completo} IS '{_sql_str(descricao)}'")  # noqa: F821
        else:
            spark.sql(f"ALTER TABLE {nome_completo} SET TBLPROPERTIES ('comment' = '{_sql_str(descricao)}')")  # noqa: F821
    if IS_DATABRICKS:
        for c, txt in colunas.items():
            if c in df.columns:
                spark.sql(f"ALTER TABLE {nome_completo} ALTER COLUMN `{c}` COMMENT '{_sql_str(txt)}'")  # noqa: F821
    n = spark.table(nome_completo).count()  # noqa: F821
    print(f"[ok] {nome_completo}: {n} linhas")
    return n


def criar_view(nome_view: str, sql_select: str, descricao: str = None):
    """Cria/recria uma view no schema gold."""
    nome_completo = tabela(SCHEMA_GOLD, nome_view)
    if IS_DATABRICKS and descricao:
        spark.sql(f"CREATE OR REPLACE VIEW {nome_completo} COMMENT '{_sql_str(descricao)}' AS {sql_select}")  # noqa: F821
    else:
        spark.sql(f"CREATE OR REPLACE VIEW {nome_completo} AS {sql_select}")  # noqa: F821
    print(f"[ok] view {nome_completo}")


def agora_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


print(f"Catálogo: {CATALOGO or '(padrão)'} | Arquivo: {CAMINHO_ARQUIVO} | Formato: {FORMATO_TABELA}")
