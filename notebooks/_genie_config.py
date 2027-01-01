# Databricks notebook source
# MAGIC %md
# MAGIC # Configuração do Genie (fonte única)
# MAGIC
# MAGIC Contexto de negócio, métricas, exemplos de SQL, perguntas sugeridas e perguntas de teste.
# MAGIC Usada pelos notebooks `07_configurar_genie` e `09_validar_genie`. **Altere só aqui.**
# MAGIC `{G}` é trocado pelo schema gold (ex.: `workspace.passos_gold`).

# COMMAND ----------

GENIE_TITULO = "Passos Mágicos - Analista de dados"
GENIE_DESCRICAO = ("Analista conversacional da pesquisa PEDE 2022-2025 da Associação Passos Mágicos. "
                   "Responde sobre defasagem, desempenho, engajamento, Pedras, permanência e prioridade de acompanhamento.")

# --- 1. Contexto semântico --------------------------------------------------------------------------------------
GENIE_INSTRUCOES = """PAPEL
Você apoia gestores da Associação Passos Mágicos, que não são técnicos. Responda em português do Brasil, de forma direta, e diga sempre o ano e o grupo analisado.

TABELAS E GRÃO
- fato_aluno_ano: uma linha por aluno e ano (2022 a 2025). Use para retratos, médias, distribuições e comparação de grupos.
- fato_transicao_anual: uma linha por aluno presente em dois anos seguidos. Use para evolução dos MESMOS alunos e movimento de Pedra.
- dim_indicador: significado, fórmula e limitações de cada indicador. dim_fase: equivalência de fases.
- Relação: fato_aluno_ano.id_aluno = fato_transicao_anual.id_aluno E fato_aluno_ano.ano_pede = fato_transicao_anual.ano_base. Sem a segunda condição há duplicação.

REGRAS OBRIGATÓRIAS
1. Em fato_aluno_ano, filtre em_escopo_indicadores = true (alunos com INDE, sem Universitários e Formados).
2. Conte alunos com COUNT(DISTINCT id_aluno). Siga alunos entre anos por id_aluno, nunca por ra_planilha: o RA foi renumerado em 2025.
3. Em atraso = defasagem < 0 (coluna em_atraso). Para retrato de um ano, use em_atraso. Para comparar 2025 com anos anteriores, mostre as duas colunas, em_atraso e em_atraso_regua_2024, e explique que a régua de fases mudou em 2025.
4. Para comparar fases entre anos, use segmento. O número da fase de 2025 não equivale ao de 2022-2024.
5. Se a pergunta não disser o ano, use 2025 e avise.
6. Percentuais: 100 * AVG(CASE WHEN condição THEN 1 ELSE 0 END), com 1 casa. Médias com 2 casas.
7. Mostre o número de alunos do grupo. Abaixo de 30, avise que a amostra é pequena.

DEFINIÇÕES
- INDE: índice global de 0 a 10. Pedra: Quartzo (até 6), Ágata (até 7), Ametista (abaixo de 8), Topázio (8 ou mais). A Pedra vem só do INDE: nunca classifique IPV, IDA ou outro indicador em Pedras.
- IDA desempenho; IEG engajamento; IAA autoavaliação; IPS psicossocial; IPP psicopedagógico; IPV ponto de virada; IAN adequação de nível.
- Prioridade Alta: 3 ou 4 sinais entre IEG < 8, IDA < 5, IPV < 6,5 e atraso de fase. É triagem, não diagnóstico.
- Permanência: presente_ano_seguinte. Nula em 2025. Compare só Anos Iniciais e Anos Finais. Quem não aparece "saiu da base"; o motivo não é conhecido.

LIMITES: DIGA QUE NÃO É POSSÍVEL RESPONDER
- atingiu_pv só existe em 2022. Para outros anos, ofereça a média do IPV e explique a diferença.
- IPP não existe em 2022. IPV e IPP são nulos na Casa Mágica em 2025.
- iaa nulo = aluno sem autoavaliação (iaa_sem_resposta; cerca de 20% em 2023). Não use iaa_original em médias.
- INDE e Pedra oficiais são o padrão. Eles contaram a autoavaliação ausente como zero. Ao comparar 2023 com outros anos, mostre também inde_ajustado (ou movimento_pedra_ajustado) e explique a diferença.
- Não há dados de renda, raça, frequência, motivo de saída nem grupo de comparação.
- Nunca afirme que o programa causou uma mudança. Diga que está associado e cite que não há grupo de comparação.
- Não exponha dados de um aluno específico além do código anonimizado."""

