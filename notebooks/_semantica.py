# Databricks notebook source
# MAGIC %md
# MAGIC # Semântica da camada analítica
# MAGIC
# MAGIC Fonte única das descrições de tabelas e colunas, da dimensão de fases e da dimensão de
# MAGIC indicadores. É usada pelos notebooks silver/gold (para gravar os comentários no Unity
# MAGIC Catalog, lidos pelo Genie) e pelo script `scripts/gerar_dicionario.py`, que gera
# MAGIC `docs/dicionario_camada_analitica.md`. **Altere as descrições só aqui.**

# COMMAND ----------

# ---------------------------------------------------------------------------
# Dimensão de fases: harmoniza as fases de cada ano para ano escolar
# ---------------------------------------------------------------------------
# Esquema "antigo" = estrutura de fases usada em 2022, 2023 e 2024.
# Esquema "novo"   = estrutura reorganizada em 2025 (ALFA a Fase 13).
# A equivalência antigo -> novo segue a tabela oficial "Correspondência das Fases 2024 x 2025"
# (PEDE_ Pontos importantes - 2025.pdf). Ano escolar: 1-9 = Ensino Fundamental, 10-12 = 1º-3º EM.

SEGMENTOS = {
    "AI": ("Anos Iniciais (1º ao 5º ano EF)", 1),
    "AF": ("Anos Finais (6º ao 9º ano EF)", 2),
    "EM": ("Ensino Médio", 3),
    "CM": ("Casa Mágica (EM técnico com bolsa)", 4),
    "UN": ("Universitários", 5),
    "FO": ("Formados", 6),
}

# nível no esquema 2025 -> (ano escolar mín, ano escolar máx, segmento)
_NIVEL_2025 = {
    0: (1, 2, "AI"), 1: (3, 3, "AI"), 2: (4, 4, "AI"), 3: (5, 5, "AI"),
    4: (6, 6, "AF"), 5: (7, 7, "AF"), 6: (8, 8, "AF"), 7: (9, 9, "AF"),
    8: (10, 10, "EM"), 9: (11, 11, "EM"), 10: (12, 12, "EM"),
    11: (10, 12, "CM"), 12: (None, None, "UN"), 13: (None, None, "FO"),
}

# (esquema, fase_num, casa_magica) -> (nivel_2025_min, nivel_2025_max)
_EQUIVALENCIA = {
    ("antigo", 0, False): (0, 1),    # ALFA (G0/G1 e G2/G3) -> Alfa e Fase 1
    ("antigo", 1, False): (2, 2),
    ("antigo", 2, False): (3, 3),
    ("antigo", 3, False): (4, 4),
    ("antigo", 4, False): (5, 5),
    ("antigo", 5, False): (6, 7),    # Fase 5 -> Fases 6 e 7
    ("antigo", 6, False): (8, 9),    # Fase 6 -> Fases 8 e 9
    ("antigo", 7, False): (10, 10),
    ("antigo", 7, True): (11, 11),   # Fase 7 turma 7E -> Fase 11 (Casa Mágica)
    ("antigo", 8, False): (12, 12),  # Universitários
    ("antigo", 9, False): (13, 13),  # Formados
}
_EQUIVALENCIA.update({("novo", n, n == 11): (n, n) for n in range(0, 14)})


# ---------------------------------------------------------------------------
# Régua única de defasagem ("régua 2024")
# ---------------------------------------------------------------------------
# Em 2025 cada fase passou a valer 1 ano escolar; até 2024 a fase ideal cobria até 2 anos (ex.: "Fase 2 (5º e 6º ano)").
# Por isso a mesma criança pode aparecer "mais atrasada" em 2025 só pela troca da régua. Para comparar anos,
# reexpressamos 2025 na régua antiga com as duas fontes oficiais:
#   fase efetiva -> tabela "Correspondência das Fases 2024 x 2025"; fase ideal -> ano escolar escrito no rótulo da planilha.
REGUA_2024_FASE_EFETIVA = {0: 0, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 5, 8: 6, 9: 6, 10: 7}
REGUA_2024_FASE_IDEAL = {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 4, 8: 5, 9: 6, 10: 7, 11: 7, 12: 8}

