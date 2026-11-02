module literalmente_circuito (
    input        clock,
    input        reset,
    input  [3:0] botoes,
    input        sensor_echo,
    output       sensor_trigger,
    output [3:0] sensor_db_estado,
    output       sensor_pronto,
    output       uart_perda_evento,
    input        UART_RX, // Não será usado para lógica, mas mantido para conexão física
    output       UART_TX,
    output [2:0] leds_rgb,
    output [6:0] db_estado,
    output [6:0] db_user,
    output [6:0] db_gab,
    output [6:0] db_endereco,
	 output [3:0] leds
);

    wire jogada_feita_w, acertou_w, fim_w, limpa_w, registra_w, zera_rod_w, conta_rod_w, tx_partida_w;
    wire [3:0] s_estado, s_jogada, s_rodada, s_gab;
    wire [7:0] s_tx_ascii;
    wire [11:0] distancia_atual;
    wire medir_sensor;
    reg [11:0] distancia_jogada;
    reg [11:0] ultima_distancia_valida;
    reg pronto_anterior;
    wire reset_sensor = reset_limpo;
	 wire reset_limpo;
	
    datapath FD (
        .clock(clock), 
		  .reset(reset), 
		  .botoes_fisicos(botoes),
        .limpaR(limpa_w), 
		  .registraR(registra_w),
        .zera_rodada(zera_rod_w), 
		  .conta_rodada(conta_rod_w),
        .jogada_feita(jogada_feita_w), 
		  .acertou(acertou_w), 
		  .fim_de_jogo(fim_w),
		  .db_jogada(s_jogada),
        .db_rodada(s_rodada), 
		  .db_gabarito(s_gab),
		  .reset_limpo(reset_limpo),
		  .db_botoes(leds)
    );

    control_unit UC (
        .clock(clock), 
		  .reset(reset_limpo), 
		  .jogada_feita(jogada_feita_w),
        .acertou(acertou_w), 
		  .fim_de_jogo(fim_w), 
		  .leds_rgb(leds_rgb),
        .limpaR(limpa_w), 
		  .registraR(registra_w),
        .zera_rodada(zera_rod_w), 
		  .conta_rodada(conta_rod_w),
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
        .echo(sensor_echo), .trigger(sensor_trigger),
        .medida(distancia_atual), .pronto(sensor_pronto),
        .db_estado(sensor_db_estado)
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

    hexa7seg HEX_ESTADO   (.hexa(s_estado), .display(db_estado));
    hexa7seg HEX_USER     (.hexa(s_jogada), .display(db_user));
    hexa7seg HEX_GAB      (.hexa(s_gab),    .display(db_gab));
    hexa7seg HEX_RODADA   (.hexa(s_rodada), .display(db_endereco));

endmodule