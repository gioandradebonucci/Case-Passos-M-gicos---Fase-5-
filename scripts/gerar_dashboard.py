"""Gera dashboard/passos_magicos.lvdash.json (AI/BI Dashboard do Databricks).

O painel é definido como código para poder ser revisado e recriado. Os gráficos usam conjuntos de dados
no nível do aluno, então todos os filtros recalculam os percentuais corretamente.
Uso: python scripts/gerar_dashboard.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
GOLD = "workspace.passos_gold"          # o notebook 08 troca o catálogo, se for outro
CORES = {"azul": "#1F4E79", "verde": "#2A9D8F", "ambar": "#E9A23B", "vermelho": "#C8553D", "cinza": "#8A94A6", "roxo": "#6D597A"}
CORES_PEDRA = ["#C8553D", "#E9A23B", "#6D597A", "#2A9D8F"]      # Quartzo, Ágata, Ametista, Topázio

FAIXA_IEG = ("CASE WHEN ieg < 6 THEN '1. abaixo de 6' WHEN ieg < 8 THEN '2. 6 a 8' "
             "WHEN ieg < 9 THEN '3. 8 a 9' WHEN ieg >= 9 THEN '4. 9 ou mais' END")


def num(cond, nulo=None):
    """Condição -> 1/0 (média = proporção). `nulo` exclui linhas da média."""
    return f"CASE {f'WHEN {nulo} THEN NULL ' if nulo else ''}WHEN {cond} THEN 1.0 ELSE 0.0 END"


COLUNAS_BASE = f"""id_aluno, CAST(ano_pede AS STRING) AS ano, segmento, genero, tipo_instituicao, pedra, fase_num, fase_nome,
       inde, inde_ajustado, ida, ieg, iaa, ips, ipp, ipv, nota_mat, nota_por, {FAIXA_IEG} AS faixa_ieg,
       CASE faixa_defasagem WHEN 'Severa' THEN '1. Severa' WHEN 'Moderada' THEN '2. Moderada' WHEN 'Em fase' THEN '3. Em fase'
            WHEN 'Adiantado' THEN '4. Adiantado' END AS situacao_nivel,
       {num("em_atraso")} AS atraso, {num("em_atraso_regua_2024")} AS atraso_regua,
       {num("faixa_defasagem = 'Severa'")} AS severa, {num("faixa_defasagem = 'Moderada'")} AS moderada,
       {num("faixa_defasagem = 'Em fase'")} AS em_fase, {num("faixa_defasagem = 'Adiantado'")} AS adiantado,
       {num("pedra = 'Quartzo'")} AS quartzo, {num("pedra = 'Ágata'")} AS agata,
       {num("pedra = 'Ametista'")} AS ametista, {num("pedra = 'Topázio'")} AS topazio,
       {num("prioridade = 'Alta'", "prioridade IS NULL")} AS prioridade_alta,
       {num("prioridade = 'Alta'")} AS qtd_alta,
       {num("presente_ano_seguinte", "presente_ano_seguinte IS NULL OR segmento_ordem > 2 OR ieg IS NULL")} AS permanece,
       {num("iaa >= 8 AND ida < 5", "iaa IS NULL")} AS ve_bem_ida_baixo,
       {num("ips < 5", "ips IS NULL")} AS ips_baixo"""

DATASETS = {
    "base": ("Alunos por ano", f"SELECT {COLUNAS_BASE}\nFROM {GOLD}.fato_aluno_ano\nWHERE em_escopo_indicadores"),
    "atual": ("Alunos em 2025", f"SELECT {COLUNAS_BASE}\nFROM {GOLD}.fato_aluno_ano\nWHERE em_escopo_indicadores AND ano_pede = 2025"),
    "transicao": ("Mesmos alunos entre anos", f"""SELECT CONCAT(t.ano_base, ' para ', t.ano_seguinte) AS periodo, f.segmento, f.genero, f.tipo_instituicao,
       t.delta_ida, {num("t.movimento_pedra_ajustado = 'Subiu'", "t.movimento_pedra_ajustado IS NULL")} AS subiu,
       {num("t.movimento_pedra_ajustado = 'Caiu'", "t.movimento_pedra_ajustado IS NULL")} AS caiu
