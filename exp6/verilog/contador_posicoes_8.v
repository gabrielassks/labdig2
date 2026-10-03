module contador_posicoes_8 (
    input  wire       clock,
    input  wire       reset,
    input  wire       avance,
    output reg  [2:0] posicao
);

    always @(posedge clock or posedge reset) begin
        if (reset)
            posicao <= 3'b000;
        else if (avance)
            posicao <= posicao + 1'b1;
    end

endmodule
