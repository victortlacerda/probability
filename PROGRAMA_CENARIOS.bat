@echo off
rem Abre o app de Monte Carlo de cenarios no navegador. Deixe esta janela aberta.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set PYTHONIOENCODING=utf-8
title Monte Carlo de cenarios - deixe esta janela aberta
%PY% programa_cenarios.py
if errorlevel 1 pause
