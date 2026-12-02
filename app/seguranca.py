"""Validação do SQL antes da execução (segunda camada do Princípio I).

Só passa uma única instrução de leitura: SELECT, UNION de SELECTs ou
WITH ... SELECT. Qualquer comando de escrita em qualquer ponto é recusado.
"""
import sqlglot
from sqlglot import exp


class SQLRecusado(Exception):
    """O SQL não é uma consulta de leitura permitida."""


# Nós da árvore sintática que indicam escrita ou comandos administrativos.
_PROIBIDOS = tuple(
    getattr(exp, nome)
    for nome in ("Insert", "Update", "Delete", "Drop", "Create", "Alter",
                 "Merge", "Pragma", "Attach", "Detach", "Command", "Transaction",
                 "Commit", "Rollback", "TruncateTable", "Copy", "Set", "Use")
    if hasattr(exp, nome)
)

_LEITURA = (exp.Select, exp.Union, exp.Intersect, exp.Except)


def validar_sql(sql: str) -> str:
    """Devolve o SQL limpo se for uma leitura permitida; senão levanta SQLRecusado."""
    if not sql or not sql.strip():
        raise SQLRecusado("O SQL está vazio.")

    try:
        instrucoes = [i for i in sqlglot.parse(sql, read="sqlite") if i is not None]
    except sqlglot.errors.SqlglotError as erro:
        raise SQLRecusado(f"Não foi possível entender o SQL: {erro}") from erro

    if len(instrucoes) != 1:
        raise SQLRecusado("Só é permitida uma instrução SQL por pergunta.")

    arvore = instrucoes[0]

    for no in arvore.walk():
        if isinstance(no, _PROIBIDOS):
            raise SQLRecusado(
                f"Comando não permitido ({type(no).__name__.upper()}): "
                "o sistema só faz consultas de leitura."
            )

    if not isinstance(arvore, _LEITURA):
        raise SQLRecusado("Só são permitidas consultas de leitura (SELECT).")

    return sql.strip().rstrip(";").strip()
