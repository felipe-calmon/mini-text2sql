#!/usr/bin/env bash
# Mini Text-to-SQL: instala o que falta e abre o protótipo no navegador.
# Uso: bash iniciar.sh
set -u

cd "$(dirname "$0")" || exit 1

verde()   { printf '\033[32m%s\033[0m\n' "$*"; }
amarelo() { printf '\033[33m%s\033[0m\n' "$*"; }
vermelho(){ printf '\033[31m%s\033[0m\n' "$*"; }

echo
echo "=== Mini Text-to-SQL ==="
echo

# 1. Python ---------------------------------------------------------------
if ! command -v python3 >/dev/null 2>&1; then
  vermelho "O Python 3 não está instalado."
  echo "No Ubuntu/Mint/Debian, rode este comando e depois rode o iniciar.sh de novo:"
  echo "    sudo apt install python3 python3-venv"
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  vermelho "Seu Python é antigo ($(python3 --version)). É preciso a versão 3.10 ou mais nova."
  exit 1
fi
verde "[1/4] Python encontrado: $(python3 --version)"

# 2. Ambiente virtual -----------------------------------------------------
if [ ! -x .venv/bin/python ]; then
  echo "[2/4] Criando o ambiente do projeto (só na primeira vez)..."
  if ! python3 -m venv .venv >/dev/null 2>&1; then
    rm -rf .venv
    vermelho "Não consegui criar o ambiente. Falta um pacote do sistema."
    echo "Rode este comando (ele pede sua senha) e depois rode o iniciar.sh de novo:"
    echo "    sudo apt install python3-venv"
    exit 1
  fi
fi
verde "[2/4] Ambiente pronto."

# 3. Dependências ---------------------------------------------------------
if [ ! -f .venv/.instalado ] || [ requirements.txt -nt .venv/.instalado ]; then
  echo "[3/4] Instalando as bibliotecas (leva 1 ou 2 minutos na primeira vez)..."
  if ! .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
    vermelho "A instalação falhou. Confira sua conexão com a internet e tente de novo."
    exit 1
  fi
  touch .venv/.instalado
fi
verde "[3/4] Bibliotecas instaladas."

# 4. Chave da API ---------------------------------------------------------
le_env() { [ -f .env ] && grep -E "^$1=" .env | head -1 | cut -d= -f2- ; }
tem_chave() {
  [ -f .env ] && { grep -Eq '^GEMINI_API_KEY=(AIza|AQ\.)[A-Za-z0-9._-]{16,}' .env ||
                   grep -Eq '^ANTHROPIC_API_KEY=sk-ant-[A-Za-z0-9_-]{20,}' .env; }
}
salvar_env() {  # $1 = chave do Gemini, $2 = chave da Anthropic
  {
    echo "GEMINI_API_KEY=$1"
    echo "ANTHROPIC_API_KEY=$2"
    echo "PROVEDOR=$(le_env PROVEDOR)"
    echo "MODELO=$(le_env MODELO)"
  } > .env.novo
  mv .env.novo .env
  chmod 600 .env
}

if ! tem_chave; then
  echo
  amarelo "Falta a chave do Gemini (é de graça)."
  echo "Crie em https://aistudio.google.com/apikey com sua conta Google (veja o LEIA-ME.md)."
  echo "Cole a chave abaixo e aperte Enter. Ela não aparece na tela enquanto você cola."
  echo "Se quiser só testar sem LLM (modo simulado), aperte Enter sem colar nada."
  printf "Chave: "
  read -rs chave
  echo
  chave="$(printf '%s' "$chave" | tr -d '[:space:]')"
  case "$chave" in
    "")
      amarelo "Sem chave: abrindo em modo simulado." ;;
    AIza*|AQ.*)
      salvar_env "$chave" "$(le_env ANTHROPIC_API_KEY)"
      verde "Chave do Gemini salva no arquivo .env." ;;
    sk-ant-*)
      salvar_env "$(le_env GEMINI_API_KEY)" "$chave"
      verde "Chave do Claude salva no arquivo .env." ;;
    *)
      amarelo "Isso não parece uma chave do Gemini (ela começa com AIza ou AQ.)."
      amarelo "Vou abrir em modo simulado. Rode o iniciar.sh de novo para tentar outra vez." ;;
  esac
fi
tem_chave && verde "[4/4] Chave da API configurada." || amarelo "[4/4] Modo simulado (sem chave)."

# 5. Servidor -------------------------------------------------------------
porta=8000
while .venv/bin/python - "$porta" <<'PY' 2>/dev/null
import socket, sys
s = socket.socket()
try:
    s.bind(("127.0.0.1", int(sys.argv[1])))
except OSError:
    sys.exit(0)   # porta ocupada
sys.exit(1)       # porta livre
PY
do
  porta=$((porta + 1))
done

endereco="http://127.0.0.1:$porta"
echo
verde "Abrindo o protótipo em $endereco"
echo "Deixe esta janela aberta enquanto usa. Para encerrar, aperte Ctrl+C aqui."
echo

( sleep 2
  if command -v xdg-open >/dev/null 2>&1; then xdg-open "$endereco" >/dev/null 2>&1
  elif command -v open >/dev/null 2>&1; then open "$endereco"
  fi ) &

exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$porta" --log-level warning
