module controle_servo (
    input  wire       clock,
    input  wire       reset,
    input  wire [1:0] posicao,
    output wire       controle,
    output wire       db_controle,
    output wire       db_reset,
    output wire [1:0] db_posicao
);

// Instanciação do gerador PWM
// Considerando clock de 50 MHz (período de 20 ns):
// - 1.000.000 ciclos = 20 ms (50 Hz)
// -    50.000 ciclos = 1.0 ms (0°)
// -    75.000 ciclos = 1.5 ms (90°)
// -   100.000 ciclos = 2.0 ms (180°)
circuito_pwm #(
    .conf_periodo (1000000), // 20 ms
    .largura_00   (0),       // Sem pulso (ou altere para 50000 se quiser 0°)
    .largura_01   (50000),   // 1.0 ms
    .largura_10   (75000),   // 1.5 ms
    .largura_11   (100000)   // 2.0 ms
) servo (
    .clock   (clock),
    .reset   (reset),
    .largura (posicao),
    .pwm     (controle),
    .db_pwm  (db_controle)
);

// Atribuições para os sinais de depuração
assign db_reset   = reset;
assign db_posicao = posicao;

endmodule