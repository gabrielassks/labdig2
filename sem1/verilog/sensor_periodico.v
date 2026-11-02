// Dispara uma medicao HC-SR04 aproximadamente a cada PERIODO_CICLOS.
// Nao inicia outra medicao ate receber pronto da anterior.
module sensor_periodico #(
    parameter integer PERIODO_CICLOS = 5000000 // 100 ms @ 50 MHz
)(
    input clock, input reset, input pronto,
    output reg medir
);
    reg [25:0] conta;
    reg [1:0] estado;
    always @(posedge clock or posedge reset) begin
        if (reset) begin conta <= 0; estado <= 0; medir <= 0; end
        else begin
            medir <= 0;
            case(estado)
                0: if (conta >= PERIODO_CICLOS-1) begin
                    conta <= 0; medir <= 1; estado <= 1;
                end else conta <= conta + 1'b1;
                1: if (!pronto) estado <= 2;
                2: if (pronto) estado <= 0;
                default: estado <= 0;
            endcase
        end
    end
endmodule
