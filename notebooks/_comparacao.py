# Databricks notebook source
# MAGIC %md
# MAGIC # Comparação entre a resposta do Genie e o SQL de referência
# MAGIC Funções puras, testadas em `tests/test_comparacao.py`.

# COMMAND ----------

import re
from decimal import Decimal


def consulta_de_leitura(sql):
    """Tira comentários, parênteses e ';' das pontas e recusa o que não for SELECT ou WITH."""
    limpo = re.sub(r"^(\s|--[^\n]*(\n|$)|/\*.*?\*/)+", "", sql or "", flags=re.S).rstrip().rstrip(";")
    if not re.match(r"\(*\s*(select|with)\b", limpo, flags=re.I):
        raise ValueError(f"Só consultas de leitura são executadas. Início do SQL recebido: {(sql or '')[:80]!r}")
    return limpo


def _numeros(linhas, colunas=None):
    saida = []
    for linha in linhas:
        for nome, v in linha.items():
            if (colunas is None or nome in colunas) and isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
                saida.append(float(v))
    return saida


def _equivale(esperado, obtido, tolerancia=0.06):
    """Aceita arredondamento. Aceita 0,58 no lugar de 58,1 quando o valor esperado é um percentual."""
    if float(esperado).is_integer() and esperado > 1:            # contagens: exato
        return abs(esperado - obtido) < 1e-9 or abs(esperado - 100 * obtido) < tolerancia
    if abs(esperado) <= 1:                                       # correlações e frações
        return abs(esperado - obtido) <= 0.006
    return abs(esperado - obtido) <= tolerancia or (0 <= obtido <= 1 and abs(esperado - 100 * obtido) <= 0.5)


def avaliar(teste, referencia, resultado, sql_genie, erro=None):
    """Devolve (veredito, detalhe)."""
    if erro and not (teste["tipo"] == "limite" and sql_genie):
        return "Erro", erro
    if teste["tipo"] == "limite":                                # o que vale é o texto; falha no SQL vira observação
        usou = "gerou uma consulta" if sql_genie else "não gerou consulta"
        return "Revisar texto", f"O Genie {usou}. Esperado: {teste['esperado']}" + (f" Observação: o SQL não pôde ser conferido ({erro})" if erro else "")
    if not sql_genie:
        return "Sem resposta", "O Genie não gerou SQL para uma pergunta que os dados respondem."
    obtidos, faltando = _numeros(resultado), []
    esperados = _numeros(referencia, teste["conferir"])
    restantes = list(obtidos)
    for e in esperados:
        achou = next((o for o in restantes if _equivale(e, o)), None)
        if achou is None:
            faltando.append(e)
        else:
            restantes.remove(achou)                              # cada valor do Genie só conta uma vez
    ok = len(esperados) - len(faltando)
    if not faltando:
        return "Convergente", f"{ok} de {len(esperados)} valores conferem."
    lista = ", ".join(f"{v:g}".replace(".", ",") for v in faltando)
    return ("Parcial" if ok else "Divergente"), f"{ok} de {len(esperados)} valores conferem. Não encontrados: {lista}."


def relatorio(rodada, momento, linhas):
    """Registro em Markdown. `linhas` segue a ordem das colunas de genie_validacao."""
    out = [f"# Validação do Genie - rodada {rodada}", "", f"Executado em {momento:%d/%m/%Y %H:%M} (UTC).", "",
           "| Teste | Pergunta | Veredito | Detalhe |", "|---|---|---|---|"]
    out += [f"| {l[2]} | {l[5]} | {l[11]} | {l[12]} |" for l in linhas]
    for l in linhas:
        out += ["", f"## {l[2]}. {l[5]}", "", f"**Veredito:** {l[11]}. {l[12]}", "", "**SQL de referência**", "```sql", l[6], "```",
                f"Resultado: `{l[7]}`", "", "**SQL do Genie**", "```sql", l[8] or "-- nenhum SQL gerado", "```", f"Resultado: `{l[9]}`", "",
                "**Texto do Genie**", "", "> " + (l[10] or "(vazio)").replace("\n", "\n> "), "", "**Análise da divergência e ajuste feito:** _preencher_"]
    return "\n".join(out) + "\n"
