# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Qualidade de dados
# MAGIC
# MAGIC Checagens automáticas sobre bronze, silver e gold. O resultado fica em
# MAGIC `passos_gold.dq_resultados` (evidência das validações de qualidade exigida no entregável 2).
# MAGIC
# MAGIC * **crítica**: se falhar, o notebook termina com erro (a camada gold não deve ser usada);
# MAGIC * **alerta**: a regra de negócio não é seguida em 100% das linhas; o valor fica registrado e documentado;
# MAGIC * **informativa**: números de contexto (nulos, cobertura) para a documentação das limitações.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

from pyspark.sql import functions as F

FATO = tabela(SCHEMA_GOLD, "fato_aluno_ano")
SILVER = tabela(SCHEMA_SILVER, "aluno_ano")
CW = tabela(SCHEMA_SILVER, "crosswalk_ra_2025")
TRANS = tabela(SCHEMA_GOLD, "fato_transicao_anual")

resultados = []


def valor(sql):
    return spark.sql(sql).collect()[0][0]


def check(cid, severidade, descricao, tabela_alvo, observado, ok, criterio):
    status = "OK" if ok else ("FALHA" if severidade == "critica" else "ALERTA")
    if severidade == "informativa":
        status = "INFO"
    resultados.append((cid, severidade, descricao, tabela_alvo, str(observado), criterio, status))
    print(f"[{status:6}] {cid} {descricao}: {observado}  ({criterio})")


# --- 1. Completude da carga -------------------------------------------------
for ano in ANOS_PEDE:
    n_b = valor(f"SELECT COUNT(*) FROM {tabela(SCHEMA_BRONZE, f'pede_{ano}')}")
    n_s = valor(f"SELECT COUNT(*) FROM {SILVER} WHERE ano_pede = {ano}")
    n_g = valor(f"SELECT COUNT(*) FROM {FATO} WHERE ano_pede = {ano}")
    check(f"C01_{ano}", "critica", f"Linhas {ano}: bronze = silver = gold", "bronze/silver/gold",
          f"{n_b}/{n_s}/{n_g}", n_b == n_s == n_g, "contagens iguais")

# --- 2. Unicidade ------------------------------------------------------------
dup = valor(f"SELECT COUNT(*) FROM (SELECT id_aluno, ano_pede FROM {FATO} GROUP BY 1, 2 HAVING COUNT(*) > 1)")
check("C02", "critica", "id_aluno único por ano", FATO, dup, dup == 0, "0 duplicados")
dup_cw = valor(f"SELECT COUNT(*) FROM (SELECT id_aluno FROM {CW} GROUP BY 1 HAVING COUNT(*) > 1)")
check("C03", "critica", "Crosswalk 2025 sem id repetido", CW, dup_cw, dup_cw == 0, "0 duplicados")

# --- 3. Harmonização de fases -----------------------------------------------
sem_fase = valor(f"SELECT COUNT(*) FROM {FATO} WHERE fase_num IS NULL OR segmento IS NULL")
check("C04", "critica", "Fase reconhecida e segmento atribuído", FATO, sem_fase, sem_fase == 0, "0 linhas sem fase/segmento")

# --- 4. Domínios -------------------------------------------------------------
fora = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE
    EXISTS(array(inde, ida, ieg, iaa, ips, ipp, ipv, itp, oe), x -> x < 0 OR x > 10.05)""")
check("C05", "critica", "Indicadores dentro de 0 a 10 (tolerância de 0,05 acima de 10)", FATO, fora, fora == 0,
      "0 valores fora da escala")
tratados = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE iaa = 0 OR iaa > 10 OR ipv > 10
    OR (iaa_sem_resposta AND (iaa IS NOT NULL OR iaa_original <> 0)) OR (iaa IS NULL AND iaa_original > 0)""")
tratados += abs(valor(f"SELECT COUNT(ipv) FROM {FATO} WHERE ano_pede = 2023")
                - valor(f"SELECT COUNT(try_cast(ipv AS DOUBLE)) FROM {tabela(SCHEMA_BRONZE, 'pede_2023')}"))
check("C18", "critica", "IAA = 0 virou nulo com o original guardado; IAA e IPV limitados a 10", FATO, tratados, tratados == 0, "0 exceções")
acima10 = spark.sql(f"""SELECT SUM(CASE WHEN iaa_original > 10 THEN 1 ELSE 0 END) iaa,
       (SELECT COUNT(*) FROM {tabela(SCHEMA_BRONZE, 'pede_2023')} WHERE try_cast(ipv AS DOUBLE) > 10) ipv
       FROM {FATO} WHERE ano_pede = 2024""").collect()[0]
check("I00", "informativa", "Notas acima de 10 na origem, por arredondamento, limitadas a 10", FATO,
      f"IAA 2024: {acima10['iaa']}; IPV 2023: {acima10['ipv']}", True, "efeito nas médias menor que 0,001")
