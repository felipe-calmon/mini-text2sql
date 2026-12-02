---
description: "Lista de tarefas do Mini Text-to-SQL"
---

# Tarefas: Mini Text-to-SQL

**Entrada**: documentos em `/specs/001-mini-text2sql/`

**Pré-requisitos**: plan.md e spec.md

**Testes**: solicitados pela constituição (Princípio III); escritos antes da implementação.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode ser feita em paralelo (arquivos diferentes, sem dependência)
- **[H1]...[H4]**: história de usuário da especificação

## Fase 1: Preparação

- [x] T001 Criar a estrutura de pastas do plano (`app/`, `app/static/`, `tests/`, `data/`)
- [x] T002 Baixar o banco Chinook para `data/chinook.sqlite`
- [x] T003 [P] Criar `requirements.txt`, `.env.exemplo` e `.gitignore` (com `.env`)

## Fase 2: Base (bloqueia todas as histórias)

- [x] T004 Escrever o gabarito com 20 perguntas em `tests/gold/perguntas.json` e validar os SQLs de referência
- [x] T005 [P] Escrever `tests/test_seguranca.py` (comandos de escrita, múltiplas instruções, PRAGMA, ATTACH, injeção em comentário)
- [x] T006 [P] Escrever `tests/test_banco.py` (modo somente leitura, limite de 500 linhas, tempo limite)
- [x] T007 Implementar `app/seguranca.py` até os testes de T005 passarem
- [x] T008 Implementar `app/banco.py` até os testes de T006 passarem

**Ponto de verificação**: nenhuma escrita é possível no banco (CS-003).

## Fase 3: História 1 – Perguntar e ver a resposta (P1) 🎯 MVP

- [x] T009 [H1] Implementar em `app/llm.py` o prompt com esquema, descrições em português e 3 exemplos
- [x] T010 [H1] Implementar a chamada ao Claude e a extração do JSON da resposta
- [x] T011 [H1] Implementar `POST /api/perguntar`, `GET /api/status` e `GET /api/esquema` em `app/main.py`
- [x] T012 [H1] Criar `app/static/index.html`, `estilo.css` e `app.js` com a aba Perguntar (exemplos clicáveis, SQL, explicação, tabela)
- [x] T013 [H1] Gráfico de barras automático (RF-009) em `app.js`

## Fase 4: História 2 – Recusa e esclarecimento (P1)

- [x] T014 [H2] Tratar `recusa` e `esclarecimento` no backend e na interface, com campo para responder ao esclarecimento (RF-007)
- [x] T015 [H2] Implementar o LLM simulado em `app/llm.py` (RF-013) e a faixa "MODO SIMULADO"

## Fase 5: História 3 – Avaliação (P2)

- [x] T016 [P] [H3] Escrever `tests/test_avaliacao.py` (comparação ignorando ordem e arredondamento; regras de adversariais)
- [x] T017 [H3] Implementar `app/avaliacao.py` e as rotas `GET /api/gabarito` e `POST /api/avaliar/{id}`
- [x] T018 [H3] Aba Avaliação na interface, com progresso por pergunta e taxas por categoria

## Fase 6: História 4 – Especificação na interface (P3)

- [x] T019 [H4] Rota `GET /api/especificacao` e aba Especificação com renderização simples de Markdown

## Fase 7: Acabamento

- [x] T020 [P] `tests/test_api.py` cobrindo as rotas no modo simulado
- [x] T021 Script `iniciar.sh` (cria ambiente, instala, pede a chave, abre o navegador)
- [x] T022 Guia `LEIA-ME.md` para quem nunca usou o terminal
- [ ] T023 Rodar a avaliação com o LLM real e registrar taxa de acerto (CS-001, CS-002) e tempo por pergunta (CS-005) — feito pela equipe, com a chave de API

## Fase 8: Mudança para o Gemini (constituição 1.1.0)

- [x] T024 Emendar a constituição, a especificação (RF-016, RF-017, CS-006) e o plano
- [x] T025 [P] Teste com cliente HTTP falso do Gemini em `tests/test_api.py` (resposta, chave inválida, 429)
- [x] T026 Implementar `GeradorGemini` em `app/llm.py` e a escolha de provedor
- [x] T027 Atualizar `iniciar.sh`, `.env.exemplo` e `LEIA-ME.md` para a chave do Google AI Studio

## Dependências

Fase 1 → Fase 2 → Fases 3 a 6 (a 4 depende da 3) → Fase 7.
