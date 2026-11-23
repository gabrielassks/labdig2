# Teste isolado da comunicacao serial (SEM4)

O circuito transmite pela UART em **115200 baud, 8N1**. Os nomes dos modulos e arquivos do transmissor correspondem a esse formato.

O protocolo emitido pela FPGA usa eventos de um caractere:

- `R`: reset (mantem na tela escura inicial, aguardando o cartucho)
- `I`: tela de titulo (`botao_iniciar` ao inserir o cartucho na tela escura, ou `botao_sistema` ao interromper uma partida em andamento)
- `M` / `V`: selecao de modo (`M` = Fotos / Decifrador de Indiretas, `V` = Videos / Detetive Vocal)
- `S`: inicio da partida
- `1` / `0`: resposta correta ou incorreta; logo depois a FPGA envia a distancia, por exemplo `1D015\r\n` (`D999` indica timeout)
- `P`: proxima rodada
- `F`: fim de jogo

O final CR+LF retorna a primeira coluna e avanca a linha no Tera Term.

## Projeto e reset

Abra `quartus/literalmente_circuito.qpf`: o `.qsf` aponta para os fontes atuais em `verilogs/`. O arquivo `.qar` contem copias antigas; restaura-lo nao aplica as alteracoes dos fontes atuais.

A entrada fisica `reset` e ativa em nivel baixo: 0 mantem o jogo e a UART em reset; 1 libera o funcionamento. Se o SW0 estiver conectado a essa entrada, mantenha-o em 1 e pulse 0 para reiniciar. Ao liberar o reset, o jogo envia `R` e aguarda o pressionamento de `botao_iniciar` (tambem ativo em nivel baixo), que envia `I` para abrir a tela de titulo.

## Diagnostico na placa sem botoes nem sensor

Abra `quartus/diagnostico_uart.qpf`, compile e programe `output_files_diagnostico/diagnostico_uart.sof`. Esse circuito substitui temporariamente o jogo e envia `U` com CR+LF aproximadamente a cada segundo, em 115200 8N1. LEDR0 alterna a cada envio. Nao depende do reset externo.

O mapeamento usa o mesmo `UART_TX = PIN_T18` do projeto arquivado. Conecte essa saida ao RXD do CP2102 e una os GNDs. `PIN_T18` e o nome do pino da FPGA, nao o numero de posicao do conector. Desative controle de fluxo no terminal. Depois do diagnostico, reprograme o `.sof` do jogo.

## Monitorar a FPGA pelo CP2102

1. Conecte o GND do CP2102 ao GND da placa e o RXD do CP2102 ao pino `UART_TX` da FPGA.
2. Instale a dependencia, caso ainda nao esteja instalada: `py -3 -m pip install pyserial`.
3. Execute `TESTAR_SERIAL_WINDOWS.bat` e informe a porta, por exemplo `COM3`. Tambem e possivel executar `py -3 teste_serial.py COM3` no terminal.
4. Reinicie a placa ou use os botoes do jogo. O monitor mostra os bytes recebidos em hexadecimal e os eventos/pacotes decodificados. Encerre com `Ctrl+C`.

O pino `UART_RX` da FPGA nao participa deste teste; o caminho implementado e de transmissao da placa para o computador.

## Simular somente a UART

O testbench `verilogs/teste_serial_uart_tb.v` instancia apenas o empacotador e o transmissor. Ele verifica start bit, oito bits de dados, stop bit e a sequencia `S`, `1D015\r\n`, `P`.

Com o Icarus Verilog (`iverilog` e `vvp`) no `PATH`, execute `SIMULAR_TESTE_SERIAL_WINDOWS.bat`. O teste termina com a mensagem `Teste serial SEM2 concluido...` ou informa o primeiro byte/quadro que falhou.

Para demonstrar a decodificacao do monitor sem placa nem porta serial, execute `py -3 teste_serial.py --demo`.
