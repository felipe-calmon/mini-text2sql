"""Acesso ao banco Chinook em modo somente leitura (terceira camada do Princípio I)."""
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

CAMINHO_BANCO = Path(__file__).resolve().parent.parent / "data" / "chinook.sqlite"
MAX_LINHAS = 500
TEMPO_LIMITE_S = 5.0


class ConsultaDemorada(Exception):
    """A consulta passou do tempo limite."""


@dataclass
class Resultado:
    colunas: list
    linhas: list
    truncado: bool


def _conectar() -> sqlite3.Connection:
    # mode=ro: o arquivo é aberto só para leitura pelo próprio SQLite.
    # as_uri() monta o endereço certo no Linux, no Mac e no Windows,
    # inclusive com espaços ou acentos no caminho da pasta.
    con = sqlite3.connect(f"{CAMINHO_BANCO.as_uri()}?mode=ro", uri=True,
                          check_same_thread=False)
    con.execute("PRAGMA query_only = ON")
    return con


def executar_bruto(sql: str):
    """Executa sem validação nem limite. Usado só nos testes de segurança."""
    with _conectar() as con:
        return con.execute(sql).fetchall()


def executar(sql: str) -> Resultado:
    """Executa uma consulta com limite de linhas e de tempo."""
    con = _conectar()
    inicio = time.monotonic()
    estourou = {"sim": False}

    def vigia():
        if time.monotonic() - inicio > TEMPO_LIMITE_S:
            estourou["sim"] = True
            return 1  # valor diferente de zero interrompe a consulta
        return 0

    con.set_progress_handler(vigia, 10_000)
    try:
        cursor = con.execute(sql)
        linhas = cursor.fetchmany(MAX_LINHAS + 1)
        colunas = [d[0] for d in (cursor.description or [])]
    except sqlite3.OperationalError as erro:
        if estourou["sim"]:
            raise ConsultaDemorada(
                f"A consulta passou de {TEMPO_LIMITE_S:g} segundos e foi interrompida."
            ) from erro
        raise
    finally:
        con.close()

    truncado = len(linhas) > MAX_LINHAS
    return Resultado(colunas=colunas,
                     linhas=[list(l) for l in linhas[:MAX_LINHAS]],
                     truncado=truncado)


def esquema() -> list:
    """Lista as tabelas com suas colunas, chaves estrangeiras e número de linhas."""
    con = _conectar()
    try:
        tabelas = []
        nomes = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for nome in nomes:
            colunas = [{"nome": c[1], "tipo": c[2], "pk": bool(c[5])}
                       for c in con.execute(f'PRAGMA table_info("{nome}")')]
            fks = [{"coluna": f[3], "tabela": f[2], "coluna_destino": f[4]}
                   for f in con.execute(f'PRAGMA foreign_key_list("{nome}")')]
            total = con.execute(f'SELECT COUNT(*) FROM "{nome}"').fetchone()[0]
            tabelas.append({"tabela": nome, "colunas": colunas,
                            "chaves_estrangeiras": fks, "linhas": total})
        return tabelas
    finally:
        con.close()
