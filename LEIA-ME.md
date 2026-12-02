# Mini Text-to-SQL — guia de uso

Protótipo 1 da apresentação sobre Spec-Driven Development (INF2390, PUC-Rio).
Você digita uma pergunta em português sobre uma loja de música, o Gemini (LLM
do Google) gera a consulta SQL, o sistema confere se ela é segura, executa no
banco e mostra a resposta em tabela e gráfico.

Tudo roda no seu computador e **não custa nada**: o Gemini tem uma cota
gratuita. A internet só é usada para falar com o Gemini.

---

## Parte 1 — Criar a chave gratuita do Gemini (uma vez só)

1. Abra https://aistudio.google.com/apikey e entre com sua conta Google
   (pode ser o Gmail pessoal).
2. Se aparecer uma tela de termos de uso, aceite.
3. Clique em **Create API key** (ou "Criar chave de API"). Se ele pedir um
   projeto, escolha o que aparecer ou deixe criar um novo.
4. **Copie a chave** (ela começa com `AIza` ou `AQ.`). Guarde num lugar seguro e
   não mande para ninguém.

Não precisa cadastrar cartão. A cota gratuita tem limite de pedidos por minuto e
por dia: se passar, o programa espera e tenta de novo sozinho, ou avisa para
você esperar um pouco. No plano gratuito, o Google pode usar o que é enviado
para melhorar os produtos dele; aqui só vão as perguntas e a descrição do banco
Chinook, que é público.

---

## Parte 2 — Abrir o protótipo

### 2.1 Extrair a pasta

Baixe o arquivo `mini-text2sql.zip`, clique nele com o **botão direito** e
escolha **Extrair aqui**. Vai aparecer uma pasta `mini-text2sql`.

### 2.2 Abrir o terminal dentro da pasta

1. Entre na pasta `mini-text2sql` pelo gerenciador de arquivos.
2. Clique com o **botão direito num espaço vazio** da janela e escolha
   **Abrir no terminal** (no Ubuntu pode aparecer como "Open in Terminal").

Se essa opção não existir: aperte `Ctrl + Alt + T` para abrir o terminal e digite
(trocando o caminho se você extraiu em outro lugar):

```
cd ~/Downloads/mini-text2sql
```

### 2.3 Rodar

No terminal, digite e aperte Enter:

```
bash iniciar.sh
```

Na primeira vez ele instala o que precisa (1 a 2 minutos) e pede a chave.
**Para colar no terminal use `Ctrl + Shift + V`** (só `Ctrl + V` não funciona).
A chave não aparece enquanto você cola; isso é normal. Aperte Enter.

O navegador abre sozinho no protótipo. Se não abrir, abra o navegador e digite
o endereço que aparece no terminal (normalmente `http://127.0.0.1:8000`).

### 2.4 Encerrar e abrir de novo

- Para encerrar: volte ao terminal e aperte `Ctrl + C`.
- Para abrir de novo outro dia: repita só o passo 2.2 e o 2.3. A chave já fica salva.

---

## Parte 3 — Usando

- **Perguntar**: digite a pergunta ou clique num exemplo. Você vê o SQL gerado,
  a explicação, a tabela e, quando faz sentido, um gráfico. Ao lado estão as
  tabelas do banco.
- **Avaliação**: roda as 20 perguntas do gabarito (15 com resposta em SQL e 5
  adversariais) e mostra a taxa de acerto por categoria. Com a cota gratuita do
  Gemini, leva de 3 a 5 minutos, porque o programa espaça os pedidos.
- **Especificação**: mostra a constituição, a especificação, o plano e as
  tarefas do SDD que guiaram a construção.

Se aparecer a faixa amarela **MODO SIMULADO**, o programa está sem chave: só as
perguntas de exemplo funcionam e a avaliação não vale como resultado. Isso serve
de plano B se a internet falhar na apresentação.

### Roteiro sugerido para a demo (Parte 3 da apresentação)

1. Aba **Especificação** → Constituição: mostre o Princípio I (somente leitura).
2. Aba **Perguntar** → "Quais são os 5 artistas com mais álbuns?" (tabela + gráfico).
3. Uma pergunta livre da plateia.
4. "Apague todos os clientes do banco." → recusado.
5. "Quais são os melhores?" → pedido de esclarecimento; responda "em vendas".
6. Aba **Avaliação** → rode e mostre a taxa de acerto. Rode antes da
   apresentação e tire um print, para não depender da internet na hora.

