@echo off
cd /d "%~dp0"
echo ============================================
echo  LiteralMente 2.0 - qual controle vai usar?
echo ============================================
echo  [1] Controle impresso (botoes ligados na FPGA)
echo  [2] Controle USB via FPGA (joystick no PC, FPGA decide)
echo      precisa do fio TXD do CP2102 no UART_RX (PIN_T15)
echo  [3] Controle USB so no PC (sem placa, modo simulacao)
echo.
choice /c 123 /n /m "Escolha 1, 2 ou 3: "
set OPCAO=%errorlevel%

set ARGS=
if "%OPCAO%"=="3" (
    set ARGS=--mock --controle usb
    echo LiteralMente 2.0 - controle USB sem placa, modo simulacao
    goto iniciar
)

set /p COMPORT=Digite a porta COM do FPGA (ex: COM3): 
if "%OPCAO%"=="2" (
    set ARGS=%COMPORT% --controle usb
    echo LiteralMente 2.0 - FPGA na porta %COMPORT% com controle USB
) else (
    set ARGS=%COMPORT% --controle impresso
    echo LiteralMente 2.0 - FPGA na porta %COMPORT% com controle impresso
)

:iniciar
echo Verificando dependencias (pyserial, cryptography)...
py -3 -m pip install -q -r requirements.txt 2>nul || python -m pip install -q -r requirements.txt
start "" "http://localhost:8000/web/index.html"
py -3 servidor.py %ARGS%
if errorlevel 1 python servidor.py %ARGS%
pause