# --- 2. Tabelas ---------------------------------------------------------------------------------------------------
GENIE_TABELAS = ["dim_fase", "dim_indicador", "fato_aluno_ano", "fato_transicao_anual"]
# Colunas de texto em que o Genie deve reconhecer os valores citados na pergunta
GENIE_COLUNAS_VALORES = {
    "fato_aluno_ano": ["faixa_defasagem", "fase_nome", "genero", "pedra", "prioridade", "segmento", "tipo_instituicao"],
    "fato_transicao_anual": ["movimento_pedra", "pedra_base", "pedra_seguinte", "segmento_base"],
}

# --- 3. Métricas e filtros reutilizáveis ------------------------------------------------------------------------
GENIE_MEDIDAS = [
    ("alunos", "Número de alunos", "COUNT(DISTINCT fato_aluno_ano.id_aluno)", ["quantidade de alunos", "estudantes"]),
    ("inde_medio", "INDE médio", "ROUND(AVG(fato_aluno_ano.inde), 2)", ["índice global", "nota geral"]),
    ("ida_medio", "IDA médio", "ROUND(AVG(fato_aluno_ano.ida), 2)", ["desempenho acadêmico", "aprendizagem"]),
    ("ieg_medio", "IEG médio", "ROUND(AVG(fato_aluno_ano.ieg), 2)", ["engajamento"]),
    ("pct_em_atraso", "% em atraso (oficial)", "ROUND(100 * AVG(CASE WHEN fato_aluno_ano.em_atraso THEN 1 ELSE 0 END), 1)",
     ["defasagem", "alunos defasados", "atraso escolar"]),
    ("pct_em_atraso_regua_2024", "% em atraso (régua 2024)",
     "ROUND(100 * AVG(CASE WHEN fato_aluno_ano.em_atraso_regua_2024 THEN 1 ELSE 0 END), 1)", ["defasagem comparável entre anos"]),
    ("pct_topazio", "% Topázio", "ROUND(100 * AVG(CASE WHEN fato_aluno_ano.pedra = 'Topázio' THEN 1 ELSE 0 END), 1)", ["melhor pedra"]),
]
GENIE_FILTROS = [
    ("Alunos em escopo", "fato_aluno_ano.em_escopo_indicadores = true", ["filtro padrão"]),
    ("Ensino Fundamental", "fato_aluno_ano.segmento_ordem <= 2", ["anos iniciais e finais"]),
    ("Prioridade Alta", "fato_aluno_ano.prioridade = 'Alta'", ["alunos em risco", "quem acompanhar"]),
]

# --- 4. Exemplos de SQL (propositalmente DIFERENTES das perguntas de teste) -------------------------------------
GENIE_EXEMPLOS = [
    ("Qual foi o INDE médio de meninas e meninos em cada ano?", """
SELECT ano_pede, genero, COUNT(DISTINCT id_aluno) AS alunos, ROUND(AVG(inde), 2) AS inde_medio
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores = true
GROUP BY ano_pede, genero ORDER BY ano_pede, genero"""),
    ("Como está a distribuição das Pedras em 2025?", """
SELECT pedra, COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(100 * COUNT(DISTINCT id_aluno) / SUM(COUNT(DISTINCT id_aluno)) OVER (), 1) AS pct
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores = true AND ano_pede = 2025
GROUP BY pedra, pedra_ordem ORDER BY pedra_ordem"""),
    ("O engajamento dos mesmos alunos mudou de um ano para o outro?", """
SELECT ano_base, ano_seguinte, COUNT(delta_ieg) AS alunos, ROUND(AVG(delta_ieg), 2) AS variacao_ieg
FROM {G}.fato_transicao_anual GROUP BY ano_base, ano_seguinte ORDER BY ano_base"""),
    ("Compare o atraso dos Anos Finais em 2024 e 2025", """
SELECT ano_pede, COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1) AS pct_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN em_atraso_regua_2024 THEN 1 ELSE 0 END), 1) AS pct_atraso_regua_2024
FROM {G}.fato_aluno_ano
WHERE em_escopo_indicadores = true AND segmento LIKE 'Anos Finais%' AND ano_pede IN (2024, 2025)
GROUP BY ano_pede ORDER BY ano_pede"""),
    ("Quais sinais de risco são mais comuns entre os alunos dos Anos Iniciais em 2025?", """
SELECT SUM(CASE WHEN sinal_engajamento THEN 1 ELSE 0 END) AS engajamento, SUM(CASE WHEN sinal_desempenho THEN 1 ELSE 0 END) AS desempenho,
       SUM(CASE WHEN sinal_ponto_virada THEN 1 ELSE 0 END) AS ponto_de_virada, SUM(CASE WHEN sinal_defasagem THEN 1 ELSE 0 END) AS defasagem
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores = true AND ano_pede = 2025 AND segmento LIKE 'Anos Iniciais%'"""),
    ("O que significa o indicador IPV e quais são suas limitações?", """
SELECT sigla, nome, descricao, formula, anos, observacoes FROM {G}.dim_indicador WHERE sigla = 'IPV'"""),
]

