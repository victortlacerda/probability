@echo off
rem Abre o comparador de metodos no navegador. Deixe esta janela aberta.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
title Comparador de metodos - deixe esta janela aberta
%PY% programa_comparador.py
if errorlevel 1 pause
