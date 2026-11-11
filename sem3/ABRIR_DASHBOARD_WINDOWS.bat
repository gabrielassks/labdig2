@echo off
cd /d "%~dp0"
echo LiteralMente 2.0 - Diario de Aventura (dashboard)
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul
if errorlevel 1 (
    echo Servidor nao encontrado na porta 8000. Iniciando em modo simulacao...
    start "LiteralMente - servidor" cmd /k "py -3 servidor.py --mock || python servidor.py --mock"
    timeout /t 2 /nobreak >nul
)
start "" "http://localhost:8000/web/dashboard.html"
