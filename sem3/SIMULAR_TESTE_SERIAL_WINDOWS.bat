@echo off
cd /d "%~dp0"
where iverilog >nul 2>nul
if errorlevel 1 (
    echo Icarus Verilog nao encontrado. Instale-o e adicione iverilog e vvp ao PATH.
    pause
    exit /b 1
)
set "SAIDA=%TEMP%\sem2_uart_%RANDOM%_%RANDOM%.vvp"
iverilog -g2012 -o "%SAIDA%" ^
    verilogs\teste_serial_uart_tb.v ^
    verilogs\uart_jogo_distancia.v ^
    verilogs\tx_serial_8N1.v ^
    verilogs\tx_serial_8N1_fd.v ^
    verilogs\tx_serial_uc.v ^
    verilogs\contador_m.v ^
    verilogs\deslocador_n.v ^
    verilogs\edge_detector.v ^
    verilogs\hexa7seg.v
if errorlevel 1 (
    del "%SAIDA%" >nul 2>nul
    pause
    exit /b 1
)
vvp "%SAIDA%"
set "RESULTADO=%ERRORLEVEL%"
del "%SAIDA%" >nul 2>nul
pause
exit /b %RESULTADO%
