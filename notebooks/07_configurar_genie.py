# Databricks notebook source
# MAGIC %md
# MAGIC # 07 - Cria (ou atualiza) o Genie
# MAGIC
# MAGIC Publica no workspace o espaço definido em `_genie_config`: contexto de negócio, métricas, exemplos de SQL,
# MAGIC perguntas sugeridas e benchmarks. Pode ser rodado várias vezes: se o espaço já existe, ele é atualizado.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

# MAGIC %run ./_genie_config

# COMMAND ----------

# MAGIC %run ./_publicacao

# COMMAND ----------

GOLD = schema_qualificado(SCHEMA_GOLD)


def publicar_genie(com_metricas=True):
    corpo = {"title": GENIE_TITULO, "description": GENIE_DESCRICAO, "warehouse_id": warehouse_id(),
             "serialized_space": json.dumps(montar_espaco_genie(GOLD, com_metricas), ensure_ascii=False)}
    existente = ler_artefato("genie")
    if existente:
        try:
            api("PATCH", f"/api/2.0/genie/spaces/{existente}", corpo)
            return existente
        except Exception as erro:
            if not nao_encontrado(erro):
                raise
            print("O espaço anterior foi apagado; criando um novo.")
    return api("POST", "/api/2.0/genie/spaces", corpo)["space_id"]


try:
    space_id = publicar_genie()
except Exception as erro:
    # Métricas reutilizáveis são um recurso recente. Sem elas, as definições continuam nas instruções de texto.
    print(f"[!] A API recusou a configuração completa: {erro}\nTentando sem o bloco de métricas reutilizáveis...")
    space_id = publicar_genie(com_metricas=False)

url = f"{host()}/genie/rooms/{space_id}"
salvar_artefato("genie", space_id, url)
print(f"[ok] Genie pronto: {url}")
