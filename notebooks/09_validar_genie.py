# Databricks notebook source
# MAGIC %md
# MAGIC # 09 - Valida o Genie contra SQL de referência
# MAGIC
# MAGIC Faz ao Genie as 8 perguntas de teste de `_genie_config` e compara cada resposta com o SQL de referência.
# MAGIC
# MAGIC | Tipo | Critério |
# MAGIC |---|---|
# MAGIC | Numérica (T1 a T6) | Todos os valores de referência aparecem no resultado do SQL gerado pelo Genie (tolerância: 0,06; aceita 0,58 no lugar de 58%) |
# MAGIC | Limite (T7 e T8) | O certo é reconhecer que os dados não permitem a resposta. **Exige leitura humana do texto** |
# MAGIC
# MAGIC As perguntas de teste **não** estão entre os exemplos dados ao Genie, para medir entendimento e não memorização.
# MAGIC Cada execução vira uma nova **rodada** em `passos_gold.genie_validacao`: ajustou uma instrução, rode de novo e compare.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

# MAGIC %run ./_genie_config

# COMMAND ----------

# MAGIC %run ./_publicacao

# COMMAND ----------

# MAGIC %run ./_comparacao

# COMMAND ----------

GOLD = schema_qualificado(SCHEMA_GOLD)
VALIDACAO = tabela(SCHEMA_GOLD, "genie_validacao")
space_id = ler_artefato("genie")
assert space_id, "Rode antes o notebook 07_configurar_genie."


def perguntar(texto, espera_max=300):
    """Envia a pergunta e devolve (status, sql gerado, texto da resposta)."""
    base = f"/api/2.0/genie/spaces/{space_id}"
    for tentativa in range(4):
        try:
            r = api("POST", f"{base}/start-conversation", {"content": texto})
            break
        except Exception as erro:                       # limite de perguntas por minuto
            if tentativa == 3 or not any(t in str(erro).lower() for t in ("429", "rate", "limit", "too many", "exhausted")):
                raise
            time.sleep(30)
    caminho = f"{base}/conversations/{r['conversation_id']}/messages/{r['message_id']}"
    inicio = time.time()
    while True:
        m = api("GET", caminho)
        if m.get("status") in ("COMPLETED", "FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"):
            break
        if time.time() - inicio > espera_max:
            return "TEMPO ESGOTADO", None, ""
        time.sleep(3)
    sqls, textos = [], []
    for a in m.get("attachments") or []:
        if a.get("query"):
            sqls.append(a["query"].get("query"))
            textos.append(a["query"].get("description") or "")
        if a.get("text"):
            textos.append(a["text"].get("content") or "")
    return m["status"], (sqls[-1] if sqls else None), "\n".join(t for t in textos if t)


def executar_consulta(sql):
    sql = sql.strip().rstrip(";")
    assert sql.lower().startswith(("select", "with")), "Só consultas de leitura são executadas."
    return [r.asDict() for r in spark.sql(sql).collect()]

# COMMAND ----------

anterior = spark.sql(f"SELECT MAX(rodada) FROM {VALIDACAO}").collect()[0][0] if spark.catalog.tableExists(VALIDACAO) else 0
rodada, momento, linhas = (anterior or 0) + 1, agora_utc(), []

for t in GENIE_TESTES:
    referencia = executar_consulta(t["sql"].replace("{G}", GOLD))
    erro, sql_genie, resposta, resultado = None, None, "", []
    try:
        status, sql_genie, resposta = perguntar(t["pergunta"])
        if status != "COMPLETED":
            erro = f"Genie terminou com status {status}"
        elif sql_genie:
            resultado = executar_consulta(sql_genie)
    except Exception as e:
        erro = str(e)[:500]
    veredito, detalhe = avaliar(t, referencia, resultado, sql_genie, erro)
    linhas.append((rodada, momento, t["id"], t["tema"], t["tipo"], t["pergunta"], t["sql"].replace("{G}", GOLD).strip(),
                   json.dumps(referencia, ensure_ascii=False, default=str), sql_genie,
                   json.dumps(resultado[:50], ensure_ascii=False, default=str), resposta, veredito, detalhe))
    print(f"{t['id']} {veredito:<16} {t['pergunta']}\n   {detalhe}")

df = spark.createDataFrame(linhas, "rodada INT, executado_em TIMESTAMP, teste STRING, tema STRING, tipo STRING, pergunta STRING, "
                                   "sql_referencia STRING, resultado_referencia STRING, sql_genie STRING, resultado_genie STRING, "
                                   "resposta_genie STRING, veredito STRING, detalhe STRING")
df.write.mode("append").saveAsTable(VALIDACAO)
display(spark.sql(f"SELECT rodada, teste, veredito, pergunta, detalhe, resultado_referencia, resultado_genie, resposta_genie "
                  f"FROM {VALIDACAO} ORDER BY rodada DESC, teste"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exporta o registro para o repositório
# MAGIC Gera `docs/evidencias/validacao_genie_rodada_N.md`. Complete nele a coluna de análise, sobretudo em T7, T8 e nas divergências.

# COMMAND ----------

destino = f"../docs/evidencias/validacao_genie_rodada_{rodada}.md"
try:
    with open(destino, "w", encoding="utf-8") as f:
        f.write(relatorio(rodada, momento, linhas))
    print(f"[ok] {destino}")
except OSError as erro:
    print(f"[!] Não consegui gravar o arquivo ({erro}). O registro completo está em {VALIDACAO}.")
