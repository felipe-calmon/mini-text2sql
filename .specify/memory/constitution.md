# Constituição do Mini Text-to-SQL

Princípios que valem para todo o projeto. Toda especificação, plano, tarefa e
linha de código deve respeitá-los. Em caso de conflito, a constituição vence.

## Princípios fundamentais

### I. Somente leitura (NÃO NEGOCIÁVEL)

O sistema nunca altera o banco de dados. Apenas consultas `SELECT` (incluindo
`WITH ... SELECT`) podem ser executadas. Essa garantia é aplicada em três
camadas independentes: (1) o LLM é instruído a recusar pedidos de alteração;
(2) todo SQL gerado é analisado antes da execução e rejeitado se não for uma
única consulta de leitura; (3) o banco é aberto em modo somente leitura.
Nenhuma camada pode depender das outras.

### II. A especificação é a autoridade

O comportamento do sistema é o descrito em `specs/001-mini-text2sql/spec.md`.
Se o código e a especificação divergirem, ou o código é corrigido, ou a
especificação é alterada primeiro, com registro da mudança. Decisões tomadas
durante a implementação que não estavam previstas são escritas de volta na
especificação ou no plano.

### III. Testes antes do código

O gabarito (`tests/gold/perguntas.json`) e os testes de segurança são escritos
antes da implementação. Uma funcionalidade só está pronta quando seus testes
passam.

### IV. Simplicidade

Python 3.10+ e poucas dependências. Sem framework de front-end e sem etapa de
build: a interface é HTML, CSS e JavaScript puros, servidos pelo próprio
backend. O projeto inteiro deve rodar em um computador Linux comum com um
único comando.

### V. Transparência

O usuário sempre vê o SQL gerado e uma explicação em português do que ele faz.
Quando o sistema estiver sem LLM (modo simulado), isso é indicado de forma
visível em toda a interface, e resultados de avaliação nesse modo são marcados
como não representativos.

### VI. Segredos fora do código

Chaves de API ficam apenas no arquivo `.env`, que não é versionado nem
distribuído. Nenhuma chave aparece em código, logs ou na interface.

## Restrições adicionais

- Idioma: interface, mensagens e documentação em português.
- Banco de dados: Chinook (SQLite), incluído no projeto.
- LLM: Google Gemini (padrão), acessado pela API do Google AI Studio, que tem
  cota gratuita; o Claude, da Anthropic, é suportado como alternativa. O
  provedor e o modelo são configuráveis pelo `.env`.
- Custo: o protótipo deve poder ser usado sem pagar nada.
- Público: estudantes da disciplina INF2390; o guia de uso deve servir a quem
  nunca usou o terminal.

## Fluxo de desenvolvimento

Constituição → especificação → plano → tarefas → implementação → avaliação,
conforme o GitHub Spec Kit. Cada artefato é revisado antes do próximo. A
avaliação com o gabarito é o critério de aceitação final.

## Governança

Alterações nesta constituição exigem registro da versão e da data abaixo e a
revisão dos artefatos afetados.

**Versão**: 1.1.0 | **Ratificada**: 2026-11-01 | **Última alteração**: 2026-11-01

Histórico: 1.1.0 — LLM padrão trocado do Claude para o Gemini, por causa de
custo (a equipe não tem créditos de API pagos); Claude mantido como opção.
