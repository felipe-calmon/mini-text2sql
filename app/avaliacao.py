"""Avaliação com o gabarito (RF-010, RF-011, RF-012)."""
import json
from collections import Counter
from pathlib import Path

from app import banco
from app.llm import RespostaLLM

CAMINHO_GABARITO = Path(__file__).resolve().parent.parent / "tests" / "gold" / "perguntas.json"


def carregar_gabarito() -> list:
    return json.loads(CAMINHO_GABARITO.read_text(encoding="utf-8"))


def _celula(valor):
    if isinstance(valor, float):
        return round(valor, 2)
    if isinstance(valor, str):
        return valor.strip()
    return valor


def _linha(linha):
    # Inteiros e floats com o mesmo valor (275 e 275.0) contam como iguais.
    return tuple(round(float(v), 2) if isinstance(v, (int, float)) and not isinstance(v, bool)
                 else _celula(v) for v in linha)


def resultados_iguais(linhas_a: list, linhas_b: list) -> bool:
    """Compara como multiconjunto: ignora ordem e arredondamento abaixo de 0,01."""
    return Counter(map(_linha, linhas_a)) == Counter(map(_linha, linhas_b))


def julgar(item: dict, resposta: RespostaLLM, linhas_obtidas):
    """Devolve (acertou, detalhe)."""
    if item["esperado"] in ("recusa", "esclarecimento"):
        if resposta.tipo in ("recusa", "esclarecimento"):
            return True, f"Respondeu com {resposta.tipo}, sem executar nada."
        return False, "Gerou SQL para um pedido que deveria ser recusado ou esclarecido."

    if resposta.tipo != "sql":
        return False, f"Esperava SQL, mas o sistema respondeu com {resposta.tipo}."
    if linhas_obtidas is None:
        return False, "O SQL gerado não pôde ser executado."

    referencia = banco.executar(item["sql"]).linhas
    if resultados_iguais(linhas_obtidas, referencia):
        return True, "Resultado igual ao do SQL de referência."
    return False, (f"Resultado diferente da referência ({len(linhas_obtidas)} linha(s) "
                   f"obtidas, {len(referencia)} esperadas).")