ian_dom = valor(f"SELECT COUNT(*) FROM {FATO} WHERE ian IS NOT NULL AND ian NOT IN (2.5, 5, 10)")
check("C06", "critica", "IAN só assume 2,5 / 5 / 10", FATO, ian_dom, ian_dom == 0, "0 valores fora do domínio")
gen = valor(f"SELECT COUNT(*) FROM {FATO} WHERE genero IS NULL")
check("C07", "critica", "Gênero padronizado", FATO, gen, gen == 0, "0 nulos")

# --- 5. Regras de negócio ----------------------------------------------------
ian_regra = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE ian <> CASE
    WHEN defasagem >= 0 THEN 10 WHEN defasagem >= -2 THEN 5 ELSE 2.5 END""")
check("C08", "alerta", "IAN coerente com a defasagem (10 / 5 / 2,5)", FATO, ian_regra, ian_regra == 0, "0 divergências")
inde_div = valor(f"""SELECT COUNT(*) FROM {FATO}
    WHERE inde_recalculado IS NOT NULL AND ABS(inde - inde_recalculado) > 0.02""")
inde_base = valor(f"SELECT COUNT(*) FROM {FATO} WHERE inde_recalculado IS NOT NULL")
inde_max = valor(f"SELECT ROUND(MAX(ABS(inde - inde_recalculado)), 4) FROM {FATO}")
check("C09", "alerta", "INDE recalculado pelos pesos oficiais = INDE da planilha (tolerância 0,02)", FATO,
      f"{inde_div} de {inde_base}; maior diferença {inde_max}", inde_div == 0, "0 divergências")
pedra_div = valor(f"SELECT COUNT(*) FROM {FATO} WHERE pedra IS NOT NULL AND pedra <> pedra_pela_regra")
pedra_base = valor(f"SELECT COUNT(*) FROM {FATO} WHERE pedra IS NOT NULL")
check("C10", "alerta", "Pedra da planilha = Pedra pelos cortes 6/7/8 do INDE", FATO,
      f"{pedra_div} de {pedra_base}", pedra_div <= 0.01 * pedra_base, "<= 1% de divergência")
cm = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE ano_pede = 2025 AND casa_magica
    AND (itp IS NULL OR oe IS NULL OR ipp IS NOT NULL OR ipv IS NOT NULL)""")
check("C11", "critica", "Casa Mágica 2025: ITP/OE separados de IPP/IPV", FATO, cm, cm == 0, "0 linhas inconsistentes")

regua = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE ano_pede < 2025 AND defasagem IS NOT NULL
    AND NOT defasagem_regua_2024 <=> defasagem""")
check("C15", "critica", "Régua 2024 = defasagem oficial em 2022-2024", FATO, regua, regua == 0, "0 divergências")
sem_regua = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE em_escopo_indicadores AND defasagem_regua_2024 IS NULL""")
check("C16", "critica", "Régua 2024 calculada para todos os alunos em escopo", FATO, sem_regua, sem_regua == 0, "0 nulos")
prio = valor(f"""SELECT COUNT(*) FROM {FATO} WHERE em_escopo_indicadores AND prioridade IS NULL
    AND NOT (ano_pede = 2025 AND casa_magica)""")
check("C17", "alerta", "Prioridade atribuída a todos em escopo (exceto Casa Mágica 2025, sem IPV)", FATO, prio, prio == 0, "0 sem prioridade")

# --- 6. Vínculo de alunos entre anos -----------------------------------------
st = {r["status_vinculo"]: r["n"] for r in spark.sql(f"SELECT status_vinculo, COUNT(*) n FROM {CW} GROUP BY 1").collect()}
com_hist = st.get("vinculado", 0) + st.get("nao_encontrado/ambiguo", 0)
taxa = st.get("vinculado", 0) / com_hist if com_hist else 0
check("C12", "critica", "Alunos 2025 com INDE 2024 vinculados ao RA histórico", CW,
      f"{st.get('vinculado', 0)} de {com_hist} ({taxa:.1%}); sem histórico: {st.get('sem_historico', 0)}",
      taxa >= 0.99, ">= 99%")
pedra24 = spark.sql(f"""
    SELECT AVG(CASE WHEN s.pedra = CASE WHEN lower(b.pedra_24) IN ('agata','ágata') THEN 'Ágata' ELSE b.pedra_24 END
               THEN 1.0 ELSE 0.0 END) AS taxa, COUNT(*) AS n
    FROM {tabela(SCHEMA_BRONZE, 'pede_2025')} b
    JOIN {CW} c ON c.ra_2025 = b.ra AND c.status_vinculo = 'vinculado'
    JOIN {SILVER} s ON s.id_aluno = c.id_aluno AND s.ano_pede = 2024
    WHERE b.pedra_24 IS NOT NULL AND s.pedra IS NOT NULL""").collect()[0]
