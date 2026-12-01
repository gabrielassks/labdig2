/* -------------------------------------------------------------
 * Arquivo   : diagnostico_gpio.v
 *--------------------------------------------------------------
 * Descricao : "localizador de pino" para conferir a fiacao do
 *             controle impresso na DE0-CV.
 *
 *  Todos os 36 pinos de GPIO_0 (JP1) e GPIO_1 (JP2) viram entradas com
 *  pull-up interno. Ao apertar um botao (que liga o pino ao GND), os
 *  displays mostram QUAL pino foi puxado para 0 (o de maior numero, se
 *  houver varios; o echo do HC-SR04 em GPIO_1_D3 costuma ficar em 0):
 *
 *    HEX1 HEX0 : numero do sinal GPIO_1_Dnn  (ex.: 25 = GPIO_1_D25)
 *    HEX3 HEX2 : numero do sinal GPIO_0_Dnn
 *    HEX5 HEX4 : numero do PINO FISICO no conector JP2 (1..40)
 *    "--"      : nenhum pino daquele header esta em 0
 *
 *    LEDR0 : algum pino de GPIO_1 em 0     LEDR1 : mais de um em 0
 *    LEDR2 : algum pino de GPIO_0 em 0     LEDR3 : mais de um em 0
 *
 *  Esperado no LiteralMente (projeto literalmente_circuito):
 *    botao_iniciar -> GPIO_1_D5 (pino 6)     botao_sistema -> GPIO_1_D7 (pino 8)
 *    (GPIO_1_D25/PIN_E16 e GPIO_1_D27/PIN_F15 estao queimados nesta placa)
 *    botoes[0..3]  -> GPIO_1_D29/D31/D33/D35 (pinos 34/36/38/40)
 *--------------------------------------------------------------
 */
module diagnostico_gpio (
    input  [35:0] gpio0,
    input  [35:0] gpio1,
    output [6:0]  HEX0, HEX1, HEX2, HEX3, HEX4, HEX5,
    output [3:0]  LEDR
);

    // Indice do pino em 0 de MAIOR numero (63 = nenhum). Maior, e nao menor, porque
    // o echo do HC-SR04 (GPIO_1_D3) fica em 0 quase o tempo todo e esconderia os botoes.
    function [5:0] maior_baixo(input [35:0] v);
        integer i;
        begin
            maior_baixo = 6'd63;
            for (i = 0; i < 36; i = i + 1)
                if (v[i] == 1'b0) maior_baixo = i[5:0];
        end
    endfunction

    function [5:0] conta_baixos(input [35:0] v);
        integer i;
        begin
            conta_baixos = 0;
            for (i = 0; i < 36; i = i + 1)
                if (v[i] == 1'b0) conta_baixos = conta_baixos + 1'b1;
        end
    endfunction

    // GPIO_x_Dn -> pino fisico do conector 2x20 (pinos 11/12 e 29/30 sao alimentacao)
    function [5:0] pino_fisico(input [5:0] n);
        begin
            if (n == 6'd63)     pino_fisico = 6'd63;
            else if (n <= 9)    pino_fisico = n + 6'd1;
            else if (n <= 25)   pino_fisico = n + 6'd3;
            else                pino_fisico = n + 6'd5;
        end
    endfunction

    // Digito decimal -> 7 segmentos ativos em 0 ({g,f,e,d,c,b,a}); 10 = '-'
    function [6:0] seg(input [3:0] d);
        case (d)
            4'd0: seg = 7'b1000000;  4'd1: seg = 7'b1111001;
            4'd2: seg = 7'b0100100;  4'd3: seg = 7'b0110000;
            4'd4: seg = 7'b0011001;  4'd5: seg = 7'b0010010;
            4'd6: seg = 7'b0000010;  4'd7: seg = 7'b1111000;
            4'd8: seg = 7'b0000000;  4'd9: seg = 7'b0010000;
            default: seg = 7'b0111111; // '-'
        endcase
    endfunction

    function [13:0] dois_digitos(input [5:0] n); // {dezena, unidade}
        begin
            if (n == 6'd63) dois_digitos = {seg(4'd10), seg(4'd10)};
            else            dois_digitos = {seg(n / 10), seg(n % 10)};
        end
    endfunction

    wire [5:0] n1 = maior_baixo(gpio1);
    wire [5:0] n0 = maior_baixo(gpio0);

    assign {HEX1, HEX0} = dois_digitos(n1);
    assign {HEX3, HEX2} = dois_digitos(n0);
    assign {HEX5, HEX4} = dois_digitos(pino_fisico(n1));

    assign LEDR[0] = (n1 != 6'd63);
    assign LEDR[1] = (conta_baixos(gpio1) > 1);
    assign LEDR[2] = (n0 != 6'd63);
    assign LEDR[3] = (conta_baixos(gpio0) > 1);
endmodule
