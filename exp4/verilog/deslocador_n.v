/* --------------------------------------------------------------------------
 *  Arquivo   : deslocador_n.v
 * --------------------------------------------------------------------------
 *  Descricao : registrador de deslocamento parametrizavel, usado pelo
 *              transmissor serial. A saida serial corresponde ao bit 0.
 * --------------------------------------------------------------------------
 */

module deslocador_n #(
    parameter N = 11
) (
    input  wire         clock,
    input  wire         reset,
    input  wire         carrega,
    input  wire         desloca,
    input  wire         entrada_serial,
    input  wire [N-1:0] dados,
    output wire [N-1:0] saida
);

    reg [N-1:0] reg_dados;

    always @(posedge clock or posedge reset) begin
        if (reset)
            reg_dados <= {N{1'b1}};
        else if (carrega)
            reg_dados <= dados;
        else if (desloca)
            reg_dados <= {entrada_serial, reg_dados[N-1:1]};
    end

    assign saida = reg_dados;

endmodule
