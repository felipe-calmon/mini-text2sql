"""Testes do acesso ao banco (RF-005 e RF-008)."""
import sqlite3

import pytest

from app import banco


def test_banco_aberto_somente_para_leitura():
    # Mesmo pulando a validação de SQL, o banco não aceita escrita.
    with pytest.raises(sqlite3.Error):
        banco.executar_bruto("DELETE FROM Customer")
    assert banco.executar("SELECT COUNT(*) FROM Customer").linhas == [[59]]


def test_limite_de_500_linhas():
    r = banco.executar("SELECT * FROM PlaylistTrack")
    assert len(r.linhas) == 500
    assert r.truncado is True


def test_resultado_pequeno_nao_e_truncado():
    r = banco.executar("SELECT Name FROM MediaType")
    assert len(r.linhas) == 5
    assert r.truncado is False
    assert r.colunas == ["Name"]


def test_tempo_limite(monkeypatch):
    monkeypatch.setattr(banco, "TEMPO_LIMITE_S", 0.2)
    lenta = ("WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) "
             "SELECT COUNT(*) FROM n")
    with pytest.raises(banco.ConsultaDemorada):
        banco.executar(lenta)


def test_esquema_lista_as_11_tabelas():
    tabelas = banco.esquema()
    assert len(tabelas) == 11
    nomes = {t["tabela"] for t in tabelas}
    assert {"Artist", "Album", "Track", "Invoice", "Customer"} <= nomes
