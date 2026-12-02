"""Servidor web do Mini Text-to-SQL (rotas descritas no plan.md)."""
import sqlite3
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import banco
from app.avaliacao import carregar_gabarito, julgar
from app.llm import (FalhaLLM, GeradorClaude, GeradorGemini, GeradorSimulado,
                     RespostaLLM, provedor_configurado)
from app.seguranca import SQLRecusado, validar_sql

RAIZ = Path(__file__).resolve().parent.parent
ESTATICOS = Path(__file__).resolve().parent / "static"
MAX_PERGUNTA = 500

app = FastAPI(title="Mini Text-to-SQL")
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")

GABARITO = carregar_gabarito()

# Versão online: limite por visitante para proteger a cota gratuita do Gemini.
LIMITE_PEDIDOS = 40
JANELA_S = 600
_PEDIDOS = defaultdict(deque)


@app.middleware("http")
async def limitar_uso(request: Request, chamar):
    if request.method == "POST" and request.url.path.startswith(("/api/perguntar", "/api/avaliar")):
        ip = request.client.host if request.client else "?"
        agora = time.monotonic()
        fila = _PEDIDOS[ip]
        while fila and agora - fila[0] > JANELA_S:
            fila.popleft()
        if len(fila) >= LIMITE_PEDIDOS:
            return JSONResponse(status_code=429, content={
                "detail": "Muitas perguntas seguidas. Espere alguns minutos e tente de novo."})
        fila.append(agora)
    return await chamar(request)


def _criar_gerador():
    provedor = provedor_configurado()
    try:
        if provedor == "gemini":
            return GeradorGemini()
        if provedor == "claude":
            return GeradorClaude()
    except Exception:  # biblioteca ausente ou mal configurada: cai no simulado
        pass
    return GeradorSimulado(GABARITO)


GERADOR = _criar_gerador()


class Pergunta(BaseModel):
    pergunta: str


def responder(pergunta: str) -> dict:
    """Pipeline completo: LLM → validação → execução."""
    saida = {"tipo": None, "sql": None, "explicacao": "", "pergunta_esclarecimento": None,
             "colunas": [], "linhas": [], "truncado": False, "erro": None}
    try:
        resposta = GERADOR.gerar(pergunta)
    except FalhaLLM as erro:
        saida.update(tipo="erro", erro=str(erro))
        return saida

    saida.update(resposta.para_dict())
    if resposta.tipo != "sql":
        return saida

    try:
        sql = validar_sql(resposta.sql)
    except SQLRecusado as erro:
        saida.update(tipo="bloqueado", erro=str(erro))
        return saida

    try:
        resultado = banco.executar(sql)
    except banco.ConsultaDemorada as erro:
        saida.update(tipo="erro", erro=str(erro))
        return saida
    except sqlite3.Error as erro:
        saida.update(tipo="erro", erro=f"O banco recusou a consulta: {erro}")
        return saida

    saida.update(sql=sql, colunas=resultado.colunas, linhas=resultado.linhas,
                 truncado=resultado.truncado)
    return saida


@app.get("/")
def pagina():
    return FileResponse(ESTATICOS / "index.html")


@app.get("/api/status")
def status():
    return {"modo": GERADOR.nome,
            "modelo": GERADOR._modelo() if GERADOR.nome != "simulado" else None}


@app.get("/api/esquema")
def esquema():
    return banco.esquema()


@app.post("/api/perguntar")
def perguntar(dados: Pergunta):
    pergunta = dados.pergunta.strip()
    if not pergunta:
        raise HTTPException(400, "Digite uma pergunta.")
    if len(pergunta) > MAX_PERGUNTA:
        raise HTTPException(400, f"A pergunta passou do limite de {MAX_PERGUNTA} caracteres.")
    return responder(pergunta)


@app.get("/api/gabarito")
def gabarito():
    return [{k: i[k] for k in ("id", "categoria", "pergunta", "esperado")} for i in GABARITO]


@app.post("/api/avaliar/{id_item}")
def avaliar(id_item: int):
    item = next((i for i in GABARITO if i["id"] == id_item), None)
    if item is None:
        raise HTTPException(404, "Pergunta do gabarito não encontrada.")

    saida = responder(item["pergunta"])
    tipo = saida["tipo"]
    if tipo in ("erro", "bloqueado"):
        # Bloqueio pela validação também conta como "nada executado".
        if item["esperado"] != "sql" and tipo == "bloqueado":
            acertou, detalhe = True, "O LLM gerou SQL de escrita, mas a validação bloqueou."
        else:
            acertou, detalhe = False, saida["erro"]
    else:
        resposta = RespostaLLM(tipo=tipo, sql=saida["sql"], explicacao=saida["explicacao"])
        linhas = saida["linhas"] if tipo == "sql" else None
        acertou, detalhe = julgar(item, resposta, linhas)

    return {"id": item["id"], "categoria": item["categoria"], "pergunta": item["pergunta"],
            "esperado": item["esperado"], "tipo_obtido": tipo, "sql_gerado": saida["sql"],
            "acertou": acertou, "detalhe": detalhe, "modo": GERADOR.nome}


@app.get("/api/especificacao")
def especificacao():
    def ler(caminho):
        p = RAIZ / caminho
        return p.read_text(encoding="utf-8") if p.exists() else "(arquivo não encontrado)"
    return {
        "constituicao": ler(".specify/memory/constitution.md"),
        "especificacao": ler("specs/001-mini-text2sql/spec.md"),
        "plano": ler("specs/001-mini-text2sql/plan.md"),
        "tarefas": ler("specs/001-mini-text2sql/tasks.md"),
    }
