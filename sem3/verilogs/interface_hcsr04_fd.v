/* --------------------------------------------------------------------------
 *  Arquivo   : interface_hcsr04_fd.v
 * --------------------------------------------------------------------------
 *  Descricao : CODIGO DO fluxo de dados do circuito de interface  
 *              com sensor ultrassonico de distancia
 *              
 * --------------------------------------------------------------------------
 *  Revisoes  :
 *      Data        Versao  Autor             Descricao
 *      13/09/2026  2.0     T6BA3             versao em Verilog
 * --------------------------------------------------------------------------
 */
 
module interface_hcsr04_fd #(
    parameter integer TIMEOUT_ECHO_CICLOS = 50000000
) (
    input wire         clock,
    input wire         pulso,
    input wire         zera,
    input wire         gera,
    input wire         registra,
    input wire         medida_invalida,
    input wire         zera_timeout,
    input wire         conta_timeout,
    output wire        fim_trigger,
    output wire        fim_timeout,
    output wire        fim_medida,
    output wire        trigger,
    output wire [11:0] distancia
);

    // Sinais internos
    wire [11:0] s_medida;
    wire [11:0] s_medida_registrada = medida_invalida ? 12'h999 : s_medida;

    // (U1) pulso de 10us (500 clocks de 20ns)
    gerador_pulso #(
        .largura(500) 
    ) U1 (
        .clock (clock  ),
        .reset (zera   ),
        .gera  (gera   ),
        .para  (1'b0   ), 
        .pulso (trigger),
        .pronto(fim_trigger)
    );

    // (U2) medida em cm (R=2941 clocks)
    contador_cm #(
        .R(2941), 
        .N(12)
    ) U2 (
        .clock  (clock         ),
        .reset  (zera          ),
        .pulso  (pulso         ),
        .digito2(s_medida[11:8]),
        .digito1(s_medida[7:4] ),
        .digito0(s_medida[3:0] ),
        .fim    (              ),
        .pronto (fim_medida    )
    );

    generate
        if (TIMEOUT_ECHO_CICLOS > 0) begin : GEN_TIMEOUT
            contador_m #(
                .M(TIMEOUT_ECHO_CICLOS),
                .N(26)
            ) U_TIMEOUT (
                .clock   (clock),
                .zera_as (zera),
                .zera_s  (zera_timeout),
                .conta   (conta_timeout),
                .Q       (),
                .fim     (fim_timeout),
                .meio    ()
            );
        end else begin : GEN_SEM_TIMEOUT
            assign fim_timeout = 1'b0;
        end
    endgenerate

    // (U3) registrador
    registrador_n #(
        .N(12)
    ) U3 (
        .clock  (clock    ),
        .clear  (zera     ),
        .enable (registra ),
        .D      (s_medida_registrada ),
        .Q      (distancia)
    );

endmodule