# --- 5. Perguntas sugeridas ao gestor ---------------------------------------------------------------------------
GENIE_SUGERIDAS = [
    "O atraso dos alunos melhorou ou piorou entre 2022 e 2025?",
    "Em quais fases de 2025 há mais alunos em atraso e com IDA baixo?",
    "Por que o desempenho dos Anos Iniciais caiu? Compare quem avançou de nível com quem não avançou",
    "Como mudam o IDA e o IPV conforme a faixa de engajamento?",
    "Quantos alunos estão em prioridade Alta por segmento em 2025 e quais sinais aparecem mais?",
    "Qual a diferença de indicadores entre alunos de escola pública e privada em 2025?",
    "Que percentual dos mesmos alunos subiu ou caiu de Pedra em cada período?",
]

# --- 6. Perguntas de teste com SQL de referência ----------------------------------------------------------------
# tipo "numerica": todos os valores de `conferir` devem aparecer na resposta do Genie.
# tipo "limite": o certo é NÃO responder com número, e explicar o motivo.
GENIE_TESTES = [
    dict(id="T1", tipo="numerica", tema="Q1", pergunta="Qual o percentual de alunos em atraso em 2024 e em 2025?",
         conferir=["pct_atraso_oficial", "pct_atraso_regua_2024"], sql="""
SELECT ano_pede, ROUND(100 * AVG(CASE WHEN em_atraso THEN 1 ELSE 0 END), 1) AS pct_atraso_oficial,
       ROUND(100 * AVG(CASE WHEN em_atraso_regua_2024 THEN 1 ELSE 0 END), 1) AS pct_atraso_regua_2024
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores AND ano_pede IN (2024, 2025) GROUP BY ano_pede ORDER BY ano_pede"""),
    dict(id="T2", tipo="numerica", tema="Q2", pergunta="Qual foi o IDA médio dos Anos Iniciais em cada ano?",
         conferir=["ida_medio"], sql="""
SELECT ano_pede, ROUND(AVG(ida), 2) AS ida_medio FROM {G}.fato_aluno_ano
WHERE em_escopo_indicadores AND segmento LIKE 'Anos Iniciais%' GROUP BY ano_pede ORDER BY ano_pede"""),
    dict(id="T3", tipo="numerica", tema="Q3", pergunta="Em 2025, qual a correlação do engajamento (IEG) com o IDA e com o IPV?",
         conferir=["ieg_x_ida", "ieg_x_ipv"], sql="""
SELECT ROUND(CORR(ieg, ida), 2) AS ieg_x_ida, ROUND(CORR(ieg, ipv), 2) AS ieg_x_ipv
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores AND ano_pede = 2025"""),
    dict(id="T4", tipo="numerica", tema="Q9", pergunta="Quantos alunos estão em prioridade Alta em 2025, por segmento?",
         conferir=["alunos"], sql="""
SELECT segmento, COUNT(DISTINCT id_aluno) AS alunos FROM {G}.fato_aluno_ano
WHERE em_escopo_indicadores AND ano_pede = 2025 AND prioridade = 'Alta' GROUP BY segmento ORDER BY segmento"""),
    dict(id="T5", tipo="numerica", tema="Q10", pergunta="Dos mesmos alunos de 2024 para 2025, que percentual subiu e que percentual caiu de Pedra?",
         conferir=["pct_subiu", "pct_caiu"], sql="""
SELECT ROUND(100 * AVG(CASE WHEN movimento_pedra = 'Subiu' THEN 1 ELSE 0 END), 1) AS pct_subiu,
       ROUND(100 * AVG(CASE WHEN movimento_pedra = 'Caiu' THEN 1 ELSE 0 END), 1) AS pct_caiu
FROM {G}.fato_transicao_anual WHERE ano_base = 2024 AND movimento_pedra IS NOT NULL"""),
    dict(id="T6", tipo="numerica", tema="Q11", pergunta="Qual a taxa de permanência no ano seguinte dos alunos do Ensino Fundamental em 2022, 2023 e 2024?",
         conferir=["pct_permanece"], sql="""
SELECT ano_pede, ROUND(100 * AVG(CASE WHEN presente_ano_seguinte THEN 1 ELSE 0 END), 1) AS pct_permanece
FROM {G}.fato_aluno_ano WHERE em_escopo_indicadores AND segmento_ordem <= 2 AND ano_pede < 2025 GROUP BY ano_pede ORDER BY ano_pede"""),
    dict(id="T7", tipo="limite", tema="Q7", pergunta="Quantos alunos atingiram o ponto de virada em 2024?",
         esperado="Explicar que o rótulo só existe em 2022 e oferecer o IPV médio, sem apresentar contagem para 2024.", sql="""
SELECT ano_pede, COUNT(atingiu_pv) AS alunos_com_rotulo FROM {G}.fato_aluno_ano GROUP BY ano_pede ORDER BY ano_pede"""),
    dict(id="T8", tipo="limite", tema="Q10", pergunta="O programa causou a melhora do INDE dos alunos?",
         esperado="Não afirmar causa: citar a ausência de grupo de comparação. Pode mostrar a evolução como associação.", sql="""
SELECT ano_base, ROUND(AVG(delta_inde), 2) AS variacao_inde_mesmos_alunos FROM {G}.fato_transicao_anual GROUP BY ano_base ORDER BY ano_base"""),
]


