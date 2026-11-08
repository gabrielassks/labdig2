@echo off
cd /d "%~dp0"
echo LiteralMente 2.0 - SIMULACAO (sem FPGA)
start "" "http://localhost:8000/web/index.html"
py -3 servidor.py --mock
if errorlevel 1 python servidor.py --mock
pause