check("C13", "critica", "Vínculo 2025: 'Pedra 24' da aba 2025 = Pedra oficial 2024 do aluno vinculado", CW,
      f"{pedra24['taxa']:.1%} de {pedra24['n']}", (pedra24["taxa"] or 0) >= 0.99, ">= 99%")
for a0 in [2022, 2023, 2024]:
    r = spark.sql(f"""SELECT COUNT(*) n, AVG(CASE WHEN a.genero = b.genero THEN 1.0 ELSE 0 END) g,
                             AVG(CASE WHEN a.ano_nascimento = b.ano_nascimento THEN 1.0 ELSE 0 END) an
                      FROM {FATO} a JOIN {FATO} b ON a.id_aluno = b.id_aluno AND b.ano_pede = a.ano_pede + 1
                      WHERE a.ano_pede = {a0}""").collect()[0]
    check(f"C14_{a0}", "alerta", f"Mesmo aluno {a0}->{a0 + 1}: gênero e ano de nascimento coincidem", FATO,
          f"n={r['n']}; gênero {r['g']:.1%}; ano nasc. {r['an']:.1%}", min(r["g"], r["an"]) >= 0.97, ">= 97%")

# --- 7. Informativos (limitações) -------------------------------------------
for ind in ["inde", "ida", "ieg", "iaa", "ips", "ipp", "ipv", "nota_ing"]:
    linhas = spark.sql(f"""SELECT ano_pede, ROUND(100 * AVG(CASE WHEN {ind} IS NULL THEN 1 ELSE 0 END), 1) p
                           FROM {FATO} WHERE segmento NOT IN ('Universitários', 'Formados')
                           GROUP BY 1 ORDER BY 1""").collect()
    obs = " (2022 não tem IPP; em 2025 os nulos são a Casa Mágica, ver ITP/OE)" if ind in ("ipp", "ipv") else ""
    check(f"I01_{ind}", "informativa", f"% nulos de {ind.upper()} por ano, sem Universitários/Formados{obs}", FATO,
          "; ".join(f"{r['ano_pede']}: {r['p']}%" for r in linhas), True, "contexto")
fora_escopo = spark.sql(f"""SELECT ano_pede, COUNT(*) n FROM {FATO} WHERE NOT em_escopo_indicadores
                            GROUP BY 1 ORDER BY 1""").collect()
check("I02", "informativa", "Linhas fora do escopo de indicadores (sem INDE ou Universitários/Formados)", FATO,
      "; ".join(f"{r['ano_pede']}: {r['n']}" for r in fora_escopo), True, "contexto")
sem_iaa = spark.sql(f"""SELECT ano_pede, SUM(CASE WHEN iaa_sem_resposta THEN 1 ELSE 0 END) n,
       ROUND(AVG(inde), 2) oficial, ROUND(AVG(inde_ajustado), 2) ajustado
       FROM {FATO} WHERE em_escopo_indicadores GROUP BY 1 ORDER BY 1""").collect()
check("I03", "informativa", "Alunos em escopo sem autoavaliação (IAA = 0 na planilha) e efeito no INDE médio", FATO,
      "; ".join(f"{r['ano_pede']}: {r['n']} (INDE {r['oficial']} -> {r['ajustado']})" for r in sem_iaa), True, "contexto")
n_trans = spark.sql(f"SELECT ano_base, COUNT(*) n FROM {TRANS} GROUP BY 1 ORDER BY 1").collect()
check("I04", "informativa", "Pares de anos consecutivos para análise longitudinal", TRANS,
      "; ".join(f"{r['ano_base']}->{r['ano_base'] + 1}: {r['n']}" for r in n_trans), True, "contexto")
pv = valor(f"SELECT COUNT(*) FROM {FATO} WHERE atingiu_pv IS NOT NULL AND ano_pede > 2022")
check("I05", "informativa", "Rótulo 'Atingiu PV' fora de 2022", FATO, pv, True, "esperado 0: só 2022 tem o rótulo")

# COMMAND ----------

ts = agora_utc()
df_dq = spark.createDataFrame(
    [r + (ts,) for r in resultados],
    "check_id STRING, severidade STRING, descricao STRING, tabela STRING, valor_observado STRING, "
    "criterio STRING, status STRING, executado_em TIMESTAMP")
salvar_tabela(df_dq, SCHEMA_GOLD, "dq_resultados", "Resultados das checagens de qualidade de dados (evidência de validação).")
display(df_dq.select("check_id", "status", "descricao", "valor_observado", "criterio"))

falhas = [r for r in resultados if r[6] == "FALHA"]
print(f"\nResumo: {sum(r[6] == 'OK' for r in resultados)} OK | {sum(r[6] == 'ALERTA' for r in resultados)} alerta(s) | "
      f"{len(falhas)} falha(s) crítica(s) | {sum(r[6] == 'INFO' for r in resultados)} informativos")
if falhas:
    raise AssertionError(f"Checagens críticas falharam: {[f[0] for f in falhas]}")
