@echo off
cd /d "%~dp0"
rem Remove a instalacao antiga da pasta "fase 1", que usa o mesmo nome de modulo (nucleo)
python -m pip uninstall -y nucleo-confiabilidade >nul 2>nul
echo Instalando o pacote nucleo (modo editavel) e dependencias de teste e dos apps...
python -m pip install -e ".[dev,apps]"
if errorlevel 1 (
  echo.
  echo Falhou com "python". Tentando com "py"...
  py -m pip install -e ".[dev,apps]"
)
echo.
pause
