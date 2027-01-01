"""Testes da comparação Genie x SQL. Uso: python tests/test_comparacao.py"""
from pathlib import Path

fonte = (Path(__file__).resolve().parents[1] / "notebooks" / "_comparacao.py").read_text(encoding="utf-8")
ns = {}
exec(compile(fonte, "_comparacao.py", "exec"), ns)
avaliar = ns["avaliar"]
T = {"tipo": "numerica", "conferir": ["pct", "n"]}
REF = [{"ano": 2024, "pct": 50.7, "n": 116}, {"ano": 2025, "pct": 58.1, "n": 49}]


def v(resultado, sql="SELECT 1", teste=T, erro=None):
    return avaliar(teste, REF, resultado, sql, erro)[0]


assert v([{"a": 50.66, "b": 116}, {"a": 58.1, "b": 49}]) == "Convergente"           # arredondamento
assert v([{"a": 0.507, "b": 116}, {"a": 0.581, "b": 49}]) == "Convergente"          # fração no lugar de %
assert v([{"a": 50.7, "b": 117}, {"a": 58.1, "b": 49}]) == "Parcial"                # contagem errada por 1
assert v([{"a": 33.4, "b": 1}]) == "Divergente"
assert v([], sql=None) == "Sem resposta"
assert v([], erro="falhou") == "Erro"
assert v([], sql=None, teste={"tipo": "limite", "esperado": "x"}, erro="falhou") == "Erro"
assert v([], teste={"tipo": "limite", "esperado": "x"}, erro="falhou") == "Revisar texto"   # há texto para ler
leitura = ns["consulta_de_leitura"]
assert leitura("-- IPV em 2024\n/* x */ SELECT 1;") == "SELECT 1" and leitura("(SELECT 1)") and leitura("WITH a AS (SELECT 1) SELECT * FROM a")
for proibido in ("DROP TABLE x", "-- select\nDELETE FROM x", "", None):
    try:
        leitura(proibido)
    except ValueError:
        continue
    raise AssertionError(f"aceitou: {proibido}")
assert v([], teste={"tipo": "limite", "esperado": "x"}) == "Revisar texto"
corr = {"tipo": "numerica", "conferir": ["r"]}
assert avaliar(corr, [{"r": 0.61}], [{"r": 0.6132}], "s")[0] == "Convergente"
assert avaliar(corr, [{"r": 0.61}], [{"r": 0.58}], "s")[0] == "Divergente"          # correlação exige precisão
rep = avaliar(corr, [{"r": 0.61}, {"r": 0.61}], [{"r": 0.61}], "s")[0]
assert rep == "Parcial"                                                             # valor não conta duas vezes
print("ok: comparação do Genie")
