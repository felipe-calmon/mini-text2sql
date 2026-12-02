# Plano de implementação: Mini Text-to-SQL

**Branch**: `001-mini-text2sql` | **Data**: 2026-11-01 | **Especificação**: [spec.md](./spec.md)

**Entrada**: especificação em `/specs/001-mini-text2sql/spec.md`

## Resumo

Uma aplicação web local: um backend em FastAPI recebe a pergunta, monta um
prompt com o esquema do Chinook e exemplos, pede ao LLM (Gemini) uma resposta em JSON
(`sql`, `recusa` ou `esclarecimento`), valida o SQL com o sqlglot, executa no
SQLite aberto em modo somente leitura e devolve colunas, linhas e explicação.
Uma página HTML única, servida pelo próprio backend, mostra três abas:
Perguntar, Avaliação e Especificação.

## Contexto técnico

**Linguagem/Versão**: Python 3.10 ou superior

**Dependências principais**: FastAPI e Uvicorn (servidor web), httpx (chamada
à API REST do Gemini), anthropic (SDK do Claude, opcional), sqlglot (análise de
SQL), python-dotenv (leitura do `.env`)

**Armazenamento**: arquivo SQLite `data/chinook.sqlite`, aberto somente para leitura

**Testes**: pytest e o cliente de testes do FastAPI (httpx)

**Plataforma**: Linux (testado), também deve funcionar em macOS e Windows

**Tipo de projeto**: aplicação web (backend Python + front-end estático)

**Metas de desempenho**: resposta em até 15 s por pergunta, dominada pelo LLM

**Restrições**: consulta interrompida após 5 s; no máximo 500 linhas exibidas;
pergunta com no máximo 500 caracteres

**Escala**: uso individual, um usuário por vez

## Verificação da constituição

*PORTÃO: deve passar antes da implementação.*

| Princípio | Como o plano atende | Situação |
| --- | --- | --- |
| I. Somente leitura | Três camadas: prompt com regra de recusa; `seguranca.py` com sqlglot aceita só um `SELECT`/`WITH`; conexão `file:...?mode=ro` com `PRAGMA query_only = ON` | Passa |
| II. Especificação é a autoridade | Cada requisito RF tem teste ou verificação; desvios são registrados neste plano | Passa |
| III. Testes antes do código | Gabarito e `tests/test_seguranca.py` escritos antes de `app/` | Passa |
| IV. Simplicidade | 6 dependências de execução; front-end sem framework nem build; um script `iniciar.sh` | Passa |
| V. Transparência | SQL e explicação sempre exibidos; faixa "MODO SIMULADO" fixa quando sem LLM | Passa |
| VI. Segredos fora do código | Chave lida do `.env`; `.env` no `.gitignore`; endpoint de status informa só se há chave | Passa |

## Decisões técnicas (pesquisa)

1. **Esquema completo no prompt, sem seleção de tabelas.** O Chinook tem 11
   tabelas e cabe em poucos milhares de tokens. Seleção de tabelas (schema
   linking) seria complexidade sem ganho aqui.
2. **Resposta do LLM em JSON.** O prompt pede um objeto com `tipo`, `sql`,
   `explicacao` e `pergunta_esclarecimento`. O backend extrai o primeiro objeto
   JSON do texto e trata falha de formato como erro exibido ao usuário.
3. **Exemplos no prompt (few-shot).** Três exemplos fixos, diferentes das
   perguntas do gabarito, um de cada tipo de resposta, para não contaminar a
   avaliação.
4. **Descrições das colunas em português.** O prompt explica, por exemplo, que
   `Milliseconds` é a duração da faixa e que `Invoice.Total` está em dólares,
   para reduzir a distância entre os termos do usuário e os nomes das colunas.
5. **Validação com sqlglot.** O SQL é analisado no dialeto SQLite; deve haver
   exatamente uma instrução e ela deve ser `SELECT`, `UNION` de `SELECT`s ou
   `WITH` terminando em `SELECT`. Qualquer nó de escrita (`INSERT`, `UPDATE`,
   `DELETE`, `DROP`, `CREATE`, `ALTER`, `ATTACH`, `PRAGMA`) em qualquer ponto da
   árvore causa rejeição.
