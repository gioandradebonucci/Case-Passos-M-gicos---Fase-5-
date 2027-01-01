# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Bronze: ingestão da base PEDE
# MAGIC
# MAGIC Lê as 4 abas (`PEDE2022` a `PEDE2025`) da planilha oficial do Datathon e grava uma tabela
# MAGIC bronze por ano, **sem nenhuma regra de negócio**:
# MAGIC
# MAGIC * todos os valores são gravados como texto (preserva valores como `INCLUIR` e formatos mistos de data);
# MAGIC * nomes de colunas são normalizados (minúsculas, sem acento/espaço), e o de-para fica em `mapa_colunas`;
# MAGIC * cada linha recebe metadados de rastreabilidade: arquivo, aba, linha do Excel e data da ingestão.
# MAGIC
# MAGIC Fonte: repositório FIAP `Pos_Tech_DTAT/Fase 5/Datathon/BASE DE DADOS PEDE - DATATHON.xlsx`.

# COMMAND ----------

# MAGIC %pip install openpyxl==3.1.5 --quiet

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

import math
import re
import unicodedata
from datetime import date, datetime

import pandas as pd
from pyspark.sql import types as T


def normalizar_coluna(nome: str) -> str:
    """'Instituição de ensino' -> 'instituicao_de_ensino'; 'Nº Av' -> 'no_av'."""
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s).strip("_").lower()
    return s or "coluna"


def para_texto(v):
    """Converte qualquer valor de célula para texto, preservando o conteúdo original."""
    if v is None or v is pd.NaT:
        return None
    if isinstance(v, float):
        if math.isnan(v):
            return None
        return str(int(v)) if v.is_integer() else repr(v)
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    s = str(v).strip()
    return s if s != "" else None


abas = pd.read_excel(CAMINHO_ARQUIVO, sheet_name=None, dtype=object)
print({k: v.shape for k, v in abas.items()})
faltando = [a for a in ABA_POR_ANO.values() if a not in abas]
assert not faltando, f"Abas esperadas não encontradas: {faltando}"

# COMMAND ----------

ingestao_ts = agora_utc()
nome_arquivo = os.path.basename(CAMINHO_ARQUIVO)
mapa = []

for ano, aba in ABA_POR_ANO.items():
    pdf = abas[aba]
    novos, vistos = [], {}
    for c in pdf.columns:
        n = normalizar_coluna(c)
        if n in vistos:                      # evita colisão após normalização
            vistos[n] += 1
            n = f"{n}_{vistos[n]}"
        else:
            vistos[n] = 0
        novos.append(n)
        mapa.append((ano, aba, str(c), n))

    linhas = []
    for i, registro in enumerate(pdf.itertuples(index=False), start=2):   # linha 1 = cabeçalho
        linhas.append(tuple(para_texto(v) for v in registro) + (nome_arquivo, aba, i, ingestao_ts))

    schema = T.StructType(
        [T.StructField(c, T.StringType(), True) for c in novos]
        + [T.StructField("_arquivo_origem", T.StringType(), False),
           T.StructField("_aba_origem", T.StringType(), False),
           T.StructField("_linha_excel", T.IntegerType(), False),
           T.StructField("_ingestao_ts", T.TimestampType(), False)]
    )
    df = spark.createDataFrame(linhas, schema)
    salvar_tabela(df, SCHEMA_BRONZE, f"pede_{ano}",
                  descricao=f"Bronze: aba {aba} da base PEDE, todos os valores como texto, sem tratamento.")

df_mapa = spark.createDataFrame(mapa, "ano_pede INT, aba STRING, coluna_original STRING, coluna_bronze STRING")
salvar_tabela(df_mapa, SCHEMA_BRONZE, "mapa_colunas",
              descricao="De-para entre o nome original das colunas da planilha e o nome normalizado na bronze.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conferência: linhas por aba (origem x bronze)

# COMMAND ----------

for ano, aba in ABA_POR_ANO.items():
    n_bronze = spark.table(tabela(SCHEMA_BRONZE, f"pede_{ano}")).count()
    n_excel = len(abas[aba])
    status = "ok" if n_bronze == n_excel else "DIVERGENTE"
    print(f"{aba}: excel={n_excel} bronze={n_bronze} [{status}]")
    assert n_bronze == n_excel
