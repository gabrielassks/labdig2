/* --------------------------------------------------------------------------
 *  Arquivo   : tx_serial_7E1_fd.v
 * --------------------------------------------------------------------------
 *  Descricao : fluxo de dados do transmissor serial assincrono 7E1.
 *              7 bits de dados, paridade par e 1 stop bit.
 *
 *              A palavra carregada e:
 *              repouso, start, D0..D6, paridade, stop
 *              e e deslocada pelo bit menos significativo.
 * --------------------------------------------------------------------------
 */

module tx_serial_7E1_fd (
    input  wire       clock,
    input  wire       reset,
    input  wire       zera,
    input  wire       conta,
    input  wire       carrega,
    input  wire       desloca,
    input  wire [6:0] dados_ascii,
    output wire       saida_serial,
    output wire       fim
);

    wire [10:0] s_dados;
    wire [10:0] s_saida;

    assign s_dados[0]   = 1'b1;              // repouso antes do start
    assign s_dados[1]   = 1'b0;              // start bit
    assign s_dados[8:2] = dados_ascii[6:0];  // D0 e enviado primeiro
    assign s_dados[9]   = ^dados_ascii;       // paridade par
    assign s_dados[10]  = 1'b1;              // 1 stop bit

    deslocador_n #(
        .N(11)
    ) U_DESLOCADOR (
        .clock         (clock),
        .reset         (reset),
        .carrega       (carrega),
        .desloca       (desloca),
        .entrada_serial(1'b1),
        .dados         (s_dados),
        .saida         (s_saida)
    );

    // Sao necessarios 11 deslocamentos para sair do repouso inicial,
    // transmitir start + 7 dados + paridade + stop e voltar ao repouso.
    contador_m #(
        .M(12),
        .N(4)
    ) U_CONTADOR_BITS (
        .clock  (clock),
        .zera_as(1'b0),
        .zera_s (zera),
        .conta  (conta),
        .Q      (),
        .fim    (fim),
        .meio   ()
    );

    assign saida_serial = s_saida[0];

endmodule
