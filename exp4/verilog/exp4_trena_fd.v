/* --------------------------------------------------------------------------
 *  Arquivo   : exp4_trena_fd.v
 * --------------------------------------------------------------------------
 *  Descricao : fluxo de dados da Trena Digital com Saida Serial.
 *              Integra a interface HC-SR04, conversao BCD->ASCII,
 *              multiplexador de caracteres e transmissor 115200/7E1.
 * --------------------------------------------------------------------------
 */

module exp4_trena_fd (
    input  wire        clock,
    input  wire        reset,
    input  wire        echo,
    input  wire        inicia_medida,
    input  wire        inicia_serial,
    input  wire [1:0]  sel_ascii,
    output wire        trigger,
    output wire        saida_serial,
    output wire [11:0] medida_bcd,
    output wire        medida_pronta,
    output wire        serial_pronto,
    output wire [3:0]  db_estado_sensor,
    output wire [3:0]  db_estado_serial,
    output wire        db_tick_serial
);

    wire [6:0] ascii_centena;
    wire [6:0] ascii_dezena;
    wire [6:0] ascii_unidade;
    wire [6:0] ascii_selecionado;

    interface_hcsr04 U_SENSOR (
        .clock    (clock),
        .reset    (reset),
        .medir    (inicia_medida),
        .echo     (echo),
        .trigger  (trigger),
        .medida   (medida_bcd),
        .pronto   (medida_pronta),
        .db_estado(db_estado_sensor)
    );

    // ASCII '0' = 30h. Como cada nibble ja esta em BCD, basta somar 48.
    assign ascii_centena = 7'd48 + medida_bcd[11:8];
    assign ascii_dezena  = 7'd48 + medida_bcd[7:4];
    assign ascii_unidade = 7'd48 + medida_bcd[3:0];

    // Ordem exigida pelo roteiro: centena, dezena, unidade e '#'.
    mux_4x1_n #(
        .BITS(7)
    ) U_MUX_ASCII (
        .D3     (7'h23),          // '#'
        .D2     (ascii_unidade),
        .D1     (ascii_dezena),
        .D0     (ascii_centena),
        .SEL    (sel_ascii),
        .MUX_OUT(ascii_selecionado)
    );

    tx_serial_7E1_core U_SERIAL (
        .clock       (clock),
        .reset       (reset),
        .partida     (inicia_serial),
        .dados_ascii (ascii_selecionado),
        .saida_serial(saida_serial),
        .pronto      (serial_pronto),
        .db_tick     (db_tick_serial),
        .db_estado   (db_estado_serial)
    );

endmodule