# ---------------------------------------------------------------------------
# Regra de priorização (Q9): 1 ponto por sinal. Alta = 3 ou 4 sinais; Média = 2; Baixa = 0 ou 1.
# ---------------------------------------------------------------------------
LIMITES_RISCO = {"ieg": 8.0, "ida": 5.0, "ipv": 6.5}


def _rotulo_ano_escolar(a_min, a_max):
    def r(a):
        return f"{a}º ano EF" if a <= 9 else f"{a - 9}º EM"
    if a_min is None:
        return None
    return r(a_min) if a_min == a_max else f"{r(a_min)} a {r(a_max)}"


SCHEMA_DIM_FASE = ("esquema_fase STRING, fase_num INT, casa_magica BOOLEAN, fase_nome STRING, "
                   "nivel_2025_min INT, nivel_2025_max INT, ano_escolar_min INT, ano_escolar_max INT, "
                   "ano_escolar_rotulo STRING, segmento STRING, segmento_ordem INT")


def linhas_dim_fase():
    linhas = []
    for (esquema, fase, cm), (n_min, n_max) in sorted(_EQUIVALENCIA.items()):
        a_min = _NIVEL_2025[n_min][0]
        a_max = _NIVEL_2025[n_max][1]
        seg = _NIVEL_2025[n_min][2]
        nome_fase = "ALFA" if fase == 0 else f"Fase {fase}"
        if cm and esquema == "antigo":
            nome_fase += " (turma 7E - Casa Mágica)"
        linhas.append({
            "esquema_fase": esquema,
            "fase_num": fase,
            "casa_magica": cm,
            "fase_nome": nome_fase,
            "nivel_2025_min": n_min,
            "nivel_2025_max": n_max,
            "ano_escolar_min": a_min,
            "ano_escolar_max": a_max,
            "ano_escolar_rotulo": _rotulo_ano_escolar(a_min, a_max) or SEGMENTOS[seg][0],
            "segmento": SEGMENTOS[seg][0],
            "segmento_ordem": SEGMENTOS[seg][1],
        })
    return linhas


