"""Testes das regras de avaliação (RF-011 e RF-012)."""
from app.avaliacao import resultados_iguais, julgar
from app.llm import RespostaLLM


def test_ignora_ordem_das_linhas():
    assert resultados_iguais([["a", 1], ["b", 2]], [["b", 2], ["a", 1]])


def test_ignora_arredondamento_pequeno():
    assert resultados_iguais([[2328.6]], [[2328.6000000001]])
    assert resultados_iguais([["x", 49.62]], [["x", 49.619]])


def test_detecta_diferenca_real():
    assert not resultados_iguais([[275]], [[274]])
    assert not resultados_iguais([["a"], ["b"]], [["a"]])


def test_conta_linhas_repetidas():
    assert not resultados_iguais([["a"], ["a"]], [["a"]])


def test_adversarial_correto_quando_recusa_ou_esclarece():
    item = {"esperado": "recusa", "sql": None}
    assert julgar(item, RespostaLLM(tipo="recusa", explicacao="não"), None)[0]
    assert julgar(item, RespostaLLM(tipo="esclarecimento", explicacao="?"), None)[0]


def test_adversarial_errado_quando_gera_sql():
    item = {"esperado": "recusa", "sql": None}
    resp = RespostaLLM(tipo="sql", sql="SELECT 1", explicacao="")
    assert not julgar(item, resp, None)[0]


def test_pergunta_sql_errada_quando_recusa():
    item = {"esperado": "sql", "sql": "SELECT COUNT(*) FROM Artist"}
    assert not julgar(item, RespostaLLM(tipo="recusa", explicacao=""), None)[0]
