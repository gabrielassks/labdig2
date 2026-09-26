`timescale 1ns/1ns

module controle_servo_8_tb;

    localparam integer CLOCK_PERIOD = 20;

    reg clock = 1'b0;
    reg reset = 1'b1;
    reg [2:0] posicao = 3'b000;
    wire controle;
    wire db_controle;
    wire db_reset;
    wire [2:0] db_posicao;

    reg [31:0] larguras_esperadas [0:7];
    integer indice;
    time inicio_pulso;
    time largura_observada;

    always #(CLOCK_PERIOD/2) clock = ~clock;

    controle_servo_8 dut (
        .clock      (clock),
        .reset      (reset),
        .posicao    (posicao),
        .controle   (controle),
        .db_controle(db_controle),
        .db_reset   (db_reset),
        .db_posicao (db_posicao)
    );

    initial begin
        larguras_esperadas[0] = 35000;
        larguras_esperadas[1] = 45700;
        larguras_esperadas[2] = 56450;
        larguras_esperadas[3] = 67150;
        larguras_esperadas[4] = 77850;
        larguras_esperadas[5] = 88550;
        larguras_esperadas[6] = 99300;
        larguras_esperadas[7] = 110000;

        #35;
        reset = 1'b0;

        for (indice = 0; indice < 8; indice = indice + 1) begin
            posicao = indice[2:0];
            @(posedge controle);
            inicio_pulso = $time;
            @(negedge controle);
            largura_observada = $time - inicio_pulso;

            if (db_posicao !== indice[2:0])
                $fatal(1, "Posicao %0d: db_posicao=%b", indice, db_posicao);
            if (largura_observada != larguras_esperadas[indice] * CLOCK_PERIOD)
                $fatal(1, "Posicao %0d: largura esperada %0d clocks, observada %0d clocks",
                       indice, larguras_esperadas[indice],
                       largura_observada / CLOCK_PERIOD);

            $display("Posicao %0d: pulso de %0d clocks aprovado",
                     indice, largura_observada / CLOCK_PERIOD);
        end

        $display("Testbench controle_servo_8 aprovado");
        $finish;
    end

    initial begin
        #200_000_000;
        $fatal(1, "Timeout no testbench controle_servo_8");
    end

endmodule
