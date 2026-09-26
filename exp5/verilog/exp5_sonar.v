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
    output wire fim_posicao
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
        .db_posicao     (db_posicao)
    );

endmodule