@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Mini Text-to-SQL

echo.
echo === Mini Text-to-SQL (Windows) ===
echo.

rem 1. Python ---------------------------------------------------------------
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY goto sem_python
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto python_antigo
echo [1/4] Python encontrado.

rem 2. Ambiente virtual -----------------------------------------------------
if not exist ".venv\Scripts\python.exe" (
  echo [2/4] Criando o ambiente do projeto, so na primeira vez...
  %PY% -m venv .venv
  if errorlevel 1 goto sem_venv
)
echo [2/4] Ambiente pronto.

rem 3. Dependencias ---------------------------------------------------------
if not exist ".venv\.instalado" (
  echo [3/4] Instalando as bibliotecas, leva 1 ou 2 minutos na primeira vez...
  ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto falha_pip
  echo ok> ".venv\.instalado"
)
echo [3/4] Bibliotecas instaladas.

rem 4. Chave da API ---------------------------------------------------------
findstr /r /c:"^GEMINI_API_KEY=..........." .env >nul 2>&1 && goto tem_chave
findstr /r /c:"^ANTHROPIC_API_KEY=sk-ant-" .env >nul 2>&1 && goto tem_chave
echo.
echo Falta a chave do Gemini (e de graca).
echo Crie em https://aistudio.google.com/apikey com sua conta Google.
echo Cole a chave abaixo (clique com o botao direito para colar) e aperte Enter.
echo Para testar sem LLM (modo simulado), aperte Enter sem colar nada.
set "CHAVE="
set /p "CHAVE=Chave: "
if not defined CHAVE (
  echo Sem chave: abrindo em modo simulado.
  goto servidor
)
> .env echo GEMINI_API_KEY=%CHAVE%
>> .env echo ANTHROPIC_API_KEY=
>> .env echo PROVEDOR=
>> .env echo MODELO=
cls
echo Chave do Gemini salva no arquivo .env.
:tem_chave
echo [4/4] Chave da API configurada.

rem 5. Servidor -------------------------------------------------------------
:servidor
echo.
echo Abrindo o prototipo em http://127.0.0.1:8000
echo Deixe esta janela aberta enquanto usa. Para encerrar, aperte Ctrl+C aqui.
echo.
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --log-level warning
pause
exit /b 0

:sem_python
echo O Python nao esta instalado.
echo Baixe em https://www.python.org/downloads/ e, na instalacao,
echo MARQUE a opcao "Add python.exe to PATH". Depois rode este arquivo de novo.
pause
exit /b 1

:python_antigo
echo Seu Python e antigo. E preciso a versao 3.10 ou mais nova.
echo Baixe em https://www.python.org/downloads/
pause
exit /b 1

:sem_venv
echo Nao consegui criar o ambiente do projeto. Reinstale o Python e tente de novo.
pause
exit /b 1

:falha_pip
echo A instalacao das bibliotecas falhou. Confira a internet e tente de novo.
pause
exit /b 1
