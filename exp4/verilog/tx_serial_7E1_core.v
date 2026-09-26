/* --------------------------------------------------------------------------
 *  Arquivo   : tx_serial_7E1_core.v
 * --------------------------------------------------------------------------
 *  Descricao : componente interno de transmissao serial 115200/7E1.
 *              Refatorado da Experiencia 2: foram removidos detector de
 *              borda, displays e sinais de interface externa.
 * --------------------------------------------------------------------------
 */

module tx_serial_7E1_core (
    input  wire       clock,
    input  wire       reset,
    input  wire       partida,
    input  wire [6:0] dados_ascii,
    output wire       saida_serial,
    output wire       pronto,
    output wire       db_tick,
    output wire [3:0] db_estado
);

    wire s_zera;
    wire s_conta;
    wire s_carrega;
    wire s_desloca;
    wire s_tick;
    wire s_fim;

    tx_serial_7E1_fd U_FD (
        .clock       (clock),
        .reset       (reset),
        .zera        (s_zera),
        .conta       (s_conta),
        .carrega     (s_carrega),
        .desloca     (s_desloca),
        .dados_ascii (dados_ascii),
        .saida_serial(saida_serial),
        .fim         (s_fim)
    );

    tx_serial_uc U_UC (
        .clock    (clock),
        .reset    (reset),
        .partida  (partida),
        .tick     (s_tick),
        .fim      (s_fim),
        .zera     (s_zera),
        .conta    (s_conta),
        .carrega  (s_carrega),
        .desloca  (s_desloca),
        .pronto   (pronto),
        .db_estado(db_estado)
    );

    // 50 MHz / 115200 = 434,027... clocks por bit.
    contador_m #(
        .M(434),
        .N(9)
    ) U_BAUD (
        .clock  (clock),
        .zera_as(1'b0),
        .zera_s (s_zera),
        .conta  (1'b1),
        .Q      (),
        .fim    (s_tick),
        .meio   ()
    );

    assign db_tick = s_tick;

endmodule
