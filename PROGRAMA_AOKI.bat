@echo off
rem Abre o app de Aoki no navegador. Deixe esta janela aberta.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
title Fator de seguranca de Aoki - deixe esta janela aberta
%PY% programa_aoki.py
if errorlevel 1 pause
