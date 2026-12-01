module literalmente_circuito (
    input        clock,
    input        reset,
    input  [3:0] botoes,
    input        botao_sistema, // Push button de sistema / modo (ativo em nível baixo)
    input        botao_iniciar, // Push button de iniciar / inserir cartucho (ativo em nível baixo)
    input        sensor_echo,
    output       sensor_trigger,
    output       sensor_pronto,
    output       uart_perda_evento,
    input        UART_RX, // Plano B: bytes do joystick USB (PC -> CP2102 TXD) viram apertos virtuais dos botões
    output       UART_TX,
    output [2:0] leds_rgb,
    output [6:0] db_estado,
    output [6:0] db_user,
    output [6:0] db_gab,
    output [6:0] db_endereco,
    output [6:0] sensor_db_estado, // Segmentos do HEX5: estado decodificado da FSM HC-SR04
    output [3:0] leds,
    output       led_sistema,   // LEDR4: acende com o botão de sistema apertado (debug)
    output       led_iniciar    // LEDR5: acende com o botão iniciar apertado (debug)
);

    wire jogada_feita_w, pulso_sistema_w, pulso_iniciar_w, modo_jogo_w, acertou_w, fim_w, limpa_w, registra_w, zera_rod_w, conta_rod_w, tx_partida_w;
    wire [4:0] s_estado; // 5 bits: estados AGUARDA_CARTUCHO (16) e ENVIA_CARTUCHO (17)
    wire [3:0] s_jogada, s_rodada, s_gab;
    wire [7:0] s_tx_ascii;
    wire [3:0] sensor_estado_fsm; // Codigo binario de 4 bits da FSM (interno)
    wire [11:0] distancia_atual;
    wire medir_sensor;
    // Echo chega assincronamente do HC-SR04: sincronizador de dois FF.
    reg echo_ff1, echo_ff2;
    reg [11:0] distancia_jogada;
    reg [11:0] ultima_distancia_valida;
    reg pronto_anterior;
    wire reset_limpo;
    wire reset_sensor = reset_limpo;
    
    always @(posedge clock or posedge reset_sensor) begin
        if (reset_sensor) begin
            echo_ff1 <= 1'b0;
            echo_ff2 <= 1'b0;
        end else begin
            echo_ff1 <= sensor_echo;
            echo_ff2 <= echo_ff1;
        end
    end
    
    // Controle USB (plano B): cada byte no UART_RX segura o botão correspondente
    // em nível baixo por ~60 ms. Combinado com AND nos botões físicos (ativos em
    // nível baixo), então o controle impresso continua funcionando junto.
    // Sem reset de propósito: o próprio 'R' serial aciona o reset da placa.
    wire [3:0] virt_botoes_n;
    wire       virt_sistema_n, virt_iniciar_n, virt_reset_n;

    controle_serial CTRL_USB (
        .clock(clock),
        .reset(1'b0),
        .UART_RX(UART_RX),
        .virt_botoes_n(virt_botoes_n),
        .virt_sistema_n(virt_sistema_n),
        .virt_iniciar_n(virt_iniciar_n),
        .virt_reset_n(virt_reset_n),
        .db_ultimo_byte()
    );

    datapath FD (
        .clock(clock), 
        .reset(reset & virt_reset_n), 
        .botoes_fisicos(botoes & virt_botoes_n),
        .botao_sistema(botao_sistema & virt_sistema_n),
        .botao_iniciar(botao_iniciar & virt_iniciar_n),
        .modo_jogo(modo_jogo_w),
        .limpaR(limpa_w), 
        .registraR(registra_w),
        .zera_rodada(zera_rod_w), 
        .conta_rodada(conta_rod_w),
        .jogada_feita(jogada_feita_w), 
        .pulso_sistema(pulso_sistema_w),
        .pulso_iniciar(pulso_iniciar_w),
        .acertou(acertou_w), 
        .fim_de_jogo(fim_w),
        .db_jogada(s_jogada),
        .db_rodada(s_rodada), 
        .db_gabarito(s_gab),
        .reset_limpo(reset_limpo),
        .db_botoes(leds),
        .db_sistema(led_sistema),
        .db_iniciar(led_iniciar)
    );

    control_unit UC (
        .clock(clock), 
        .reset(reset_limpo), 
        .jogada_feita(jogada_feita_w),
        .pulso_sistema(pulso_sistema_w),
        .pulso_iniciar(pulso_iniciar_w),
        .acertou(acertou_w), 
        .fim_de_jogo(fim_w), 
        .leds_rgb(leds_rgb),
        .limpaR(limpa_w), 
        .registraR(registra_w),
        .zera_rodada(zera_rod_w), 
        .conta_rodada(conta_rod_w),
        .modo_jogo(modo_jogo_w),
        .transmite_resultado(tx_partida_w), 
        .db_estado(s_estado),
        .tx_dados_ascii(s_tx_ascii)
    );

    // Medicao periodica autonoma; UC do jogo permanece INALTERADA.
    sensor_periodico SENSOR_TIMER (
        .clock(clock), .reset(reset_sensor),
        .pronto(sensor_pronto), .medir(medir_sensor)
    );
    interface_hcsr04 SENSOR (
        .clock(clock), .reset(reset_sensor), .medir(medir_sensor),
        .echo(echo_ff2), .trigger(sensor_trigger),
        .medida(distancia_atual), .pronto(sensor_pronto),
        .db_estado(sensor_estado_fsm)
    );
    // Mantem a ultima leitura concluida, mesmo durante nova medicao.
    // O valor 999 sinaliza indisponibilidade/timeout de leitura.
    always @(posedge clock or posedge reset_sensor) begin
        if (reset_sensor) begin
            distancia_jogada <= 12'h999;
            ultima_distancia_valida <= 12'h999;
            pronto_anterior <= 0;
        end else begin
            pronto_anterior <= sensor_pronto;
            if (sensor_pronto && !pronto_anterior)
                ultima_distancia_valida <= distancia_atual;
            if (registra_w)
                distancia_jogada <= ultima_distancia_valida;
        end
    end
    uart_jogo_distancia TRANSMISSOR_COM_PARTILHA (
        .clock(clock), .reset(reset_sensor),
        .evento_jogo(tx_partida_w), .ascii_jogo(s_tx_ascii[6:0]),
        .distancia_bcd(distancia_jogada),
        .serial_tx(UART_TX), .ocupado(),
        .perda_evento(uart_perda_evento)
    );

    // Diagnostico visual: FSM do HC-SR04 no display fisico HEX5 da DE0-CV.
    // A saida sensor_db_estado[6:0] controla os SETE segmentos do display,
    // e nao carrega os quatro bits binarios brutos de estado.
    // estado7seg recebe 5 bits; o estado do sensor possui 4 bits.
    // Ligacao apenas de observacao, sem alteracao da FSM nem do jogo.
    estado7seg HEX_SENSOR (
        .estado({1'b0, sensor_estado_fsm}),
        .display(sensor_db_estado)
    );

    // Estado da UC com 5 bits: decodificador estado7seg (0-F e 10-1F)
    estado7seg HEX_ESTADO (.estado(s_estado), .display(db_estado));
    hexa7seg HEX_USER     (.hexa(s_jogada), .display(db_user));
    hexa7seg HEX_GAB      (.hexa(s_gab),    .display(db_gab));
    hexa7seg HEX_RODADA   (.hexa(s_rodada), .display(db_endereco));

endmodule