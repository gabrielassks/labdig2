module controle_servo_8 (
    input  wire       clock,
    input  wire       reset,
    input  wire [2:0] posicao,
    output wire       controle,
    output wire       db_controle,
    output wire       db_reset,
    output wire [2:0] db_posicao
);

    localparam integer PERIODO_PWM = 1000000;

    reg [19:0] contador_periodo;
    reg [16:0] largura_pulso;
    reg pwm_reg;

    always @(posedge clock or posedge reset) begin
        if (reset) begin
            contador_periodo <= 20'd0;
            largura_pulso <= 17'd35000;
            pwm_reg <= 1'b0;
        end else begin
            pwm_reg <= (contador_periodo < largura_pulso);

            if (contador_periodo == PERIODO_PWM - 1) begin
                contador_periodo <= 20'd0;
                case (posicao)
                    3'b000: largura_pulso <= 17'd35000;
                    3'b001: largura_pulso <= 17'd45700;
                    3'b010: largura_pulso <= 17'd56450;
                    3'b011: largura_pulso <= 17'd67150;
                    3'b100: largura_pulso <= 17'd77850;
                    3'b101: largura_pulso <= 17'd88550;
                    3'b110: largura_pulso <= 17'd99300;
                    3'b111: largura_pulso <= 17'd110000;
                    default: largura_pulso <= 17'd35000;
                endcase
            end else begin
                contador_periodo <= contador_periodo + 1'b1;
            end
        end
    end

    assign controle = pwm_reg;
    assign db_controle = pwm_reg;
    assign db_reset = reset;
    assign db_posicao = posicao;

endmodule
