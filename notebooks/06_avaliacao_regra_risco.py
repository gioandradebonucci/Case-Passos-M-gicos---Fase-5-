# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - A regra de prioridade funciona? Comparação com um modelo preditivo
# MAGIC
# MAGIC **Pergunta (Q9):** vale a pena usar um modelo no lugar da regra de 4 sinais?
# MAGIC
# MAGIC * **Alvo:** desfecho desfavorável no ano seguinte (saiu da base ou ficou em Quartzo), Anos Iniciais e Finais.
# MAGIC * **Validação temporal:** treina só com anos anteriores ao ano avaliado. Nunca usa o futuro para prever o passado.
# MAGIC * **AUC:** probabilidade de um aluno com desfecho ruim receber risco maior que um sem. 0,5 = acaso; 1 = perfeito.
# MAGIC * **Cautela:** os limites da regra (IEG 8, IDA 5, IPV 6,5) foram escolhidos olhando esta mesma base, então o
# MAGIC   desempenho dela pode estar um pouco otimista. O teste definitivo é aplicar em 2025 e conferir em 2026.

# COMMAND ----------

# MAGIC %pip install scikit-learn --quiet

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

VARIAVEIS = ["ida", "ieg", "iaa", "ips", "ipv", "defasagem_regua_2024", "idade", "anos_no_programa"]
base = spark.sql(f"""
    SELECT ano_pede, {', '.join(VARIAVEIS)}, inde, n_sinais_risco, CAST(desfecho_desfavoravel AS INT) AS alvo
    FROM {tabela(SCHEMA_GOLD, 'fato_aluno_ano')}
    WHERE desfecho_desfavoravel IS NOT NULL AND n_sinais_risco IS NOT NULL
    ORDER BY ano_pede, id_aluno""").toPandas()
base[VARIAVEIS + ["inde"]] = base[VARIAVEIS + ["inde"]].astype(float)

linhas = []
for ano_teste in (2023, 2024):
    treino, teste = base[base.ano_pede < ano_teste], base[base.ano_pede == ano_teste]
    modelo = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=1000))
    modelo.fit(treino[VARIAVEIS], treino["alvo"])
    escores = {
        "Regra de 4 sinais": teste["n_sinais_risco"].to_numpy(float),
        "INDE baixo (sozinho)": -teste["inde"].to_numpy(),
        "Regressão logística": modelo.predict_proba(teste[VARIAVEIS])[:, 1],
    }
    # mesma capacidade de atendimento para todos: o número de alunos que a regra marca como Alta
    vagas = int((teste["n_sinais_risco"] >= 3).sum())
    for metodo, s in escores.items():
        ordem = np.argsort(-s, kind="stable")[:vagas]
        acertos = int(teste["alvo"].to_numpy()[ordem].sum())
        linhas.append((ano_teste, metodo, len(teste), round(float(teste["alvo"].mean() * 100), 1),
                       round(float(roc_auc_score(teste["alvo"], s)), 3), vagas,
                       round(100 * acertos / vagas, 1), round(100 * acertos / int(teste["alvo"].sum()), 1)))

df_aval = spark.createDataFrame(linhas, "ano_base INT, metodo STRING, alunos INT, pct_desfecho_medio DOUBLE, auc DOUBLE, "
                                        "alunos_priorizados INT, pct_acerto_entre_priorizados DOUBLE, pct_casos_capturados DOUBLE")
salvar_tabela(df_aval, SCHEMA_GOLD, "avaliacao_risco",
              "Comparação entre a regra de prioridade, o INDE e uma regressão logística, com validação temporal.",
              {"auc": "0,5 = acaso; 1 = perfeito.", "alunos_priorizados": "Alunos que cabem na lista (Alta pela regra).",
               "pct_acerto_entre_priorizados": "Dos priorizados, % com desfecho desfavorável no ano seguinte.",
               "pct_casos_capturados": "Dos desfechos desfavoráveis, % que estava na lista."})
display(spark.table(tabela(SCHEMA_GOLD, "avaliacao_risco")).orderBy("ano_base", "metodo"))

if os.environ.get("PASSOS_EVIDENCIAS"):
    df_aval.toPandas().to_csv(os.environ["PASSOS_EVIDENCIAS"] + "/q9_avaliacao_risco.csv", index=False)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Decisão
# MAGIC **Ficamos com a regra de 4 sinais.** No teste de 2024, com a mesma lista de 185 alunos, a regra acerta 78,4% e a regressão logística 80,5%.
# MAGIC A diferença é de quatro alunos. O modelo ordena um pouco melhor (AUC 0,802 contra 0,771), mas a regra mostra **por que** o aluno está na lista e **por onde começar**.
# MAGIC Os dois métodos capturam perto de 40% dos casos: a lista orienta prioridade e não substitui o olhar da equipe.
# MAGIC
# MAGIC **Quando rever:** com os dados de 2026, repetir este notebook. Se o modelo abrir vantagem, vale trocar.
