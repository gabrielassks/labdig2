@echo off
cd /d "%~dp0"
echo LiteralMente 2.0 - Monitor serial SEM2 (115200 baud, 8N1)
set /p COMPORT=Informe a porta da FPGA (ex: COM3):
if "%COMPORT%"=="" (
    echo Porta serial nao informada.
    pause
    exit /b 1
)
where py >nul 2>nul
if errorlevel 1 goto usar_python
py -3 teste_serial.py "%COMPORT%"
goto fim

:usar_python
python teste_serial.py "%COMPORT%"

:fim
pause