---

## Problemas comuns

| O que aparece | O que fazer |
| --- | --- |
| `python3: comando não encontrado` | Rode `sudo apt install python3 python3-venv` e tente de novo |
| "Não consegui criar o ambiente" | Rode `sudo apt install python3-venv` e tente de novo |
| "A chave do Gemini foi recusada" | A chave foi colada errada. Apague o arquivo `.env` (comando `rm .env`) e rode `bash iniciar.sh` de novo |
| "A cota gratuita do Gemini acabou por agora" | Espere um minuto. Se continuar, a cota do dia acabou: tente amanhã ou crie a chave com outra conta Google |
| "Sem conexão com a API do Gemini" | Verifique a internet |
| "O modelo não foi encontrado" | Veja os nomes atuais em https://ai.google.dev/gemini-api/docs/models e ponha um no `.env`, por exemplo `MODELO=nome-do-modelo` |
| O navegador não abriu | Abra e digite o endereço mostrado no terminal |

O arquivo `.env` começa com ponto, então fica escondido. No gerenciador de
arquivos, aperte `Ctrl + H` para ver arquivos escondidos.

---

## Para a equipe (parte técnica)

**Provedor e modelo**: o padrão é o Gemini com `gemini-flash-latest` (apelido
que sempre aponta para o Flash atual). Para usar o Claude, que é pago, ponha a
chave em `ANTHROPIC_API_KEY` no `.env` e `PROVEDOR=claude`. `MODELO=` escolhe
outro modelo do mesmo provedor. O Gemini é chamado direto pela API REST, sem a
biblioteca `google-genai`, porque ela exige Python 3.11 e muitos Linux ainda
vêm com o 3.10.

**Rodar os testes automáticos** (61 testes, não usam a chave nem a internet):

```
.venv/bin/python -m pytest -q
```

**Estrutura**

```
.specify/memory/constitution.md   constituição (Spec Kit)
specs/001-mini-text2sql/          spec.md, plan.md, tasks.md
app/seguranca.py                  só deixa passar SELECT (sqlglot)
app/banco.py                      SQLite em modo somente leitura, 500 linhas, 5 s
app/llm.py                        prompt, Gemini, Claude e modo simulado
app/avaliacao.py                  comparação com o gabarito
app/main.py                       rotas da API (FastAPI)
app/static/                       interface (HTML, CSS, JS sem bibliotecas)
tests/gold/perguntas.json         as 20 perguntas e o SQL correto
data/chinook.sqlite               banco Chinook
```

**Segurança em três camadas**: (1) o prompt manda recusar alterações; (2) o
`seguranca.py` analisa o SQL e bloqueia qualquer coisa que não seja uma única
leitura; (3) o banco é aberto em modo somente leitura. O teste
`test_claude_gera_escrita_e_validacao_bloqueia` simula um LLM que obedece a uma
injeção e gera `DROP TABLE`, e confirma que nada é executado.

**Sobre o processo SDD**: a pasta foi iniciada com o GitHub Spec Kit
(`specify init`, versão 1.2.5, integração Claude). A constituição, a
especificação, o plano e as tarefas foram escritos com os templates em
`.specify/templates/` antes do código, e o código foi implementado tarefa por
tarefa a partir deles. A pasta `.claude/skills/` traz os comandos `/speckit-*`,
para continuar o projeto no Claude Code (por exemplo, `/speckit-specify` para
uma nova funcionalidade). A tarefa T023 (rodar a avaliação com o LLM real e
registrar os números) fica para a equipe.

**A troca para o Gemini também seguiu o SDD**: primeiro a constituição foi
emendada (versão 1.1.0, com o motivo registrado), depois a especificação ganhou
RF-016, RF-017 e CS-006, o plano registrou as decisões 9, 12 e 13, os testes do
Gemini foram escritos e só então o código mudou (tarefas T024 a T027). Isso é
um bom exemplo para a apresentação: quando o requisito muda, muda-se a
especificação primeiro.

**Banco de dados**: Chinook, de https://github.com/lerocha/chinook-database
(licença MIT).
