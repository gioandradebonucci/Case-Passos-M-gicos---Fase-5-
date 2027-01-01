# Databricks notebook source
# MAGIC %md
# MAGIC # 08 - Cria (ou atualiza) e publica o AI/BI Dashboard
# MAGIC
# MAGIC Lê `dashboard/passos_magicos.lvdash.json`, aponta para o catálogo em uso e liga o painel ao Genie criado no notebook 07.
# MAGIC
# MAGIC **Alternativa manual:** *Dashboards > Create dashboard > Import dashboard from file* com o mesmo arquivo.

# COMMAND ----------

# MAGIC %run ./_config

# COMMAND ----------

# MAGIC %run ./_publicacao

# COMMAND ----------

TITULO = "Passos Mágicos - Painel executivo"
with open("../dashboard/passos_magicos.lvdash.json", encoding="utf-8") as arquivo:
    painel = json.loads(arquivo.read().replace("workspace.passos_gold", schema_qualificado(SCHEMA_GOLD)))

genie_id = ler_artefato("genie")
if genie_id:
    painel["uiSettings"]["genieSpace"]["overrideId"] = genie_id


def publicar_painel(definicao):
    corpo = {"display_name": TITULO, "warehouse_id": warehouse_id(),
             "serialized_dashboard": json.dumps(definicao, ensure_ascii=False)}
    existente = ler_artefato("dashboard")
    if existente:
        try:
            api("PATCH", f"/api/2.0/lakeview/dashboards/{existente}", corpo)
            return existente
        except Exception as erro:
            if not nao_encontrado(erro):
                raise
            print("O painel anterior foi apagado; criando um novo.")
    return api("POST", "/api/2.0/lakeview/dashboards", corpo)["dashboard_id"]


try:
    dashboard_id = publicar_painel(painel)
except Exception as erro:
    print(f"[!] A API recusou a ligação automática com o Genie: {erro}\nPublicando sem ela (ligue em Settings > Genie).")
    painel["uiSettings"].pop("genieSpace", None)
    dashboard_id = publicar_painel(painel)

# embed_credentials: quem abre o painel lê os dados com a permissão de quem publicou. Troque para False se cada pessoa deve usar a própria.
api("POST", f"/api/2.0/lakeview/dashboards/{dashboard_id}/published", {"embed_credentials": True, "warehouse_id": warehouse_id()})
url = f"{host()}/dashboardsv3/{dashboard_id}/published"
salvar_artefato("dashboard", dashboard_id, url)
print(f"[ok] Dashboard publicado: {url}")
