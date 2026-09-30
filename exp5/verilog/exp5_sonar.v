module exp5_sonar #(
    parameter integer PERIODO_2S = 100000000,
    parameter integer TIMEOUT_ECHO_CICLOS = 1900000
) (
    input  wire clock,
    input  wire reset,
    input  wire ligar,
    input  wire echo,
    output wire trigger,
    output wire pwm,
    output wire saida_serial,
    output wire fim_posicao,
    output wire [6:0] HEX5,
    output wire [6:0] HEX4,
    output wire [6:0] HEX2,
    output wire [6:0] HEX1,
    output wire [6:0] HEX0
);

    wire reset_sistema = reset | ~ligar;
    wire medir;
    wire iniciar_tx;
    wire avancar_posicao;
    wire habilitar_tempo;
    wire fim_medida;
    wire fim_tx;
    wire fim_2seg;
    wire [2:0] db_posicao;
    wire [3:0] db_estado;
    wire [3:0] db_estado_sensor;
    wire [11:0] db_distancia;

    hexa7seg H5 (
        .hexa   (db_estado),
        .display(HEX5)
    );

    hexa7seg H4 (
        .hexa   (db_estado_sensor),
        .display(HEX4)
    );

    hexa7seg H2 (
        .hexa   (db_distancia[11:8]),
        .display(HEX2)
    );

    hexa7seg H1 (
        .hexa   (db_distancia[7:4]),
        .display(HEX1)
    );

    hexa7seg H0 (
        .hexa   (db_distancia[3:0]),
        .display(HEX0)
    );

    exp5_sonar_uc U_UC (
        .clock          (clock),
        .reset          (reset_sistema),
        .ligar          (ligar),
        .fim_medida     (fim_medida),
        .fim_tx         (fim_tx),
        .fim_2seg       (fim_2seg),
        .medir          (medir),
        .iniciar_tx     (iniciar_tx),
        .avancar_posicao(avancar_posicao),
        .habilitar_tempo(habilitar_tempo),
        .fim_posicao    (fim_posicao),
        .db_estado      (db_estado)
    );

    exp5_sonar_fd #(
        .PERIODO_2S(PERIODO_2S),
        .TIMEOUT_ECHO_CICLOS(TIMEOUT_ECHO_CICLOS)
    ) U_FD (
        .clock          (clock),
        .reset          (reset_sistema),
        .medir          (medir),
        .iniciar_tx     (iniciar_tx),
        .avancar_posicao(avancar_posicao),
        .habilitar_tempo(habilitar_tempo),
        .echo           (echo),
        .trigger        (trigger),
        .pwm            (pwm),
        .saida_serial   (saida_serial),
        .fim_medida     (fim_medida),
        .fim_tx         (fim_tx),
        .fim_2seg       (fim_2seg),
        .db_posicao     (db_posicao),
        .db_estado_sensor(db_estado_sensor),
        .db_distancia   (db_distancia)
    );

endmodule