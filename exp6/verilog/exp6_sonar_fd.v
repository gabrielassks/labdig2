module exp6_sonar_fd #(
    parameter integer PERIODO_2S = 100000000,
    parameter integer TIMEOUT_ECHO_CICLOS = PERIODO_2S / 2
) (
    input  wire       clock,
    input  wire       reset,
    input  wire       medir,
    input  wire       iniciar_tx,
    input  wire       avancar_posicao,
    input  wire       zera_tempo,
    input  wire       conta_tempo,
    input  wire       echo,
    input  wire       entrada_serial,
    output wire       trigger,
    output wire       pwm,
    output wire       saida_serial,
    output wire       fim_medida,
    output wire       fim_tx,
    output wire       fim_2seg,
    output wire [2:0] db_posicao,
    output wire [3:0] db_estado_sensor,
    output wire [11:0] db_distancia,
    output wire       rx_pronto,
    output wire [6:0] rx_dados,
    output wire       rx_paridade_par,
    output wire [23:0] db_angulo_ascii,
    output wire [3:0] db_estado_tx_sonar,
    output wire [2:0] db_indice_tx,
    output wire [6:0] db_dado_tx,
    output wire [3:0] db_estado_tx,
    output wire [3:0] db_estado_rx
);

    wire [2:0] posicao;
    wire [23:0] angulo_ascii;
    wire [11:0] distancia_bcd;
    wire [3:0] estado_medida;
    wire rx_paridade;
    wire [3:0] estado_tx_sonar;
    wire [2:0] indice_tx;
    wire [6:0] dado_tx;
    wire [3:0] estado_tx;
    wire [3:0] estado_rx;

    contador_posicoes_8 U_CONTADOR_POSICOES (
        .clock  (clock),
        .reset  (reset),
        .avance (avancar_posicao),
        .posicao(posicao)
    );

    rom_angulos_8x24 U_ROM_ANGULOS (
        .endereco(posicao),
        .saida   (angulo_ascii)
    );

    controle_servo_8 U_SERVO (
        .clock      (clock),
        .reset      (reset),
        .posicao    (posicao),
        .controle   (pwm),
        .db_controle(),
        .db_reset   (),
        .db_posicao ()
    );

    interface_hcsr04 #(
        .TIMEOUT_ECHO_CICLOS(TIMEOUT_ECHO_CICLOS)
    ) U_SENSOR (
        .clock    (clock),
        .reset    (reset),
        .medir    (medir),
        .echo     (echo),
        .trigger  (trigger),
        .medida   (distancia_bcd),
        .pronto   (fim_medida),
        .db_estado(estado_medida)
    );

    transmite_dados_sonar U_TX_BLOCO (
        .clock        (clock),
        .reset        (reset),
        .partida      (iniciar_tx),
        .angulo_ascii (angulo_ascii),
        .distancia_bcd(distancia_bcd),
        .saida_serial (saida_serial),
        .fim_tx       (fim_tx),
        .db_estado           (estado_tx_sonar),
        .db_indice           (indice_tx),
        .db_dados_ascii      (dado_tx),
        .db_estado_caractere (estado_tx)
    );

    rx_serial_7E1 U_RX_SERIAL (
        .clock       (clock),
        .reset       (reset),
        .RX          (entrada_serial),
        .pronto      (rx_pronto),
        .dados_ascii (rx_dados),
        .paridade    (rx_paridade),
        .paridade_par(rx_paridade_par),
        .db_clock    (),
        .db_tick     (),
        .db_estado   (estado_rx)
    );

    contador_m #(
        .M(PERIODO_2S),
        .N(27)
    ) U_CONTADOR_INTERVALO (
        .clock   (clock),
        .zera_as (reset),
        .zera_s  (zera_tempo),
        .conta   (conta_tempo),
        .Q       (),
        .fim     (fim_2seg),
        .meio    ()
    );

    assign db_posicao = posicao;
    assign db_estado_sensor = estado_medida;
    assign db_distancia = distancia_bcd;
    assign db_angulo_ascii = angulo_ascii;
    assign db_estado_tx_sonar = estado_tx_sonar;
    assign db_indice_tx = indice_tx;
    assign db_dado_tx = dado_tx;
    assign db_estado_tx = estado_tx;
    assign db_estado_rx = estado_rx;

endmodule