# Teste isolado da comunicacao serial do SEM2

O SEM2 transmite pela UART em **115200 baud, 8N1**. O nome `tx_serial_7N2` continua no codigo por compatibilidade, mas o quadro enviado pelo transmissor e 8N1.

O protocolo emitido pela FPGA usa eventos de um caractere (`S`, `1`, `0`, `P`, `F`, `R`). Quando ha resposta, a FPGA envia tambem a distancia, por exemplo `1D015\n`.

## Monitorar a FPGA pelo CP2102

1. Conecte o GND do CP2102 ao GND da placa e o RXD do CP2102 ao pino `UART_TX` da FPGA.
2. Instale a dependencia, caso ainda nao esteja instalada: `py -3 -m pip install pyserial`.
3. Execute `TESTAR_SERIAL_WINDOWS.bat` e informe a porta, por exemplo `COM3`. Tambem e possivel executar `py -3 teste_serial.py COM3` no terminal.
4. Reinicie a placa ou use os botoes do jogo. O monitor mostra os bytes recebidos em hexadecimal e os eventos/pacotes decodificados. Encerre com `Ctrl+C`.

O pino `UART_RX` da FPGA nao participa deste teste; o caminho implementado e de transmissao da placa para o computador.

## Simular somente a UART

O testbench `verilogs/teste_serial_uart_tb.v` instancia apenas o empacotador e o transmissor. Ele verifica start bit, oito bits de dados, stop bit e a sequencia `S`, `1D015\n`, `P`.

Com o Icarus Verilog (`iverilog` e `vvp`) no `PATH`, execute `SIMULAR_TESTE_SERIAL_WINDOWS.bat`. O teste termina com a mensagem `Teste serial SEM2 concluido...` ou informa o primeiro byte/quadro que falhou.

Para demonstrar a decodificacao do monitor sem placa nem porta serial, execute `py -3 teste_serial.py --demo`.
