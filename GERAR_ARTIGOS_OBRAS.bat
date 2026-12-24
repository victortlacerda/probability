@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Gerando os cinco artigos. Leva alguns minutos; o do talude e o mais demorado.
python -m artigos.obras_simuladas.gerar
if errorlevel 1 (echo. & echo Deu erro. Rode instalar.bat primeiro. & pause & exit /b 1)
start "" "artigos\obras_simuladas\saida"
pause
