"""Confere, em Spark local, tudo que será publicado: SQL e campos do dashboard, SQL do Genie e regras do pacote da API."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def checar(spark, carregar):
    local = lambda s: s.replace("workspace.passos_gold", "passos_gold").replace("{G}", "passos_gold")
    # 1. Dashboard: cada conjunto roda e cada campo de cada visual existe e agrega
    painel = json.loads((RAIZ / "dashboard" / "passos_magicos.lvdash.json").read_text(encoding="utf-8"))
    for d in painel["datasets"]:
        spark.sql(local("".join(d["queryLines"]))).createOrReplaceTempView(f"ds_{d['name']}")
    visuais, nomes = 0, set()
    for pg in painel["pages"]:
        ocupado = set()
        assert pg["layoutVersion"] == "GRID_V1"
        for item in pg["layout"]:
            wd, pos = item["widget"], item["position"]
            assert wd["name"] not in nomes, f"nome repetido: {wd['name']}"
            nomes.add(wd["name"])
            celulas = {(x, y) for x in range(pos["x"], pos["x"] + pos["width"]) for y in range(pos["y"], pos["y"] + pos["height"])}
            assert not celulas & ocupado and pos["x"] + pos["width"] <= 12, f"sobreposição em {pg['name']}/{wd['name']}"
            ocupado |= celulas
            for q in wd.get("queries", []):
                campos = q["query"]["fields"]
                dims = [c["expression"] for c in campos if "(" not in c["expression"]]
                sql = f"SELECT {', '.join(c['expression'] + ' AS `' + c['name'] + '`' for c in campos)} FROM ds_{q['query']['datasetName']}"
                if dims and not q["query"]["disaggregated"]:
                    sql += f" GROUP BY {', '.join(dims)}"
                linhas = spark.sql(sql).collect()
                assert linhas and any(v is not None for v in linhas[0]), f"visual vazio: {wd['name']}"
                visuais += 1
        largura = max(x for x, _ in ocupado) + 1, max(y for _, y in ocupado) + 1
        assert largura[0] == 12 and len(ocupado) == largura[0] * largura[1], f"espaço vazio na página {pg['name']}"
    print(f"[ok] dashboard: {len(painel['datasets'])} conjuntos e {visuais} consultas de visuais/filtros")

    # 2. Genie: SQL de exemplos, medidas, filtros e testes roda; pacote segue as regras da API
    ns = {}
    for arq in ("_genie_config.py", "_comparacao.py"):
        exec(compile(carregar(arq), arq, "exec"), ns)
    for p, s in ns["GENIE_EXEMPLOS"]:
        assert spark.sql(local(s)).count() > 0, p
    for _, _, s, _ in ns["GENIE_MEDIDAS"]:
        spark.sql(f"SELECT {s} FROM passos_gold.fato_aluno_ano").collect()
    for _, s, _ in ns["GENIE_FILTROS"]:
        assert spark.sql(f"SELECT 1 FROM passos_gold.fato_aluno_ano WHERE {s}").count() > 0, s
    referencia = []
    for t in ns["GENIE_TESTES"]:
        linhas = [r.asDict() for r in spark.sql(local(t["sql"])).collect()]
        veredito, _ = ns["avaliar"](t, linhas, linhas, t["sql"])
        assert veredito == ("Convergente" if t["tipo"] == "numerica" else "Revisar texto"), (t["id"], veredito)
        referencia.append((t, linhas))
    pacote = ns["montar_espaco_genie"]("workspace.passos_gold")
    ids = []
    def percorrer(o):
        if isinstance(o, dict):
            if "id" in o:
                ids.append(o["id"])
            for v in o.values():
                percorrer(v)
        elif isinstance(o, list):
            lista = [x["id"] for x in o if isinstance(x, dict) and "id" in x]
            assert lista == sorted(lista), "ids fora de ordem"
            for v in o:
                percorrer(v)
    percorrer(pacote)
    assert len(ids) == len(set(ids)) and all(len(i) == 32 for i in ids), "ids inválidos"
    for tb in pacote["data_sources"]["tables"]:
        existentes = set(spark.table(local(tb["identifier"])).columns)
        assert all(c["column_name"] in existentes for c in tb.get("column_configs", [])), tb["identifier"]
    for s in ns["GENIE_SUGERIDAS"] + [p for p, _ in ns["GENIE_EXEMPLOS"]]:
        assert s not in [t["pergunta"] for t in ns["GENIE_TESTES"]], "pergunta de teste vazou para os exemplos"
    print(f"[ok] genie: {len(ns['GENIE_EXEMPLOS'])} exemplos, {len(ns['GENIE_MEDIDAS'])} medidas e {len(referencia)} testes de referência")
    return referencia
