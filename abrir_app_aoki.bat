@echo off
cd /d "%~dp0"
python -m streamlit run apps\aoki_probabilistico\app.py
if errorlevel 1 (
  echo.
  echo Falhou com "python". Tentando com "py"...
  py -m streamlit run apps\aoki_probabilistico\app.py
)
pause
