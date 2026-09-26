/* --------------------------------------------------------------------------
 *  Arquivo   : exp4_trena_tb.v
 * --------------------------------------------------------------------------
 *  Descricao : testbench da Trena Digital com Saida Serial.
 *              Segue a estrutura sugerida pelo professor:
 *              - aciona mensurar
 *              - aguarda 400 us
 *              - gera ECHO com largura de cada caso
 *              - verifica medida e quatro caracteres seriais
 * --------------------------------------------------------------------------
 */

`timescale 1ns/1ns

module exp4_trena_tb;

    reg clock_in = 1'b0;
    reg reset_in = 1'b0;
    reg mensurar_in = 1'b1; // KEY0 solto (ativo em nivel baixo)
    reg echo_in = 1'b0;

    wire trigger_out;
    wire saida_serial_out;
    wire [6:0] medida0_out;
    wire [6:0] medida1_out;
    wire [6:0] medida2_out;
    wire pronto_out;
    wire db_mensurar_out;
    wire db_echo_out;
    wire db_trigger_out;
    wire db_saida_serial_out;
    wire [6:0] db_estado_out;

    parameter CLOCK_PERIOD = 20;    // 50 MHz
    parameter BIT_TIME     = 8680;  // 434 clocks * 20 ns = 8,680 us

    exp4_trena dut (
        .clock          (clock_in),
        .reset          (reset_in),
        .mensurar       (mensurar_in),
        .echo           (echo_in),
        .trigger        (trigger_out),
        .saida_serial   (saida_serial_out),
        .medida0        (medida0_out),
        .medida1        (medida1_out),
        .medida2        (medida2_out),
        .pronto         (pronto_out),
        .db_mensurar    (db_mensurar_out),
        .db_echo        (db_echo_out),
        .db_trigger     (db_trigger_out),
        .db_saida_serial(db_saida_serial_out),
        .db_estado      (db_estado_out)
    );

    always #(CLOCK_PERIOD/2) clock_in = ~clock_in;

    task pressiona_mensurar;
        begin
            @(negedge clock_in);
            mensurar_in = 1'b0;
            #(5*CLOCK_PERIOD);
            mensurar_in = 1'b1;
        end
    endtask

    task recebe_char_7e1;
        output [6:0] dado;
        reg paridade;
        reg stop_bit;
        integer i;
        begin
            // Espera start bit.
            @(negedge saida_serial_out);
            #(BIT_TIME/2);
            if (saida_serial_out !== 1'b0)
                $display("ERRO: start bit invalido em t=%0t", $time);

            // Amostra no centro de D0..D6.
            for (i = 0; i < 7; i = i + 1) begin
                #(BIT_TIME);
                dado[i] = saida_serial_out;
            end

            #(BIT_TIME);
            paridade = saida_serial_out;

            #(BIT_TIME);
            stop_bit = saida_serial_out;

            if ((^dado) !== paridade)
                $display("ERRO: paridade incorreta para ASCII %h em t=%0t", dado, $time);

            if (stop_bit !== 1'b1)
                $display("ERRO: stop bit invalido em t=%0t", $time);
        end
    endtask

    task executa_caso;
        input [31:0] largura_echo_us;
        input [6:0] esperado0;
        input [6:0] esperado1;
        input [6:0] esperado2;
        input [6:0] esperado3;
        reg [6:0] recebido0;
        reg [6:0] recebido1;
        reg [6:0] recebido2;
        reg [6:0] recebido3;
        begin
            $display("Caso: ECHO = %0d us", largura_echo_us);

            pressiona_mensurar;

            // Tempo tipico entre TRIGGER e ECHO sugerido no roteiro.
            #(400_000);
            echo_in = 1'b1;
            #(largura_echo_us * 1000);
            echo_in = 1'b0;

            // A medida deve ficar pronta e permanecer valida.
            wait (pronto_out == 1'b1);

            // Recebe centena, dezena, unidade e '#'.
            recebe_char_7e1(recebido0);
            recebe_char_7e1(recebido1);
            recebe_char_7e1(recebido2);
            recebe_char_7e1(recebido3);

            if (recebido0 !== esperado0 ||
                recebido1 !== esperado1 ||
                recebido2 !== esperado2 ||
                recebido3 !== esperado3) begin
                $display("ERRO serial: recebido %c%c%c%c, esperado %c%c%c%c",
                         recebido0, recebido1, recebido2, recebido3,
                         esperado0, esperado1, esperado2, esperado3);
            end else begin
                $display("OK serial: %c%c%c%c", recebido0, recebido1, recebido2, recebido3);
            end

            #(100_000);
        end
    endtask

    initial begin
        $display("Inicio das simulacoes da Experiencia 4");

        #(2*CLOCK_PERIOD);
        reset_in = 1'b1;
        #(2_000);
        reset_in = 1'b0;
        #(100_000);

        // 294 us ~ 5 cm
        executa_caso(294,   7'h30, 7'h30, 7'h35, 7'h23); // "005#"

        // 2941 us ~ 50 cm
        executa_caso(2941,  7'h30, 7'h35, 7'h30, 7'h23); // "050#"

        // ~10,118 ms ~ 172 cm
        executa_caso(10118, 7'h31, 7'h37, 7'h32, 7'h23); // "172#"

        $display("Fim das simulacoes");
        $stop;
    end

endmodule