# ---------------------------------------------------------------------------
# Dimensão de indicadores (contexto de negócio para dashboard e Genie)
# ---------------------------------------------------------------------------
INDICADORES = [
    dict(sigla="INDE", nome="Índice do Desenvolvimento Educacional", dimensao="Global",
         descricao="Indicador síntese do aluno no ano. Define a Pedra.",
         formula="Fases ALFA-10: 0,1*IAN + 0,2*IDA + 0,2*IEG + 0,1*IAA + 0,1*IPS + 0,1*IPP + 0,2*IPV. "
                 "Casa Mágica (2025): 0,5*IDA + 0,1*IEG + 0,1*IAA + 0,1*IPS + 0,1*ITP + 0,1*OE.",
         escala="0 a 10", peso_inde_padrao=None, peso_inde_casa_magica=None, anos="2022-2025",
         observacoes="Pesos confirmados por regressão nos dados 2023-2025 (erro zero). Em 2022 a base não traz IPP."),
    dict(sigla="IAN", nome="Indicador de Adequação de Nível", dimensao="Acadêmica",
         descricao="Mede se o aluno está na fase adequada para a idade (a partir da defasagem).",
         formula="Defasagem = fase efetiva - fase ideal. IAN = 10 se defasagem >= 0; 5 se -1 ou -2; 2,5 se <= -3.",
         escala="2,5 / 5 / 10", peso_inde_padrao=0.1, peso_inde_casa_magica=0.0, anos="2022-2025",
         observacoes="Regra verificada em 100% das linhas. Não entra no INDE da Casa Mágica."),
    dict(sigla="IDA", nome="Indicador de Desempenho Acadêmico", dimensao="Acadêmica",
         descricao="Desempenho nas avaliações internas da Associação.",
         formula="(Matemática + Português + Inglês) / 3. Casa Mágica (2025): média de todas as disciplinas do boletim.",
         escala="0 a 10", peso_inde_padrao=0.2, peso_inde_casa_magica=0.5, anos="2022-2025",
         observacoes="Inglês só existe para parte das fases (muitos nulos)."),
    dict(sigla="IEG", nome="Indicador de Engajamento", dimensao="Acadêmica",
         descricao="Engajamento nas atividades (lições de casa, atividades acadêmicas, voluntariado).",
         formula="Soma das pontuações das tarefas realizadas e registradas / número de tarefas.",
         escala="0 a 10", peso_inde_padrao=0.2, peso_inde_casa_magica=0.1, anos="2022-2025", observacoes=None),
    dict(sigla="IAA", nome="Indicador de Autoavaliação", dimensao="Psicossocial",
         descricao="Percepção do aluno sobre si mesmo (questionário de autoavaliação).",
         formula="Soma das pontuações das respostas / número de perguntas (cada pergunta 0 a 10).",
         escala="0 a 10", peso_inde_padrao=0.1, peso_inde_casa_magica=0.1, anos="2022-2025",
         observacoes="Zero na planilha é tratado como não resposta (259 casos, 190 em 2023) e fica nulo. O INDE oficial contou esses zeros."),
    dict(sigla="IPS", nome="Indicador Psicossocial", dimensao="Psicossocial",
         descricao="Avaliação de psicólogos sobre aspectos comportamentais, emocionais e sociais.",
         formula="Soma das pontuações dos avaliadores / número de avaliadores.",
         escala="0 a 10", peso_inde_padrao=0.1, peso_inde_casa_magica=0.1, anos="2022-2025",
         observacoes="Assume poucos valores distintos (escala discreta)."),
    dict(sigla="IPP", nome="Indicador Psicopedagógico", dimensao="Psicopedagógica",
         descricao="Avaliações sobre aspectos pedagógicos do aluno.",
         formula="Soma das avaliações psicopedagógicas / número de avaliações.",
         escala="0 a 10", peso_inde_padrao=0.1, peso_inde_casa_magica=0.0, anos="2023-2025",
         observacoes="Ausente na aba 2022. Na Casa Mágica é substituído pelo ITP."),
    dict(sigla="IPV", nome="Indicador do Ponto de Virada", dimensao="Psicopedagógica",
         descricao="Avaliação longitudinal de progresso acadêmico, engajamento e desenvolvimento emocional.",
         formula="Análise longitudinal dos avaliadores (média das notas de ponto de virada).",
         escala="0 a 10", peso_inde_padrao=0.2, peso_inde_casa_magica=0.0, anos="2022-2025",
         observacoes="O rótulo binário 'Atingiu PV' só existe em 2022. Na Casa Mágica é substituído pelo OE."),
    dict(sigla="ITP", nome="Indicador Interpessoal e Intrapessoal", dimensao="Psicopedagógica",
         descricao="Específico da Casa Mágica; substitui o IPP.",
         formula="Nota de avaliação interpessoal e intrapessoal.",
         escala="0 a 10", peso_inde_padrao=None, peso_inde_casa_magica=0.1, anos="2025",
         observacoes="Na planilha vem na coluna IPP das linhas da Fase 11; separado na camada silver."),
    dict(sigla="OE", nome="Orientação de Estudos", dimensao="Psicopedagógica",
         descricao="Específico da Casa Mágica; substitui o IPV.",
         formula="Nota de avaliação de orientação de estudos.",
         escala="0 a 10", peso_inde_padrao=None, peso_inde_casa_magica=0.1, anos="2025",
         observacoes="Na planilha vem na coluna IPV das linhas da Fase 11; separado na camada silver."),
]

PEDRAS = [
    # (pedra, ordem, limite inferior inclusive do INDE observado nos dados)
    ("Quartzo", 1, None), ("Ágata", 2, 6.0), ("Ametista", 3, 7.0), ("Topázio", 4, 8.0),
]