FROM {GOLD}.fato_transicao_anual t
JOIN {GOLD}.fato_aluno_ano f ON f.id_aluno = t.id_aluno AND f.ano_pede = t.ano_base
WHERE t.delta_ida IS NOT NULL"""),
    "risco": ("Sinais e desfecho", f"""SELECT CAST(n_sinais_risco AS STRING) AS sinais, prioridade, segmento, genero, tipo_instituicao,
       {num("desfecho_desfavoravel")} AS desfecho
FROM {GOLD}.fato_aluno_ano
WHERE desfecho_desfavoravel IS NOT NULL AND n_sinais_risco IS NOT NULL"""),
    "lista": ("Lista de prioridade 2025", f"""SELECT f.id_aluno, f.segmento, f.genero, f.tipo_instituicao, f.fase_nome, f.turma, v.sinais,
       v.n_sinais_risco, v.inde, v.ida, v.ieg, v.ipv
FROM {GOLD}.vw_prioridade_2025 v JOIN {GOLD}.fato_aluno_ano f ON f.id_aluno = v.id_aluno AND f.ano_pede = 2025
WHERE v.prioridade = 'Alta'
ORDER BY v.n_sinais_risco DESC, v.inde"""),
    "associacao": ("Associação com INDE e IPV", "\nUNION ALL\n".join(
        f"SELECT '{n}' AS indicador, ROUND(CORR(inde, {c}), 2) AS com_inde, "
        f"{'NULL' if c == 'ipv' else f'ROUND(CORR(ipv, {c}), 2)'} AS com_ipv "
        f"FROM {GOLD}.fato_aluno_ano WHERE em_escopo_indicadores AND ano_pede = 2025"
        for n, c in [("IPP", "ipp"), ("IDA", "ida"), ("IEG", "ieg"), ("IPS", "ips"), ("IAA", "iaa"), ("IAN", "ian")])),
}

PCT = {"type": "number-percent", "decimalPlaces": {"type": "max", "places": 1}}
DEC = {"type": "number-plain", "decimalPlaces": {"type": "max", "places": 2}}
_n = 0


def _id(prefixo):
    global _n
    _n += 1
    return f"{prefixo}{_n:02d}"


def campo(expr):
    """'AVG:atraso' -> campo agregado; 'ano' -> dimensão."""
    if ":" in expr:
        f, c = expr.split(":")
        return {"name": f"{f.lower()}({c})", "expression": f"{f}(`{c}`)"}
    return {"name": expr, "expression": f"`{expr}`"}


def bloco(nome, ds, campos, spec, pos, bruto=False):
    vistos, fs = set(), []
    for c in campos:
        if c not in vistos:
            vistos.add(c)
            fs.append(campo(c))
    return {"widget": {"name": nome,
                       "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": fs, "disaggregated": bruto}}],
                       "spec": spec}, "position": dict(zip(("x", "y", "width", "height"), pos))}


def quadro(titulo, descricao=None):
    q = {"showTitle": True, "title": titulo}
    if descricao:
        q.update(showDescription=True, description=descricao)
    return q


def texto(linhas, pos):
    return {"widget": {"name": _id("texto"), "multilineTextboxSpec": {"lines": "\n\n".join(linhas).splitlines(keepends=True)}},
            "position": dict(zip(("x", "y", "width", "height"), pos))}


def kpi(titulo, ds, expr, fmt, pos, descricao=None):
    return bloco(_id("kpi"), ds, [expr], {"version": 2, "widgetType": "counter", "encodings": {
        "value": {"fieldName": campo(expr)["name"], "displayName": titulo, "format": fmt}},
        "frame": quadro(titulo, descricao)}, pos)


def grafico(tipo, titulo, ds, x, medidas, fmt, pos, cores, cor=None, descricao=None, horizontal=False, lado_a_lado=False, rotulo=True):
    """medidas = [(expressão, nome)]; `cor` = dimensão de série (então só uma medida)."""
    dim = {"fieldName": x[0], "displayName": x[1], "scale": {"type": "categorical"}}
    if len(medidas) == 1:
        m = {"fieldName": campo(medidas[0][0])["name"], "displayName": medidas[0][1], "format": fmt, "scale": {"type": "quantitative"}}
    else:
        m = {"fields": [{"fieldName": campo(e)["name"], "displayName": n} for e, n in medidas], "format": fmt,
             "scale": {"type": "quantitative"}}
    enc = {"x": m, "y": dim} if horizontal else {"x": dim, "y": m}
    campos = [x[0]] + [e for e, _ in medidas]
    if cor:
        enc["color"] = {"fieldName": cor[0], "displayName": cor[1], "scale": {"type": "categorical"}, "legend": {"position": "bottom"}}
        campos.append(cor[0])
    if rotulo:
        enc["label"] = {"show": True}
    spec = {"version": 3, "widgetType": tipo, "encodings": enc, "frame": quadro(titulo, descricao),
            "mark": {"colors": cores}}
    if lado_a_lado:
        spec["mark"]["layout"] = "group"
    return bloco(_id("graf"), ds, campos, spec, pos)


def filtro(titulo, coluna, datasets, pos):
    nome = _id("filtro")
    consultas, campos = [], []
    for ds in datasets:
        qn = f"{nome}_{ds}"
        consultas.append({"name": qn, "query": {"datasetName": ds, "fields": [{"name": coluna, "expression": f"`{coluna}`"}],
            "disaggregated": False}})
        campos.append({"fieldName": coluna, "displayName": titulo, "queryName": qn})
    return {"widget": {"name": nome, "queries": consultas, "spec": {
        "version": 2, "widgetType": "filter-multi-select", "encodings": {"fields": campos}, "frame": quadro(titulo)}},
        "position": dict(zip(("x", "y", "width", "height"), pos))}


def filtros(datasets, y):
    return [filtro("Segmento", "segmento", datasets, (0, y, 4, 2)), filtro("Gênero", "genero", datasets, (4, y, 4, 2)),
            filtro("Tipo de instituição", "tipo_instituicao", datasets, (8, y, 4, 2))]


def tabela(titulo, ds, colunas, pos, descricao=None):
    cols = [{"fieldName": c, "displayName": nome, **({"format": DEC} if tipo == "decimal" else {})} for c, nome, tipo in colunas]
    return bloco(_id("tab"), ds, [c for c, _, _ in colunas], {
        "version": 2, "widgetType": "table", "encodings": {"columns": cols}, "frame": quadro(titulo, descricao)}, pos, bruto=True)


def pagina(nome, titulo, itens):
    return {"name": nome, "displayName": titulo, "pageType": "PAGE_TYPE_CANVAS", "layoutVersion": "GRID_V1", "layout": itens}


C = CORES
PAGINAS = [
    pagina("visao_geral", "1. Visão executiva", [
        texto(["# Passos Mágicos: como estão nossos alunos e onde agir",
               "O INDE médio quase não muda, mas o **desempenho caiu dois anos seguidos nos Anos Iniciais**. "
               "Comece pelos alunos em **prioridade Alta** (página 4)."], (0, 0, 12, 2)),
        *filtros(["base", "atual", "transicao"], 2),
        kpi("Alunos avaliados em 2025", "atual", "COUNT:id_aluno", {"type": "number-plain"}, (0, 4, 2, 3)),
        kpi("INDE médio 2025", "atual", "AVG:inde", DEC, (2, 4, 2, 3)),
        kpi("IDA médio 2025", "atual", "AVG:ida", DEC, (4, 4, 2, 3)),
        kpi("IEG médio 2025", "atual", "AVG:ieg", DEC, (6, 4, 2, 3)),
        kpi("Em atraso em 2025 (oficial)", "atual", "AVG:atraso", PCT, (8, 4, 2, 3)),
        kpi("Alunos em prioridade Alta", "atual", "SUM:qtd_alta", {"type": "number-plain"}, (10, 4, 2, 3)),
        grafico("line", "INDE quase parado e desempenho em queda", "base", ("ano", "Ano"),
                [("AVG:inde", "INDE oficial"), ("AVG:inde_ajustado", "INDE ajustado"), ("AVG:ieg", "IEG (engajamento)"), ("AVG:ida", "IDA (desempenho)")], DEC,
                (0, 7, 6, 6), [C["azul"], C["cinza"], C["verde"], C["vermelho"]],
                descricao="Ajustado: não conta como zero quem não respondeu à autoavaliação (20% em 2023)."),
        grafico("bar", "Distribuição das Pedras por ano", "base", ("ano", "Ano"),
                [("AVG:quartzo", "Quartzo"), ("AVG:agata", "Ágata"), ("AVG:ametista", "Ametista"), ("AVG:topazio", "Topázio")], PCT,
                (6, 7, 6, 6), CORES_PEDRA),
        grafico("bar", "Mas, entre os mesmos alunos, mais caíram do que subiram de Pedra em 2025", "transicao", ("periodo", "Período"),
                [("AVG:subiu", "Subiu de Pedra"), ("AVG:caiu", "Caiu de Pedra")], PCT, (0, 13, 12, 5), [C["verde"], C["vermelho"]],
                descricao="Só alunos presentes nos dois anos, pela Pedra ajustada (sem o efeito de quem não respondeu à autoavaliação).", lado_a_lado=True),
    ]),
    pagina("nivel_desempenho", "2. Nível e desempenho", [
        texto(["# Nível (IAN) e desempenho (IDA)",
               "A alta do atraso em 2025 vem da **mudança na régua de fases**. A queda do IDA nos Anos Iniciais é **consistente**."], (0, 0, 12, 2)),
        *filtros(["base", "atual", "transicao"], 2),
        grafico("line", "Alunos em atraso: régua oficial x régua única de 2024", "base", ("ano", "Ano"),
                [("AVG:atraso", "Oficial"), ("AVG:atraso_regua", "Régua 2024 (estimativa)")], PCT, (0, 4, 6, 6), [C["vermelho"], C["azul"]],
                descricao="Até 2024 uma fase cobria até 2 anos escolares; em 2025, só 1."),
        grafico("bar", "Níveis de defasagem por ano (oficial)", "base", ("ano", "Ano"),
                [("AVG:severa", "Severa"), ("AVG:moderada", "Moderada"), ("AVG:em_fase", "Em fase"), ("AVG:adiantado", "Adiantado")], PCT,
                (6, 4, 6, 6), [C["vermelho"], C["ambar"], C["cinza"], C["verde"]]),
        grafico("line", "IDA médio por segmento", "base", ("ano", "Ano"), [("AVG:ida", "IDA médio")], DEC, (0, 10, 6, 6),
                [C["verde"], C["vermelho"], C["roxo"], C["azul"]], cor=("segmento", "Segmento"), rotulo=False),
        grafico("bar", "Variação do IDA dos mesmos alunos", "transicao", ("periodo", "Período"), [("AVG:delta_ida", "Variação do IDA")], DEC,
                (6, 10, 6, 6), [C["verde"], C["vermelho"], C["roxo"], C["azul"]], cor=("segmento", "Segmento no ano inicial"), lado_a_lado=True,
                descricao="Negativo = piorou. Ensino Médio tem poucos alunos: leia com cautela."),
        grafico("bar", "Fases com mais alunos em atraso em 2025 (oficial)", "atual", ("fase_nome", "Fase"), [("AVG:atraso", "% em atraso")], PCT,
                (0, 16, 12, 5), [C["ambar"]]),
    ]),
    pagina("engajamento_fatores", "3. Engajamento e fatores", [
        texto(["# O que anda junto com bons resultados",
               "**Engajamento** é o sinal mais útil: acompanha o desempenho e antecede a saída. A autoavaliação diz pouco sobre a nota."], (0, 0, 12, 2)),
        *filtros(["base"], 2),
        filtro("Ano", "ano", ["base"], (0, 4, 12, 2)),
        grafico("bar", "Quanto maior o engajamento, maior o IDA e o IPV", "base", ("faixa_ieg", "Faixa de IEG"),
                [("AVG:ida", "IDA médio"), ("AVG:ipv", "IPV médio")], DEC, (0, 6, 6, 6), [C["azul"], C["verde"]], lado_a_lado=True),
        grafico("bar", "Engajamento baixo antecede a saída", "base", ("faixa_ieg", "Faixa de IEG"),
                [("AVG:permanece", "% que permanece no ano seguinte")], PCT, (6, 6, 6, 6), [C["verde"]],
                descricao="Anos Iniciais e Finais, 2022 a 2024. Sem dados para 2025."),
        grafico("bar", "Associação de cada indicador com INDE e IPV em 2025", "associacao", ("indicador", "Indicador"),
                [("MAX:com_inde", "Com o INDE"), ("MAX:com_ipv", "Com o IPV")], DEC, (0, 12, 6, 6), [C["azul"], C["ambar"]], lado_a_lado=True,
                descricao="Correlação de Pearson (0 a 1). Não reage aos filtros."),
        grafico("bar", "Alunos que se avaliam bem (IAA 8+) com IDA abaixo de 5", "base", ("ano", "Ano"),
                [("AVG:ve_bem_ida_baixo", "% dos alunos")], PCT, (6, 12, 6, 6), [C["roxo"]], descricao="Só quem respondeu à autoavaliação."),
        grafico("bar", "Alunos com IPS abaixo de 5", "base", ("ano", "Ano"), [("AVG:ips_baixo", "% dos alunos")], PCT, (0, 18, 6, 5), [C["cinza"]],
                descricao="O salto de 2023 sugere mudança de critério de avaliação."),
        grafico("bar", "IPP médio por situação de nível (IAN)", "base", ("situacao_nivel", "Situação"), [("AVG:ipp", "IPP médio")], DEC,
                (6, 18, 6, 5), [C["ambar"]], descricao="Quanto maior o atraso, menor o IPP. Sem dados de IPP em 2022."),
    ]),
    pagina("prioridade", "4. Quem acompanhar agora", [
        texto(["# Prioridade de acompanhamento",
               "Um ponto por sinal: **IEG < 8, IDA < 5, IPV < 6,5 e atraso de fase**. Alta = 3 ou 4 sinais. "
               "É uma triagem para orientar a conversa, não um diagnóstico."], (0, 0, 12, 2)),
        *filtros(["atual", "risco", "lista"], 2),
        kpi("Alunos em prioridade Alta", "atual", "SUM:qtd_alta", {"type": "number-plain"}, (0, 4, 4, 3)),
        kpi("% dos alunos de 2025", "atual", "AVG:prioridade_alta", PCT, (0, 7, 4, 3)),
        grafico("bar", "Quanto mais sinais, pior o ano seguinte", "risco", ("sinais", "Número de sinais"),
                [("AVG:desfecho", "% que saiu ou ficou em Quartzo")], PCT, (4, 4, 8, 6), [C["vermelho"]],
                descricao="Histórico 2022 a 2024, Anos Iniciais e Finais."),
        grafico("bar", "Prioridade Alta por segmento em 2025", "atual", ("segmento", "Segmento"), [("SUM:qtd_alta", "Alunos")],
                {"type": "number-plain"}, (0, 10, 12, 4), [C["vermelho"]], horizontal=True),
        tabela("Lista de prioridade Alta em 2025", "lista", [
            ("id_aluno", "Aluno", "string"), ("segmento", "Segmento", "string"), ("fase_nome", "Fase", "string"), ("turma", "Turma", "string"),
            ("sinais", "Sinais", "string"), ("n_sinais_risco", "Nº de sinais", "integer"), ("inde", "INDE", "decimal"), ("ida", "IDA", "decimal"),
            ("ieg", "IEG", "decimal"), ("ipv", "IPV", "decimal")], (0, 14, 12, 9), "Códigos anonimizados. Uso restrito à equipe pedagógica."),
    ]),
]

TEMA = {
    "canvasBackgroundColor": {"light": "#F5F7FA", "dark": "#16202B"}, "widgetBackgroundColor": {"light": "#FFFFFF", "dark": "#1E2B38"},
    "widgetBorderColor": {"light": "#FFFFFF", "dark": "#1E2B38"}, "fontColor": {"light": "#1B2A3A", "dark": "#E8ECF0"},
    "selectionColor": {"light": "#1F4E79", "dark": "#8ACAFF"}, "visualizationColors": list(CORES.values()), "widgetHeaderAlignment": "LEFT"}

painel = {"datasets": [{"name": k, "displayName": n, "queryLines": [l + "\n" for l in q.split("\n")]} for k, (n, q) in DATASETS.items()],
          "pages": PAGINAS, "uiSettings": {"theme": TEMA, "genieSpace": {"isEnabled": True, "enablementMode": "ENABLED"}}}

if __name__ == "__main__":
    destino = RAIZ / "dashboard" / "passos_magicos.lvdash.json"
    destino.write_text(json.dumps(painel, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ok: {destino.relative_to(RAIZ)} ({len(PAGINAS)} páginas, {len(DATASETS)} conjuntos de dados)")
