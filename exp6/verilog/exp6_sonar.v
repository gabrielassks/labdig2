module exp6_sonar #(
    parameter integer PERIODO_2S = 100000000,
    parameter integer TIMEOUT_ECHO_CICLOS = PERIODO_2S / 2
) (
    input  wire clock,
    input  wire reset,
    input  wire ligar,
    input  wire [1:0] sel_mux,
    input  wire entrada_serial,
    input  wire echo,
    output wire trigger,
    output wire pwm,
    output wire saida_serial,
    output wire fim_posicao,
    output wire [9:0] LEDR,
    output wire [6:0] HEX5,
    output wire [6:0] HEX4,
    output wire [6:0] HEX3,
    output wire [6:0] HEX2,
    output wire [6:0] HEX1,
    output wire [6:0] HEX0
);

    wire reset_sistema = reset | ~ligar;
    wire medir;
    wire iniciar_tx;
    wire avancar_posicao;
    wire zera_tempo;
    wire conta_tempo;
    wire fim_medida;
    wire fim_tx;
    wire fim_2seg;
    wire rx_pronto;
    wire [6:0] rx_dados;
    wire rx_paridade_par;
    wire [2:0] db_posicao;
    wire [3:0] db_estado;
    wire [3:0] db_estado_sensor;
    wire [11:0] db_distancia;
    wire db_modo;
    wire [23:0] db_angulo_ascii;
    wire [3:0] db_estado_tx_sonar;
    wire [2:0] db_indice_tx;
    wire [6:0] db_dado_tx;
    wire [3:0] db_estado_tx;
    wire [3:0] db_estado_rx;
    wire [23:0] dados_hex;

    hexa7seg H5 (
        .hexa   (dados_hex[23:20]),
        .display(HEX5)
    );

    hexa7seg H4 (
        .hexa   (dados_hex[19:16]),
        .display(HEX4)
    );

    hexa7seg H3 (
        .hexa   (dados_hex[15:12]),
        .display(HEX3)
    );

    hexa7seg H2 (
        .hexa   (dados_hex[11:8]),
        .display(HEX2)
    );

    hexa7seg H1 (
        .hexa   (dados_hex[7:4]),
        .display(HEX1)
    );

    hexa7seg H0 (
        .hexa   (dados_hex[3:0]),
        .display(HEX0)
    );

    mux_debug_sonar U_MUX_DEBUG (
        .sel_mux         (sel_mux),
        .posicao         (db_posicao),
        .estado_sensor   (db_estado_sensor),
        .distancia       (db_distancia),
        .pwm             (pwm),
        .echo            (echo),
        .trigger         (trigger),
        .db_modo         (db_modo),
        .estado_tx       (db_estado_tx),
        .dado_tx         (db_dado_tx),
        .estado_rx       (db_estado_rx),
        .dado_rx         (rx_dados),
        .pronto_rx       (rx_pronto),
        .paridade_par_rx (rx_paridade_par),
        .entrada_serial  (entrada_serial),
        .estado_tx_sonar (db_estado_tx_sonar),
        .indice_tx       (db_indice_tx),
        .dado_sonar      (db_dado_tx),
        .estado_sonar    (db_estado),
        .angulo_ascii    (db_angulo_ascii),
        .iniciar_tx      (iniciar_tx),
        .medir           (medir),
        .dados_hex       (dados_hex),
        .dados_led       (LEDR)
    );

    exp6_sonar_uc U_UC (
        .clock          (clock),
        .reset          (reset_sistema),
        .ligar          (ligar),
        .fim_medida     (fim_medida),
        .fim_tx         (fim_tx),
        .fim_2seg       (fim_2seg),
        .rx_pronto      (rx_pronto),
        .rx_dados       (rx_dados),
        .rx_paridade_par(rx_paridade_par),
        .medir          (medir),
        .iniciar_tx     (iniciar_tx),
        .avancar_posicao(avancar_posicao),
        .zera_tempo     (zera_tempo),
        .conta_tempo    (conta_tempo),
        .fim_posicao    (fim_posicao),
        .db_modo        (db_modo),
        .db_estado      (db_estado)
    );

    exp6_sonar_fd #(
        .PERIODO_2S(PERIODO_2S),
        .TIMEOUT_ECHO_CICLOS(TIMEOUT_ECHO_CICLOS)
    ) U_FD (
        .clock          (clock),
        .reset          (reset_sistema),
        .medir          (medir),
        .iniciar_tx     (iniciar_tx),
        .avancar_posicao(avancar_posicao),
        .zera_tempo     (zera_tempo),
        .conta_tempo    (conta_tempo),
        .echo           (echo),
        .entrada_serial (entrada_serial),
        .trigger        (trigger),
        .pwm            (pwm),
        .saida_serial   (saida_serial),
        .fim_medida     (fim_medida),
        .fim_tx         (fim_tx),
        .fim_2seg       (fim_2seg),
        .db_posicao     (db_posicao),
        .db_estado_sensor(db_estado_sensor),
        .db_distancia   (db_distancia),
        .rx_pronto      (rx_pronto),
        .rx_dados       (rx_dados),
        .rx_paridade_par(rx_paridade_par),
        .db_angulo_ascii(db_angulo_ascii),
        .db_estado_tx_sonar(db_estado_tx_sonar),
        .db_indice_tx   (db_indice_tx),
        .db_dado_tx     (db_dado_tx),
        .db_estado_tx   (db_estado_tx),
        .db_estado_rx   (db_estado_rx)
    );

endmodule