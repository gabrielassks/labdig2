module temporizador_sonar #(
    parameter integer DURACAO = 100000000
) (
    input  wire clock,
    input  wire reset,
    input  wire habilita,
    output wire fim_2seg
);

    reg [31:0] contador;

    always @(posedge clock or posedge reset) begin
        if (reset)
            contador <= 32'd0;
        else if (!habilita)
            contador <= 32'd0;
        else if (contador < DURACAO)
            contador <= contador + 1'b1;
    end

    assign fim_2seg = (contador >= DURACAO);

endmodule