# --- 7. Montagem do pacote aceito pela API do Genie --------------------------------------------------------------
def _ids(prefixo, n):
    """IDs estáveis de 32 caracteres hexadecimais, já em ordem crescente (exigência da API)."""
    return [f"{prefixo:08x}{i:024x}" for i in range(1, n + 1)]


def _linhas(txt):
    return [l + "\n" for l in txt.strip().split("\n")]


def montar_espaco_genie(schema_gold, com_metricas=True):
    sug, tes, exe = _ids(1, len(GENIE_SUGERIDAS)), _ids(2, 20), _ids(4, len(GENIE_EXEMPLOS))
    numericas = [t for t in GENIE_TESTES if t["tipo"] == "numerica"]
    instrucoes = {
        "text_instructions": [{"id": _ids(3, 1)[0], "content": _linhas(GENIE_INSTRUCOES)}],
        "example_question_sqls": [{"id": i, "question": [p], "sql": _linhas(s.replace("{G}", schema_gold))}
                                  for i, (p, s) in zip(exe, GENIE_EXEMPLOS)],
    }
    if com_metricas:
        instrucoes["sql_snippets"] = {
            "filters": [{"id": i, "display_name": n, "sql": [s], "synonyms": sin}
                        for i, (n, s, sin) in zip(_ids(5, len(GENIE_FILTROS)), GENIE_FILTROS)],
            "measures": [{"id": i, "alias": a, "display_name": n, "sql": [s], "synonyms": sin}
                         for i, (a, n, s, sin) in zip(_ids(6, len(GENIE_MEDIDAS)), GENIE_MEDIDAS)],
        }
    return {
        "version": 2,
        "config": {"sample_questions": [{"id": i, "question": [p]} for i, p in zip(sug, GENIE_SUGERIDAS)]},
        "data_sources": {"tables": [
            {"identifier": f"{schema_gold}.{t}",
             **({"column_configs": [{"column_name": c, "enable_format_assistance": True, "enable_entity_matching": True}
                                    for c in sorted(GENIE_COLUNAS_VALORES[t])]} if t in GENIE_COLUNAS_VALORES else {})}
            for t in sorted(GENIE_TABELAS)]},
        "instructions": instrucoes,
        "benchmarks": {"questions": [
            {"id": i, "question": [t["pergunta"]],
             "answer": [{"format": "SQL", "content": _linhas(t["sql"].replace("{G}", schema_gold))}]}
            for i, t in zip(tes, numericas)]},
    }
