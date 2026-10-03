`timescale 1ns/1ns

module exp6_modes_tb;

    localparam integer CLOCK_PERIOD = 20;
    localparam integer BIT_TIME = 434 * CLOCK_PERIOD;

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
    wire [6:0] HEX5, HEX4, HEX3, HEX2, HEX1, HEX0;

    integer ciclos_fim_posicao = 0;
    integer pulsos_trigger = 0;
    integer bordas_serial = 0;
    integer mudancas_posicao = 0;
    integer posicao_pausada;
    integer mudancas_antes;
    reg [2:0] ultima_posicao = 3'd0;

    always #(CLOCK_PERIOD / 2) clock = ~clock;

    exp6_sonar #(
        .PERIODO_2S(10000),
        .TIMEOUT_ECHO_CICLOS(600)
    ) dut (
        .clock         (clock),
        .reset         (reset),
        .ligar         (ligar),
        .sel_mux       (2'b00),
        .entrada_serial(entrada_serial),
        .echo          (echo),
        .trigger       (trigger),
        .pwm           (pwm),
        .saida_serial  (saida_serial),
        .fim_posicao   (fim_posicao),
        .LEDR          (LEDR),
        .HEX5          (HEX5),
        .HEX4          (HEX4),
        .HEX3          (HEX3),
        .HEX2          (HEX2),
        .HEX1          (HEX1),
        .HEX0          (HEX0)
    );

    always @(posedge fim_posicao)
        ciclos_fim_posicao = ciclos_fim_posicao + 1;

    always @(posedge clock) begin
        if (reset) begin
            ultima_posicao <= 3'd0;
            mudancas_posicao <= 0;
        end else if (dut.U_FD.db_posicao !== ultima_posicao) begin
            ultima_posicao <= dut.U_FD.db_posicao;
            mudancas_posicao <= mudancas_posicao + 1;
        end
    end

    always @(posedge trigger)
        pulsos_trigger = pulsos_trigger + 1;

    always @(negedge saida_serial)
        if (ligar)
            bordas_serial = bordas_serial + 1;

    task envia_caractere;
        input [6:0] caractere;
        input erro_paridade;
        reg paridade;
        integer bit_num;
        begin
            @(negedge clock);
            entrada_serial = 1'b0;
            #(BIT_TIME);
            for (bit_num = 0; bit_num < 7; bit_num = bit_num + 1) begin
                entrada_serial = caractere[bit_num];
                #(BIT_TIME);
            end
            paridade = ^caractere;
            if (erro_paridade)
                paridade = ~paridade;
            entrada_serial = paridade;
            #(BIT_TIME);
            entrada_serial = 1'b1;
            #(BIT_TIME);
        end
    endtask

    task espera_modo;
        input modo_esperado;
        integer ciclos;
        begin
            ciclos = 0;
            while ((dut.db_modo !== modo_esperado) && (ciclos < 100000)) begin
                @(posedge clock);
                ciclos = ciclos + 1;
            end
            if (dut.db_modo !== modo_esperado)
                $fatal(1, "Timeout esperando db_modo=%0d", modo_esperado);
        end
    endtask

    initial begin
        #40;
        reset = 1'b0;
        #40;
        ligar = 1'b1;

        wait (ciclos_fim_posicao >= 1);
        if (dut.db_modo !== 1'b0)
            $fatal(1, "O sonar nao iniciou no modo de localizacao");
        posicao_pausada = dut.U_FD.db_posicao;

        envia_caractere(7'h41, 1'b0);
        if (dut.db_modo !== 1'b0)
            $fatal(1, "Caractere maiusculo alterou o modo");

        envia_caractere(7'h61, 1'b1);
        if (dut.db_modo !== 1'b0)
            $fatal(1, "Comando com paridade invalida alterou o modo");

        envia_caractere(7'h61, 1'b0);
        espera_modo(1'b1);
        posicao_pausada = dut.U_FD.db_posicao;
        pulsos_trigger = 0;
        bordas_serial = 0;

        repeat (2) @(posedge fim_posicao);

        if (dut.U_FD.db_posicao !== posicao_pausada)
            $fatal(1, "A posicao do servo mudou no modo de atencao");
        if (pulsos_trigger < 2 || bordas_serial < 8)
            $fatal(1, "O modo de atencao nao continuou medindo/transmitindo");

        envia_caractere(7'h58, 1'b0);
        if (dut.db_modo !== 1'b1)
            $fatal(1, "Caractere invalido encerrou o modo de atencao");

        envia_caractere(7'h76, 1'b0);
        espera_modo(1'b0);
        if (dut.U_FD.db_posicao !== posicao_pausada)
            $fatal(1, "A posicao nao foi preservada ao sair da atencao");

        mudancas_antes = mudancas_posicao;
        while (mudancas_posicao == mudancas_antes)
            @(posedge clock);
        if (dut.U_FD.db_posicao !== ((posicao_pausada + 1) % 8))
            $fatal(1, "Retomada incorreta: pausada=%0d atual=%0d estado=%h",
                   posicao_pausada, dut.U_FD.db_posicao, dut.U_UC.estado);

        envia_caractere(7'h56, 1'b0);
        if (dut.db_modo !== 1'b0)
            $fatal(1, "O caractere V maiusculo alterou o modo");

        $display("PASSOU: comandos seriais, modos e retomada da posicao");
        $finish;
    end

    initial begin
        #20_000_000;
        $fatal(1, "Timeout no testbench dos modos da Exp6");
    end

endmodule