# ---------------------------------------------------------------------------
# Descrições de colunas
# ---------------------------------------------------------------------------
COL_ALUNO_ANO = {
    "id_aluno": "Identificador do aluno estável entre anos. 2022-2024 = RA da planilha. 2025 = RA histórico recuperado pela tabela crosswalk_ra_2025; alunos de 2025 sem histórico recebem 'RA25-<n>'. Use esta coluna para acompanhar o mesmo aluno ao longo do tempo.",
    "ano_pede": "Ano da pesquisa PEDE (2022, 2023, 2024 ou 2025).",
    "ra_planilha": "RA exatamente como está na aba do ano. Atenção: em 2025 o RA foi renumerado e NÃO identifica o mesmo aluno dos anos anteriores.",
    "genero": "Gênero padronizado (Feminino/Masculino). Em 2022 vinha como Menina/Menino.",
    "data_nascimento": "Data de nascimento padronizada (nula em 2022, que só traz o ano). Em 2023 as datas com dia e mês invertidos foram corrigidas.",
    "ano_nascimento": "Ano de nascimento.",
    "idade": "Idade informada na planilha do ano. Em 2023, idades gravadas como data do Excel (1900-01-dd) foram convertidas para o número de anos.",
    "ano_ingresso": "Ano em que o aluno entrou na Passos Mágicos.",
    "anos_no_programa": "ano_pede - ano_ingresso (0 = ingressante no ano).",
    "ingressante": "Verdadeiro se o aluno entrou no próprio ano da pesquisa.",
    "instituicao_ensino": "Instituição de ensino como informada na planilha (texto original, sem padronização).",
    "tipo_instituicao": "Tipo de instituição padronizado: Pública, Privada (bolsa/parceria), Concluiu EM/Universitário, Outros.",
    "escola": "Nome da escola (disponível em 2024 e 2025).",
    "fase_planilha": "Valor original da coluna Fase (formato varia: 0-7 em 2022, 'FASE n' em 2023, fase+turma como '3B' em 2024/2025).",
    "turma": "Turma original da planilha.",
    "esquema_fase": "'antigo' (estrutura de fases de 2022-2024) ou 'novo' (estrutura reorganizada em 2025). Fases de esquemas diferentes não são comparáveis diretamente: use segmento ou ano_escolar_*.",
    "fase_num": "Número da fase no esquema do próprio ano (0 = ALFA).",
    "fase_nome": "Nome da fase no esquema do próprio ano.",
    "casa_magica": "Verdadeiro para alunos da Casa Mágica (turma 7E em 2023/2024; Fase 11 em 2025). Em 2022 não é identificável.",
    "alfa_grupo": "Subgrupo do ALFA (G0/G1 ou G2/G3), quando informado na turma.",
    "nivel_2025_min": "Fase equivalente na estrutura de 2025 (limite inferior), pela tabela oficial de correspondência.",
    "nivel_2025_max": "Fase equivalente na estrutura de 2025 (limite superior). Difere do mínimo quando uma fase antiga corresponde a duas novas.",
    "ano_escolar_min": "Ano escolar equivalente ao nível do aluno (1-9 = EF, 10-12 = 1º-3º EM), limite inferior.",
    "ano_escolar_max": "Ano escolar equivalente, limite superior.",
    "ano_escolar_rotulo": "Rótulo legível do ano escolar equivalente (ex.: '6º ano EF', '8º ano EF a 9º ano EF').",
    "segmento": "Segmento educacional harmonizado entre anos: Anos Iniciais, Anos Finais, Ensino Médio, Casa Mágica, Universitários, Formados. Use para comparar fases entre anos.",
    "segmento_ordem": "Ordem de exibição do segmento (1 a 6).",
    "fase_ideal_planilha": "Fase ideal original da planilha (texto com o ano escolar esperado para a idade).",
    "fase_ideal_num": "Número da fase ideal no esquema do próprio ano.",
    "defasagem": "Defasagem oficial = fase efetiva - fase ideal (negativo = atrasado). Calculada dentro do esquema de fases do próprio ano.",
    "faixa_defasagem": "Classificação da defasagem: Adiantado (>0), Em fase (0), Moderada (-1 a -2), Severa (<= -3).",
    "ian": "IAN - Indicador de Adequação de Nível (2,5 / 5 / 10).",
    "ida": "IDA - Indicador de Desempenho Acadêmico (0-10).",
    "ieg": "IEG - Indicador de Engajamento (0-10).",
    "iaa": "IAA - Indicador de Autoavaliação (0-10). Nulo quando a planilha traz 0, que tratamos como não resposta (ver iaa_sem_resposta). Limitado a 10.",
    "iaa_original": "IAA exatamente como na planilha, com os zeros. Só para auditoria e para reproduzir o INDE oficial: não use em médias.",
    "iaa_sem_resposta": "Verdadeiro quando o IAA da planilha é 0 (provável não resposta à autoavaliação). Em 2023 são cerca de 20% dos alunos.",
    "ips": "IPS - Indicador Psicossocial (0-10).",
    "ipp": "IPP - Indicador Psicopedagógico (0-10). Ausente em 2022. Nulo para a Casa Mágica 2025 (ver itp).",
    "ipv": "IPV - Indicador do Ponto de Virada (0-10), limitado a 10. Nulo para a Casa Mágica 2025 (ver oe).",
    "itp": "ITP - Interpessoal e Intrapessoal, só Casa Mágica 2025 (substitui o IPP).",
    "oe": "OE - Orientação de Estudos, só Casa Mágica 2025 (substitui o IPV).",
    "inde": "INDE - Índice do Desenvolvimento Educacional do ano (0-10).",
    "metodologia_inde": "'Padrão' ou 'Casa Mágica 2025' (pesos diferentes; não comparar diretamente).",
    "pedra": "Pedra do ano padronizada (Quartzo < Ágata < Ametista < Topázio). Nula quando não classificada.",
    "pedra_ordem": "Ordem da pedra (1 = Quartzo ... 4 = Topázio).",
    "pedra_status": "'Classificada', 'Pendente (INCLUIR)' ou 'Sem classificação'.",
    "nota_mat": "Nota de Matemática.",
    "nota_por": "Nota de Português.",
    "nota_ing": "Nota de Inglês (muitos nulos: não aplicada em todas as fases).",
    "n_avaliacoes": "Quantidade de avaliações do aluno no ano.",
    "rec_psicologia": "Recomendação da equipe de psicologia (só 2022).",
    "indicado_bolsa": "Indicado para bolsa no ano (só 2022).",
    "atingiu_pv": "Atingiu o Ponto de Virada no ano (só 2022; vazio na planilha em 2023-2025).",
    "destaque_ieg": "Comentário do avaliador sobre engajamento (só 2022).",
    "destaque_ida": "Comentário do avaliador sobre desempenho (só 2022).",
    "destaque_ipv": "Comentário do avaliador sobre ponto de virada (só 2022).",
    "ranking_geral": "Classificação geral do aluno no ano (só 2022).",
    "ranking_fase": "Classificação do aluno na fase (só 2022).",
    "ranking_turma": "Classificação do aluno na turma (só 2022).",
    "linha_excel": "Número da linha na aba de origem (rastreabilidade).",
}

