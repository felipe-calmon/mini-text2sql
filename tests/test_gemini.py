"""Testes do provedor Gemini com um servidor HTTP falso (RF-016, RF-017)."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import llm, main
from app.llm import FalhaLLM, GeradorGemini


def _resposta_gemini(texto, pensamento=False):
    partes = [{"text": "pensando...", "thought": True}] if pensamento else []
    partes.append({"text": texto})
    return {"candidates": [{"content": {"role": "model", "parts": partes}, "finishReason": "STOP"}]}


def _gerador(respostas, chamadas=None, esperas=None):
    """Cria um GeradorGemini cujo HTTP devolve as respostas da lista, em ordem."""
    fila = list(respostas)

    def tratar(req: httpx.Request):
        if chamadas is not None:
            chamadas.append(req)
        status, corpo = fila.pop(0)
        return httpx.Response(status, json=corpo)

    dormidas = esperas if esperas is not None else []
    return GeradorGemini(chave="AIzaTeste-chave-falsa-1234567890",
                         transporte=httpx.MockTransport(tratar),
                         dormir=dormidas.append)


def test_monta_a_requisicao_certa():
    chamadas = []
    g = _gerador([(200, _resposta_gemini('{"tipo": "sql", "sql": "SELECT 1", "explicacao": "x"}'))], chamadas)
    g.gerar("quantos artistas?")
    req = chamadas[0]
    assert req.url.path == "/v1beta/models/gemini-flash-latest:generateContent"
    assert req.headers["x-goog-api-key"] == "AIzaTeste-chave-falsa-1234567890"
    corpo = json.loads(req.content)
    assert "REGRAS" in corpo["systemInstruction"]["parts"][0]["text"]
    assert corpo["contents"][0]["parts"][0]["text"] == "Pergunta: quantos artistas?"
    assert corpo["generationConfig"]["responseMimeType"] == "application/json"


def test_ignora_partes_de_pensamento():
    g = _gerador([(200, _resposta_gemini('{"tipo": "recusa", "sql": null, "explicacao": "não"}', pensamento=True))])
    assert g.gerar("apague tudo").tipo == "recusa"


def test_chave_invalida():
    erro = {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.",
                      "status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}
    with pytest.raises(FalhaLLM, match="chave do Gemini foi recusada"):
        _gerador([(400, erro)]).gerar("oi")


def test_cota_tenta_de_novo_e_depois_funciona():
    cota = {"error": {"code": 429, "message": "Resource has been exhausted", "status": "RESOURCE_EXHAUSTED"}}
    dormidas = []
    g = _gerador([(429, cota), (429, cota),
                  (200, _resposta_gemini('{"tipo": "sql", "sql": "SELECT 1", "explicacao": "x"}'))],
                 esperas=dormidas)
    assert g.gerar("oi").tipo == "sql"
    assert dormidas == [10, 20]


def test_cota_esgotada_de_vez():
    cota = {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}}
    with pytest.raises(FalhaLLM, match="cota gratuita"):
        _gerador([(429, cota)] * 4).gerar("oi")


def test_resposta_bloqueada_sem_candidatos():
    with pytest.raises(FalhaLLM):
        _gerador([(200, {"promptFeedback": {"blockReason": "SAFETY"}})]).gerar("oi")


def test_pergunta_pela_api_com_gemini(monkeypatch):
    g = _gerador([(200, _resposta_gemini('{"tipo": "sql", "sql": "SELECT COUNT(*) FROM Artist", '
                                         '"explicacao": "Conta os artistas."}'))])
    monkeypatch.setattr(main, "GERADOR", g)
    r = TestClient(main.app).post("/api/perguntar", json={"pergunta": "quantos artistas?"}).json()
    assert r["tipo"] == "sql" and r["linhas"] == [[275]]


@pytest.mark.parametrize("ambiente,esperado", [
    ({}, "simulado"),
    ({"GEMINI_API_KEY": "AIzaAbcdefghijklmnopqrstuvwxyz"}, "gemini"),
    ({"ANTHROPIC_API_KEY": "sk-ant-api03-abcdefghijklmnopqrstu"}, "claude"),
    ({"GEMINI_API_KEY": "AIzaAbcdefghijklmnopqrstuvwxyz",
      "ANTHROPIC_API_KEY": "sk-ant-api03-abcdefghijklmnopqrstu"}, "gemini"),
    ({"GEMINI_API_KEY": "AIzaAbcdefghijklmnopqrstuvwxyz",
      "ANTHROPIC_API_KEY": "sk-ant-api03-abcdefghijklmnopqrstu", "PROVEDOR": "claude"}, "claude"),
    ({"GEMINI_API_KEY": "coloque-sua-chave-aqui"}, "simulado"),
])
def test_escolha_do_provedor(monkeypatch, ambiente, esperado):
    for nome in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "PROVEDOR", "MODELO"):
        monkeypatch.delenv(nome, raising=False)
    for nome, valor in ambiente.items():
        monkeypatch.setenv(nome, valor)
    assert llm.provedor_configurado() == esperado


def test_modelo_de_outro_provedor_e_ignorado(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaAbcdefghijklmnopqrstuvwxyz")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("PROVEDOR", raising=False)
    monkeypatch.setenv("MODELO", "claude-sonnet-5-5")
    assert llm.modelo() == "gemini-flash-latest"


def test_modelo_sobrecarregado_usa_modelo_reserva():
    chamadas = []
    sobrecarga = {"error": {"code": 503, "message": "The model is overloaded.", "status": "UNAVAILABLE"}}
    ok = _resposta_gemini('{"tipo": "sql", "sql": "SELECT 1", "explicacao": "x"}')
    g = _gerador([(503, sobrecarga), (503, sobrecarga), (200, ok)], chamadas)
    assert g.gerar("quantos artistas?").tipo == "sql"
    assert "gemini-flash-lite-latest" in chamadas[-1].url.path


def test_erro_5xx_mostra_detalhe():
    sobrecarga = {"error": {"code": 503, "message": "The model is overloaded.", "status": "UNAVAILABLE"}}
    with pytest.raises(FalhaLLM, match="503: The model is overloaded"):
        _gerador([(503, sobrecarga)] * 6).gerar("oi")
