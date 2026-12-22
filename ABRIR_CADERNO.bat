@echo off
rem Abre o caderno Jupyter dos capitulos 4 e 5. Na primeira vez, instala o JupyterLab.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
title Caderno dos capitulos 4 e 5 - deixe esta janela aberta
%PY% -c "import jupyterlab" >nul 2>nul
if errorlevel 1 (
  echo Instalando o JupyterLab. Pode levar alguns minutos...
  %PY% -m pip install -e ".[caderno]"
)
%PY% -m jupyter lab cadernos\capitulos_4_e_5.ipynb
if errorlevel 1 pause
