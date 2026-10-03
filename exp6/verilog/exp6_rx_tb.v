`timescale 1ns/1ns

module exp6_rx_tb;

    localparam integer CLOCK_PERIOD = 20;
    localparam integer BIT_TIME = 434 * CLOCK_PERIOD;

    reg clock = 1'b0;
    reg reset = 1'b0;
    reg sinal_serial = 1'b1;

    wire pronto;
    wire [6:0] dados_ascii;
    wire paridade;
    wire paridade_par;
    wire db_clock;
    wire db_tick;
    wire [3:0] db_estado;

    integer recepcoes = 0;
    integer recepcoes_antes;
    reg [7:0] quadro;

    always #(CLOCK_PERIOD / 2) clock = ~clock;

    rx_serial_7E1 dut (
        .clock       (clock),
        .reset       (reset),
        .RX          (sinal_serial),
        .pronto      (pronto),
        .dados_ascii (dados_ascii),
        .paridade    (paridade),
        .paridade_par(paridade_par),
        .db_clock    (db_clock),
        .db_tick     (db_tick),
        .db_estado   (db_estado)
    );

    always @(posedge pronto)
        recepcoes = recepcoes + 1;

    task envia_quadro;
        input [7:0] dados_e_paridade;
        integer bit_num;
        begin
            @(negedge clock);
            sinal_serial = 1'b0;
            #(BIT_TIME);
            for (bit_num = 0; bit_num < 8; bit_num = bit_num + 1) begin
                sinal_serial = dados_e_paridade[bit_num];
                #(BIT_TIME);
            end
            sinal_serial = 1'b1;
            #(2 * BIT_TIME);
        end
    endtask

    task espera_recepcao;
        input integer numero_esperado;
        integer ciclos;
        begin
            ciclos = 0;
            while ((recepcoes < numero_esperado) && (ciclos < 100000)) begin
                @(posedge clock);
                ciclos = ciclos + 1;
            end
            if (recepcoes < numero_esperado)
                $fatal(1, "Timeout esperando o quadro %0d", numero_esperado);
            #1;
        end
    endtask

    initial begin
        reset = 1'b1;
        #(5 * CLOCK_PERIOD);
        reset = 1'b0;
        #(2 * BIT_TIME);

        recepcoes_antes = recepcoes;
        quadro = 8'b00110101;
        envia_quadro(quadro);
        espera_recepcao(recepcoes_antes + 1);
        if (dados_ascii !== quadro[6:0] || paridade !== quadro[7] ||
            paridade_par !== 1'b1)
            $fatal(1, "Quadro 7E1 valido decodificado incorretamente");

        recepcoes_antes = recepcoes;
        quadro = 8'b11010101;
        envia_quadro(quadro);
        espera_recepcao(recepcoes_antes + 1);
        if (dados_ascii !== quadro[6:0] || paridade !== quadro[7] ||
            paridade_par !== 1'b0)
            $fatal(1, "Erro de paridade nao foi identificado");

        $display("PASSOU: receptor 7E1 isolado, dados e paridade");
        $finish;
    end

    initial begin
        #5_000_000;
        $fatal(1, "Timeout no testbench do receptor 7E1");
    end

endmodule