COL_GOLD_EXTRA = {
    "em_escopo_indicadores": "Verdadeiro quando o aluno tem INDE e não é Universitário/Formado. Filtro padrão para análises de indicadores.",
    "inde_recalculado": "INDE recalculado a partir dos indicadores com os pesos oficiais (validação). Nulo em 2022 (sem IPP).",
    "inde_ajustado": "INDE sem o efeito da não resposta. Igual ao oficial, exceto para quem tem iaa_sem_resposta: nesses casos a nota ausente entrou como zero, e o índice é refeito com os demais indicadores (INDE / 0,9). Use para comparar 2023 com outros anos. É estimativa.",
    "pedra_ajustada": "Pedra correspondente ao inde_ajustado. Igual à oficial para quem respondeu à autoavaliação.",
    "pedra_pela_regra": "Pedra derivada do INDE pelos cortes observados nos dados: <6 Quartzo, 6-7 Ágata, 7-8 Ametista, >=8 Topázio.",
    "gap_iaa_ida": "IAA - IDA: positivo = aluno se avalia acima do desempenho acadêmico medido.",
    "gap_iaa_ieg": "IAA - IEG: positivo = aluno se avalia acima do engajamento medido.",
    "defasagem_regua_2024": "Defasagem reexpressa na régua de fases 2022-2024. Igual à oficial até 2024 e na Casa Mágica; em 2025 converte fase efetiva e fase ideal para a estrutura antiga. Use SEMPRE esta coluna para comparar 2025 com anos anteriores. É uma estimativa, não o número oficial.",
    "em_atraso": "Verdadeiro se defasagem oficial < 0 (Moderada ou Severa). Use para o retrato de um único ano.",
    "em_atraso_regua_2024": "Verdadeiro se defasagem_regua_2024 < 0. Use para evolução do atraso entre anos.",
    "sinal_engajamento": "Sinal de risco: IEG < 8.",
    "sinal_desempenho": "Sinal de risco: IDA < 5.",
    "sinal_ponto_virada": "Sinal de risco: IPV < 6,5.",
    "sinal_defasagem": "Sinal de risco: defasagem_regua_2024 < 0.",
    "n_sinais_risco": "Quantidade de sinais de risco (0 a 4). Nulo fora do escopo de indicadores e na Casa Mágica 2025 (sem IPV).",
    "prioridade": "Prioridade de acompanhamento: Alta (3 ou 4 sinais), Média (2), Baixa (0 ou 1). É triagem para a equipe olhar primeiro, não diagnóstico.",
    "desfecho_desfavoravel": "No ano seguinte o aluno saiu da base OU ficou com INDE <= 6 (Quartzo). Só para Anos Iniciais e Finais, 2022-2024; nulo nos demais. Usado para avaliar a regra de prioridade.",
    "presente_ano_anterior": "O mesmo aluno (id_aluno) aparece na pesquisa do ano anterior.",
    "presente_ano_seguinte": "O mesmo aluno aparece na pesquisa do ano seguinte (nulo em 2025, último ano).",
}

