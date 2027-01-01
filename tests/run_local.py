"""Executa os notebooks da pasta notebooks/ localmente, com PySpark, para testar a lógica.

Os notebooks 07 a 09 usam a API do Databricks e só rodam lá; aqui conferimos o conteúdo que eles publicam.

Uso:
    pip install pyspark==4.0.1 pandas openpyxl
    PASSOS_XLSX="/caminho/BASE DE DADOS PEDE - DATATHON.xlsx" python tests/run_local.py [00 01 02 ...]

Os comandos mágicos do Databricks são tratados assim:
  * `# MAGIC %run ./x` -> executa notebooks/x.py no mesmo namespace;
  * demais linhas `# MAGIC` (markdown, %pip) -> ignoradas.
As tabelas são gravadas em parquet em tests/_spark_warehouse, recriado a cada execução. Por isso, ao escolher notebooks,
inclua os anteriores (ex.: 00 01 02 03).
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NB = RAIZ / "notebooks"


def carregar(nome):
    texto = (NB / nome).read_text(encoding="utf-8")
    linhas = []
    for ln in texto.splitlines():
        s = ln.strip()
        if s.startswith("# MAGIC %run"):
            alvo = s.split("%run", 1)[1].strip().replace("./", "")
            linhas.append(f"exec(compile(_carregar('{alvo}.py'), '{alvo}.py', 'exec'), globals())")
        elif s.startswith("# MAGIC") or s.startswith("# COMMAND") or s.startswith("# Databricks notebook"):
            continue
        else:
            linhas.append(ln)
    return "\n".join(linhas)


def main():
    from pyspark.sql import SparkSession

    warehouse = RAIZ / "tests" / "_spark_warehouse"
    shutil.rmtree(warehouse, ignore_errors=True)          # cada execução começa do zero
    spark = (SparkSession.builder.master("local[2]")
             .appName("passos-local")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "4")
             .config("spark.sql.warehouse.dir", str(warehouse))
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    def display(df, *a, **k):
        df.show(30, truncate=False)

    pedidos = sys.argv[1:] or ["00", "01", "02", "03", "04", "05", "06"]
    arquivos = sorted(p.name for p in NB.glob("[0-9][0-9]_*.py"))
    for prefixo in pedidos:
        nome = next(a for a in arquivos if a.startswith(prefixo))
        print(f"\n{'=' * 70}\n>>> {nome}\n{'=' * 70}")
        t0 = time.time()
        ns = {"spark": spark, "display": display, "_carregar": carregar, "__name__": "__main__"}
        exec(compile(carregar(nome), nome, "exec"), ns)
        print(f"<<< {nome} ok em {time.time() - t0:.1f}s")

    if not sys.argv[1:]:                                   # execução completa: confere também o que será publicado
        from checar_painel_e_genie import checar
        referencia = checar(spark, carregar)
        destino = os.environ.get("PASSOS_EVIDENCIAS")
        if destino:
            spark.table("passos_gold.dq_resultados").drop("executado_em").toPandas().to_csv(
                RAIZ / "docs/evidencias/dq_resultados_execucao_local.csv", index=False)
            with open(RAIZ / "docs/evidencias/contagens_tabelas_execucao_local.csv", "w", encoding="utf-8") as f:
                f.write("tabela,linhas\n")
                for esquema in ("passos_bronze", "passos_silver", "passos_gold"):
                    for t in sorted(t.name for t in spark.catalog.listTables(esquema) if t.database):
                        f.write(f"{esquema}.{t},{spark.table(f'{esquema}.{t}').count()}\n")
            with open(RAIZ / "docs/evidencias/genie_referencia.json", "w", encoding="utf-8") as f:
                json.dump([{"teste": t["id"], "pergunta": t["pergunta"], "referencia": r} for t, r in referencia], f,
                          ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    os.chdir(RAIZ)
    main()
