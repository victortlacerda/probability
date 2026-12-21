@echo off
cd /d "%~dp0"
echo Instalando o pacote nucleo (modo editavel) e dependencias de teste...
python -m pip install -e ".[dev]"
if errorlevel 1 (
  echo.
  echo Falhou com "python". Tentando com "py"...
  py -m pip install -e ".[dev]"
)
echo.
pause