COL_TRANSICAO = {
    "id_aluno": "Identificador estável do aluno.",
    "ano_base": "Ano inicial do par de anos consecutivos.",
    "ano_seguinte": "ano_base + 1.",
    "segmento_base": "Segmento do aluno no ano base.",
    "segmento_seguinte": "Segmento do aluno no ano seguinte.",
    "fase_nome_base": "Fase no ano base (esquema do ano).",
    "fase_nome_seguinte": "Fase no ano seguinte (esquema do ano).",
    "avancou_nivel": "Verdadeiro se o nível equivalente 2025 aumentou entre os anos.",
    "pedra_base": "Pedra no ano base.",
    "pedra_seguinte": "Pedra no ano seguinte.",
    "movimento_pedra": "Subiu, Manteve ou Caiu (comparando pedra_ordem).",
    "faixa_defasagem_base": "Faixa de defasagem no ano base.",
    "faixa_defasagem_seguinte": "Faixa de defasagem no ano seguinte.",
    "delta_inde_ajustado": "INDE ajustado seguinte - base. Sem o efeito da não resposta à autoavaliação.",
    "movimento_pedra_ajustado": "Subiu, Manteve ou Caiu, pela pedra_ajustada. Use para comparar períodos que envolvem 2023.",
    "comparavel_inde": "Falso quando a metodologia do INDE muda entre os anos (ex.: entrada na Casa Mágica 2025).",
}
for _ind in ["inde", "ida", "ieg", "iaa", "ips", "ipp", "ipv", "ian", "defasagem"]:
    COL_TRANSICAO[f"{_ind}_base"] = f"{_ind.upper()} no ano base."
    COL_TRANSICAO[f"{_ind}_seguinte"] = f"{_ind.upper()} no ano seguinte."
    COL_TRANSICAO[f"delta_{_ind}"] = f"{_ind.upper()} seguinte - base."

