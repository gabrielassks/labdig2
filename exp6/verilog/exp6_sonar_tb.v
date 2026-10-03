`timescale 1ns/1ns

module exp6_sonar_tb;

    parameter integer PERIODO_TESTE = 100000;
    localparam CLOCK_PERIOD = 20;
    localparam BIT_TIME = 8680;

    reg clock = 1'b0;
    reg reset = 1'b1;
    reg ligar = 1'b0;
    reg entrada_serial = 1'b1;
    reg echo = 1'b0;
    wire trigger;
    wire pwm;
    wire saida_serial;
    wire fim_posicao;
    wire [9:0] LEDR;
    wire [6:0] HEX5;
    wire [6:0] HEX4;
    wire [6:0] HEX3;
    wire [6:0] HEX2;
    wire [6:0] HEX1;
    wire [6:0] HEX0;

    reg [23:0] angulos_esperados [0:7];
    integer quantidade_fim_posicao = 0;
    integer quantidade_bordas_seriais = 0;
    integer ciclos_temporizador = 0;
    integer bordas_antes_desligar;
    integer stim_frame_index;
    integer receive_frame_index;
    integer char_index;
    reg [6:0] recebido;
    time instante_fim_posicao;
    time instante_trigger;

    wire [6:0] HEX5_esperado;
    wire [6:0] HEX4_esperado;
    wire [6:0] HEX3_esperado;
    wire [6:0] HEX2_esperado;
    wire [6:0] HEX1_esperado;
    wire [6:0] HEX0_esperado;

    always #(CLOCK_PERIOD/2) clock = ~clock;

    exp6_sonar #(
        .PERIODO_2S(PERIODO_TESTE),
        .TIMEOUT_ECHO_CICLOS(PERIODO_TESTE / 2)
    ) dut (
        .clock       (clock),
        .reset       (reset),
        .ligar       (ligar),
        .sel_mux     (2'b00),
        .entrada_serial(entrada_serial),
        .echo        (echo),
        .trigger     (trigger),
        .pwm         (pwm),
        .saida_serial(saida_serial),
        .fim_posicao (fim_posicao),
        .LEDR        (LEDR),
        .HEX5        (HEX5),
        .HEX4        (HEX4),
        .HEX3        (HEX3),
        .HEX2        (HEX2),
        .HEX1        (HEX1),
        .HEX0        (HEX0)
    );

    hexa7seg H5_ESPERADO (.hexa({1'b0, dut.db_posicao}),
                          .display(HEX5_esperado));
    hexa7seg H4_ESPERADO (.hexa(dut.db_estado_sensor),
                          .display(HEX4_esperado));
    hexa7seg H3_ESPERADO (.hexa({pwm, echo, trigger, dut.db_modo}),
                          .display(HEX3_esperado));
    hexa7seg H2_ESPERADO (.hexa(dut.db_distancia[11:8]),
                          .display(HEX2_esperado));
    hexa7seg H1_ESPERADO (.hexa(dut.db_distancia[7:4]),
                          .display(HEX1_esperado));
    hexa7seg H0_ESPERADO (.hexa(dut.db_distancia[3:0]),
                          .display(HEX0_esperado));

    always @(negedge clock) begin
        if (dut.db_modo !== 1'b0)
            $fatal(1, "Modo mudou sem comando serial");

        if (HEX5 !== HEX5_esperado ||
            HEX4 !== HEX4_esperado ||
            HEX3 !== HEX3_esperado ||
            HEX2 !== HEX2_esperado ||
            HEX1 !== HEX1_esperado ||
            HEX0 !== HEX0_esperado)
            $fatal(1, "Displays nao correspondem aos estados/distancia internos");
    end

    always @(posedge fim_posicao)
        quantidade_fim_posicao = quantidade_fim_posicao + 1;

    always @(negedge saida_serial)
        if (ligar)
            quantidade_bordas_seriais = quantidade_bordas_seriais + 1;

    always @(posedge clock) begin
        if (!dut.U_FD.conta_tempo)
            ciclos_temporizador <= 0;
        else begin
            ciclos_temporizador <= ciclos_temporizador + 1;
            if (dut.U_FD.fim_2seg && ciclos_temporizador != PERIODO_TESTE - 1)
                $fatal(1, "Temporizador terminou apos %0d ciclos; esperado %0d",
                       ciclos_temporizador, PERIODO_TESTE - 1);
        end
    end

    task automatic recebe_caractere(output reg [6:0] caractere);
        reg paridade;
        reg stop_bit;
        integer bit_index;
        begin
            @(negedge saida_serial);
            #(BIT_TIME/2);
            if (saida_serial !== 1'b0)
                $fatal(1, "Start bit invalido no registro %0d caractere %0d",
                      receive_frame_index, char_index);

            for (bit_index = 0; bit_index < 7; bit_index = bit_index + 1) begin
                #(BIT_TIME);
                caractere[bit_index] = saida_serial;
            end

            #(BIT_TIME);
            paridade = saida_serial;
            #(BIT_TIME);
            stop_bit = saida_serial;

            if ((^caractere) !== paridade)
                $fatal(1, "Paridade invalida no registro %0d caractere %0d",
                      receive_frame_index, char_index);
            if (stop_bit !== 1'b1)
                $fatal(1, "Stop bit invalido no registro %0d caractere %0d",
                      receive_frame_index, char_index);
        end
    endtask

    task automatic verifica_caractere(input reg [6:0] esperado);
        begin
            recebe_caractere(recebido);
            if (recebido !== esperado)
                $fatal(1, "Registro %0d caractere %0d: esperado %h, recebido %h",
                      receive_frame_index, char_index, esperado, recebido);
        end
    endtask

    initial begin
        angulos_esperados[0] = 24'h303230;
        angulos_esperados[1] = 24'h303430;
        angulos_esperados[2] = 24'h303630;
        angulos_esperados[3] = 24'h303830;
        angulos_esperados[4] = 24'h313030;
        angulos_esperados[5] = 24'h313230;
        angulos_esperados[6] = 24'h313430;
        angulos_esperados[7] = 24'h313630;

        #40;
        reset = 1'b0;
        #100_000;
        ligar = 1'b1;

        fork
            begin
                for (stim_frame_index = 0; stim_frame_index < 11;
                     stim_frame_index = stim_frame_index + 1) begin
                    @(posedge trigger);
                    instante_trigger = $time;
                    if (dut.U_FD.db_posicao !== stim_frame_index % 8)
                        $fatal(1, "Posicao %0d: esperado %0d",
                               stim_frame_index, stim_frame_index % 8);
                    if (stim_frame_index > 0 &&
                        instante_trigger - instante_fim_posicao <
                        (PERIODO_TESTE - 1) * CLOCK_PERIOD)
                        $fatal(1, "Temporizador menor que %0d ciclos", PERIODO_TESTE);

                    if (stim_frame_index < 9) begin
                        #400_000;
                        echo = 1'b1;
                        #294_000;
                        echo = 1'b0;
                    end else if (stim_frame_index == 10) begin
                        #400_000;
                        echo = 1'b1;
                    end
                    wait (fim_posicao);
                    echo = 1'b0;
                    instante_fim_posicao = $time;
                    #1;
                    if (quantidade_fim_posicao != stim_frame_index + 1)
                        $fatal(1, "Pulso fim_posicao ausente/duplicado no registro %0d",
                               stim_frame_index);

                    if (PERIODO_TESTE >= 10000)
                        #100_000;
                end

                @(posedge trigger);
                instante_trigger = $time;
                if (dut.U_FD.db_posicao !== 3'd3)
                    $fatal(1, "Varredura nao avancou apos timeout; esperado posicao 3, recebido %0d",
                           dut.U_FD.db_posicao);
                if (instante_trigger - instante_fim_posicao <
                    (PERIODO_TESTE - 1) * CLOCK_PERIOD)
                    $fatal(1, "Nova medida apos timeout iniciou antes do intervalo configurado");

                #400_000;
                echo = 1'b1;
                #294_000;
                echo = 1'b0;
                @(negedge saida_serial);
                #(BIT_TIME * 3);
                bordas_antes_desligar = quantidade_bordas_seriais;
                ligar = 1'b0;
                #1;
                if (trigger !== 1'b0 || saida_serial !== 1'b1 || fim_posicao !== 1'b0)
                    $fatal(1, "Saidas nao foram interrompidas ao desligar");
                #500_000;
                if (quantidade_fim_posicao != 11 ||
                    quantidade_bordas_seriais != bordas_antes_desligar)
                    $fatal(1, "Houve atividade depois de desligar");

                $display("Sistema sonar aprovado com PERIODO_2S=%0d ciclos", PERIODO_TESTE);
                $finish;
            end

            begin
                for (receive_frame_index = 0; receive_frame_index < 11;
                     receive_frame_index = receive_frame_index + 1) begin
                    for (char_index = 0; char_index < 8; char_index = char_index + 1) begin
                        case (char_index)
                            0: verifica_caractere(angulos_esperados[receive_frame_index % 8][23:16]);
                            1: verifica_caractere(angulos_esperados[receive_frame_index % 8][15:8]);
                            2: verifica_caractere(angulos_esperados[receive_frame_index % 8][7:0]);
                            3: verifica_caractere(7'h2c);
                            4: verifica_caractere(receive_frame_index >= 9 ? 7'h39 : 7'h30);
                            5: verifica_caractere(receive_frame_index >= 9 ? 7'h39 : 7'h30);
                            6: verifica_caractere(receive_frame_index >= 9 ? 7'h39 : 7'h35);
                            7: verifica_caractere(7'h23);
                        endcase
                    end
                end
            end
        join
    end

    initial begin
        #60_000_000;
        $fatal(1, "Timeout no testbench do sistema sonar");
    end

endmodule