"""Gera docs/dicionario_camada_analitica.md a partir de notebooks/_semantica.py.

Assim a documentação e os comentários gravados no Unity Catalog saem da mesma fonte.
Uso: python scripts/gerar_dicionario.py
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
codigo = "\n".join(l for l in (RAIZ / "notebooks" / "_semantica.py").read_text(encoding="utf-8").splitlines()
                   if not l.strip().startswith(("# MAGIC", "# COMMAND", "# Databricks")))
ns = {}
exec(codigo, ns)

TABELAS = [
    ("passos_gold.fato_aluno_ano", "gold.fato_aluno_ano", {**ns["COL_ALUNO_ANO"], **ns["COL_GOLD_EXTRA"]}),
    ("passos_gold.fato_transicao_anual", "gold.fato_transicao_anual", ns["COL_TRANSICAO"]),
    ("passos_gold.dim_fase", "gold.dim_fase", ns["COL_DIM_FASE"]),
    ("passos_gold.dim_indicador", "gold.dim_indicador", ns["COL_DIM_INDICADOR"]),
    ("passos_silver.aluno_ano", "silver.aluno_ano", ns["COL_ALUNO_ANO"]),
    ("passos_silver.crosswalk_ra_2025", "silver.crosswalk_ra_2025", ns["COL_CROSSWALK"]),
    ("passos_silver.historico_pedra", "silver.historico_pedra", ns["COL_HISTORICO"]),
    ("passos_silver.recomendacao_avaliador", "silver.recomendacao_avaliador", ns["COL_RECOMENDACAO"]),
]


def esc(t):
    return str(t if t is not None else "").replace("|", "\\|").replace("\n", " ")


out = ["# Dicionário da camada analítica", "",
       "> Gerado automaticamente por `scripts/gerar_dicionario.py` a partir de `notebooks/_semantica.py`. "
       "Não edite à mão: altere `_semantica.py` e rode o script.", "",
       "## Sumário", ""]
for nome, chave, _ in TABELAS:
    out.append(f"- [`{nome}`](#{nome.replace('.', '').replace('_', '_')}) - {ns['DESCRICOES_TABELAS'][chave]}")
out += ["- [`passos_gold.vw_*`](#views) - views agregadas", "- [Indicadores](#indicadores)",
        "- [Equivalência de fases](#equivalência-de-fases)", ""]

for nome, chave, cols in TABELAS:
    out += [f"## {nome}", "", ns["DESCRICOES_TABELAS"][chave], "", "| Coluna | Descrição |", "|---|---|"]
    out += [f"| `{c}` | {esc(d)} |" for c, d in cols.items()]
    out.append("")

out += ["## Views", "",
        "Todas em `passos_gold`, filtrando `em_escopo_indicadores = true` (exceto a de permanência).", "",
        "| View | Conteúdo |", "|---|---|",
        "| `vw_resumo_ano` | KPIs por ano: alunos, médias dos indicadores, % defasagem severa/moderada, % Quartzo/Topázio, % ingressantes |",
        "| `vw_indicadores_ano_segmento` | Médias dos indicadores por ano e segmento |",
        "| `vw_distribuicao_pedra` | Alunos e % por Pedra, ano e segmento |",
        "| `vw_distribuicao_defasagem` | Alunos e % por faixa de defasagem, ano e segmento |",
        "| `vw_prioridade_2025` | Alunos de 2025 com a prioridade de acompanhamento e os sinais que a explicam |",
        "| `vw_permanencia_anual` | % de alunos que aparecem no ano seguinte, por segmento |", ""]

out += ["## Indicadores", "", "| Sigla | Nome | Dimensão | Fórmula | Peso INDE (padrão / Casa Mágica) | Anos | Observações |",
        "|---|---|---|---|---|---|---|"]
for i in ns["INDICADORES"]:
    pesos = f"{esc(i['peso_inde_padrao'])} / {esc(i['peso_inde_casa_magica'])}"
    out.append(f"| {i['sigla']} | {esc(i['nome'])} | {i['dimensao']} | {esc(i['formula'])} | {pesos} | {i['anos']} | {esc(i['observacoes'])} |")
out += ["", "Pedra (cortes observados nos dados): INDE <= 6 Quartzo; 6-7 Ágata; 7-8 Ametista; >= 8 Topázio. "
        "O dicionário antigo da FIAP traz outros cortes (5,506 / 6,868 / 8,230), que não correspondem aos dados 2022-2025.", ""]

out += ["## Equivalência de fases", "",
        "| Esquema | Fase | Casa Mágica | Fase equivalente 2025 | Ano escolar | Segmento |", "|---|---|---|---|---|---|"]
for r in ns["linhas_dim_fase"]():
    eq = (f"{r['nivel_2025_min']}" if r["nivel_2025_min"] == r["nivel_2025_max"]
          else f"{r['nivel_2025_min']} e {r['nivel_2025_max']}")
    out.append(f"| {r['esquema_fase']} | {r['fase_nome']} | {'sim' if r['casa_magica'] else ''} | {eq} | "
               f"{r['ano_escolar_rotulo']} | {r['segmento']} |")
out.append("")

destino = RAIZ / "docs" / "dicionario_camada_analitica.md"
destino.parent.mkdir(exist_ok=True)
destino.write_text("\n".join(out), encoding="utf-8")
print(f"ok: {destino}")