COL_CROSSWALK = {
    "ra_2025": "RA como aparece na aba PEDE2025.",
    "id_aluno": "RA histórico (2022-2024) do mesmo aluno, ou 'RA25-<n>' se não houver histórico.",
    "status_vinculo": "'vinculado' (par único encontrado), 'sem_historico' (sem INDE 24, aluno novo) ou 'nao_encontrado/ambiguo'.",
    "metodo": "Regra usada no vínculo.",
}

COL_HISTORICO = {
    "id_aluno": "Identificador estável do aluno.",
    "ano_referencia": "Ano a que a Pedra/INDE se refere (2020-2025).",
    "pedra": "Pedra no ano de referência (padronizada).",
    "inde": "INDE no ano de referência (disponível a partir de 2022).",
    "aba_origem": "Aba de onde o valor foi lido (prioridade: aba do próprio ano; depois a mais recente).",
}

COL_RECOMENDACAO = {
    "id_aluno": "Identificador estável do aluno.",
    "ano_pede": "Ano (só 2022 tem recomendações preenchidas).",
    "avaliacao_seq": "Ordem da avaliação (1 a 4).",
    "avaliador": "Código anonimizado do avaliador.",
    "recomendacao": "Recomendação do avaliador (promoção, manutenção, bolsa...).",
}

COL_DIM_FASE = {
    "esquema_fase": "'antigo' (2022-2024) ou 'novo' (2025).",
    "fase_num": "Número da fase no esquema (0 = ALFA).",
    "casa_magica": "Linha da Casa Mágica.",
    "fase_nome": "Nome da fase.",
    "nivel_2025_min": "Fase equivalente na estrutura 2025 (mín).",
    "nivel_2025_max": "Fase equivalente na estrutura 2025 (máx).",
    "ano_escolar_min": "Ano escolar equivalente (mín; 10-12 = EM).",
    "ano_escolar_max": "Ano escolar equivalente (máx).",
    "ano_escolar_rotulo": "Rótulo do ano escolar.",
    "segmento": "Segmento educacional harmonizado.",
    "segmento_ordem": "Ordem do segmento.",
}

COL_DIM_INDICADOR = {
    "sigla": "Sigla do indicador.", "nome": "Nome do indicador.",
    "dimensao": "Dimensão PEDE: Acadêmica, Psicossocial, Psicopedagógica ou Global.",
    "descricao": "O que o indicador mede.", "formula": "Regra de cálculo.",
    "escala": "Escala de valores.", "peso_inde_padrao": "Peso no INDE padrão.",
    "peso_inde_casa_magica": "Peso no INDE da Casa Mágica 2025.",
    "anos": "Anos com o indicador disponível na base.", "observacoes": "Limitações de interpretação.",
}

DESCRICOES_TABELAS = {
    "silver.aluno_ano": "Uma linha por aluno e ano PEDE (2022-2025), com colunas padronizadas e fases harmonizadas.",
    "silver.crosswalk_ra_2025": "Vínculo entre o RA renumerado de 2025 e o RA histórico (2022-2024), por data de nascimento + gênero + INDE 2024.",
    "silver.historico_pedra": "Histórico de Pedra (2020-2025) e INDE (2022-2025) por aluno, consolidado de todas as abas.",
    "silver.recomendacao_avaliador": "Recomendações dos avaliadores em formato longo (só 2022 tem dados).",
    "gold.dim_fase": "Dimensão de fases: equivalência entre a estrutura antiga (2022-2024) e a nova (2025), ano escolar e segmento.",
    "gold.dim_indicador": "Dimensão de indicadores PEDE: significado, fórmula, escala, pesos no INDE e limitações.",
    "gold.fato_aluno_ano": "Tabela principal de análise: uma linha por aluno e ano, com todos os indicadores, Pedra, defasagem, segmento e flags. Filtro padrão: em_escopo_indicadores = true.",
    "gold.fato_transicao_anual": "Uma linha por aluno presente em dois anos consecutivos, com valores no ano base e no seguinte e as variações (deltas). Base para evolução, trajetórias e risco.",
    "gold.dq_resultados": "Resultados das checagens de qualidade de dados (evidência de validação).",
}
