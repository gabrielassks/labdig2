/* --------------------------------------------------------------------------
 *  Arquivo   : exp4_trena.v
 * --------------------------------------------------------------------------
 *  Descricao : modulo principal da Experiencia 4 - Trena Digital com
 *              Saida Serial.
 *
 *              IMPORTANTE: na DE0-CV, KEY0 e ativo em nivel baixo. Por isso
 *              a entrada fisica mensurar e invertida antes do detector de
 *              borda. Assim, pressionar KEY0 produz internamente uma borda
 *              de subida e somente uma medida e disparada por acionamento.
 * --------------------------------------------------------------------------
 */

module exp4_trena (
    input  wire       clock,
    input  wire       reset,
    input  wire       mensurar,
    input  wire       echo,
    output wire       trigger,
    output wire       saida_serial,
    output wire [6:0] medida0,
    output wire [6:0] medida1,
    output wire [6:0] medida2,
    output wire       pronto,
    output wire       db_mensurar,
    output wire       db_echo,
    output wire       db_trigger,
    output wire       db_saida_serial,
    output wire [6:0] db_estado
);

    wire        s_mensurar_ativo;
    wire        s_mensurar_pulso;
    wire        s_inicia_medida;
    wire        s_inicia_serial;
    wire [1:0]  s_sel_ascii;
    wire [11:0] s_medida_bcd;
    wire        s_medida_pronta;
    wire        s_serial_pronto;
    wire [3:0]  s_estado_trena;
    wire [3:0]  s_estado_sensor;
    wire [3:0]  s_estado_serial;
    wire        s_tick_serial;

    // KEY0: solto=1, pressionado=0. Internamente trabalhamos ativo em alto.
    assign s_mensurar_ativo = ~mensurar;

    // Uma pressao longa gera apenas um pulso de um clock.
    edge_detector U_ED_MENSURAR (
        .clock(clock),
        .reset(reset),
        .sinal(s_mensurar_ativo),
        .pulso(s_mensurar_pulso)
    );

    exp4_trena_uc U_UC (
        .clock         (clock),
        .reset         (reset),
        .mensurar      (s_mensurar_pulso),
        .medida_pronta (s_medida_pronta),
        .serial_pronto (s_serial_pronto),
        .inicia_medida (s_inicia_medida),
        .inicia_serial (s_inicia_serial),
        .sel_ascii     (s_sel_ascii),
        .db_estado     (s_estado_trena)
    );

    exp4_trena_fd U_FD (
        .clock           (clock),
        .reset           (reset),
        .echo            (echo),
        .inicia_medida   (s_inicia_medida),
        .inicia_serial   (s_inicia_serial),
        .sel_ascii       (s_sel_ascii),
        .trigger         (trigger),
        .saida_serial    (saida_serial),
        .medida_bcd      (s_medida_bcd),
        .medida_pronta   (s_medida_pronta),
        .serial_pronto   (s_serial_pronto),
        .db_estado_sensor(s_estado_sensor),
        .db_estado_serial(s_estado_serial),
        .db_tick_serial  (s_tick_serial)
    );

    // Apresentacao da medida BCD nos tres displays.
    hexa7seg U_HEX0 (
        .hexa   (s_medida_bcd[3:0]),
        .display(medida0)
    );

    hexa7seg U_HEX1 (
        .hexa   (s_medida_bcd[7:4]),
        .display(medida1)
    );

    hexa7seg U_HEX2 (
        .hexa   (s_medida_bcd[11:8]),
        .display(medida2)
    );

    // Estado global da operacao no HEX5.
    hexa7seg U_HEX5 (
        .hexa   (s_estado_trena),
        .display(db_estado)
    );

    // PRONTO indica que a medida exibida ja e valida e permanece ligado
    // ate o inicio da proxima medicao.
    assign pronto = s_medida_pronta;

    // Sinais de depuracao exigidos no roteiro.
    assign db_mensurar     = s_mensurar_ativo;
    assign db_echo         = echo;
    assign db_trigger      = trigger;
    assign db_saida_serial = saida_serial;

endmodule