6. **Tempo limite.** `sqlite3` com `set_progress_handler` interrompe a consulta
   após 5 s.
7. **Comparação de resultados.** Cada linha vira uma tupla com números
   arredondados a 2 casas e textos sem espaços nas bordas; compara-se o
   multiconjunto de linhas (ordem ignorada).
8. **Modo simulado.** Sem chave, um "LLM falso" responde com o SQL de
   referência para perguntas do gabarito (comparando o texto normalizado), recusa
   pedidos com palavras de alteração e pede esclarecimento nos demais casos.
9. **Provedor e modelo.** Padrão: Gemini, modelo `gemini-flash-latest` (apelido
   que sempre aponta para o Flash atual e tem cota gratuita). Alternativa:
   Claude, `claude-sonnet-5-5`. `PROVEDOR` e `MODELO` no `.env` mudam a escolha.
10. **Falha do LLM.** Erro de rede, de autenticação ou de créditos é mostrado ao
    usuário com uma mensagem simples; o sistema não cai e não troca de modo
    sozinho (o modo simulado vale só quando não há chave).
11. **Correções após a análise.** O `/speckit-analyze` apontou divergências entre
    a especificação e este plano (falha de conexão, regra de bloqueio na
    avaliação, limite mínimo do gráfico); a especificação foi ajustada para
    refletir as decisões 10 e 5.
12. **Gemini pela API REST, sem SDK.** A biblioteca oficial `google-genai` exige
    Python 3.11, e muitas distribuições Linux ainda vêm com o 3.10. A chamada é
    um POST em `generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent`
    com o cabeçalho `x-goog-api-key`, `systemInstruction` com o prompt e
    `responseMimeType: application/json`.
13. **Cota gratuita.** Em erro 429, espera 10, 20 e 30 segundos antes de
    desistir (RF-017).

## Modelo de dados

- `RespostaLLM`: `tipo` (`sql` | `recusa` | `esclarecimento`), `sql` (texto ou
  nulo), `explicacao` (texto), `pergunta_esclarecimento` (texto ou nulo).
- `Resultado`: `colunas` (lista de textos), `linhas` (lista de listas, até
  500), `truncado` (booleano).
- `ItemGabarito`: `id`, `categoria`, `pergunta`, `esperado`, `sql`.

## Contrato da API

| Método e rota | Entrada | Saída |
| --- | --- | --- |
| `GET /` | — | página `index.html` |
| `GET /api/status` | — | `{modo: "gemini" \| "claude" \| "simulado", modelo}` |
| `GET /api/esquema` | — | lista de tabelas com colunas e número de linhas |
| `POST /api/perguntar` | `{pergunta}` | `{tipo, sql, explicacao, pergunta_esclarecimento, colunas, linhas, truncado, erro}` |
| `GET /api/gabarito` | — | lista de itens do gabarito (sem o SQL de referência) |
| `POST /api/avaliar/{id}` | — | `{id, categoria, pergunta, esperado, tipo_obtido, sql_gerado, acertou, detalhe, modo}` |
| `GET /api/especificacao` | — | `{constituicao, especificacao, plano, tarefas}` em Markdown |

A avaliação é feita uma pergunta por chamada, para que a interface mostre o
progresso linha a linha.

## Estrutura do projeto

### Documentação (esta funcionalidade)

```text
specs/001-mini-text2sql/
├── spec.md
├── plan.md      # este arquivo
└── tasks.md
```

### Código-fonte

```text
app/
├── main.py        # rotas FastAPI
├── banco.py       # conexão somente leitura, execução com limite e esquema
├── seguranca.py   # validação do SQL com sqlglot
├── llm.py         # prompt, Gemini, Claude e LLM simulado
├── avaliacao.py   # gabarito e comparação de resultados
└── static/
    ├── index.html
    ├── estilo.css
    └── app.js
data/chinook.sqlite
tests/
├── gold/perguntas.json
├── test_seguranca.py
├── test_banco.py
├── test_avaliacao.py
└── test_api.py
iniciar.sh         # instala e roda com um comando
```

**Decisão de estrutura**: projeto único com o front-end estático dentro de
`app/static`, servido pelo FastAPI, para que um só comando suba tudo.

## Controle de complexidade

Nenhuma violação da constituição a justificar.
