@echo off
cd /d "%~dp0"
set /p COMPORT=Informe a porta serial do CP2102 (ex: COM3): 
echo LiteralMente 2.0 - FPGA na porta %COMPORT%
start "" "http://localhost:8000/web/index.html"
py -3 servidor.py %COMPORT%
if errorlevel 1 python servidor.py %COMPORT%
pause
