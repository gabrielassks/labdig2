@echo off
cd /d "%~dp0"
set /p COMPORT=Digite a porta COM do FPGA (ex: COM3):
echo LiteralMente 2.0 - FPGA na porta %COMPORT%
echo Verificando dependencias (pyserial, cryptography)...
py -3 -m pip install -q -r requirements.txt 2>nul || python -m pip install -q -r requirements.txt
start "" "http://localhost:8000/web/index.html"
py -3 servidor.py %COMPORT%
if errorlevel 1 python servidor.py %COMPORT%
pause
