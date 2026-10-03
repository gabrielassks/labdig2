`timescale 1ns/1ns

module exp6_debug_mux_tb;

    reg [1:0] sel_mux = 2'bxx;
    reg [2:0] posicao = 3'b101;
    reg [3:0] estado_sensor = 4'hA;
    reg [11:0] distancia = 12'hBCD;
    reg pwm = 1'b1;
    reg echo = 1'b0;
    reg trigger = 1'b1;
    reg db_modo = 1'b0;
    reg [3:0] estado_tx = 4'h3;
    reg [6:0] dado_tx = 7'h53;
    reg [3:0] estado_rx = 4'hC;
    reg [6:0] dado_rx = 7'h61;
    reg pronto_rx = 1'b1;
    reg paridade_par_rx = 1'b1;
    reg entrada_serial = 1'b0;
    reg [3:0] estado_tx_sonar = 4'h9;
    reg [2:0] indice_tx = 3'b110;
    reg [6:0] dado_sonar = 7'h2A;
    reg [3:0] estado_sonar = 4'h7;
    reg [23:0] angulo_ascii = 24'h303230;
    reg iniciar_tx = 1'b1;
    reg medir = 1'b0;

    wire [23:0] dados_hex;
    wire [9:0] dados_led;

    mux_debug_sonar dut (
        .sel_mux         (sel_mux),
        .posicao         (posicao),
        .estado_sensor   (estado_sensor),
        .distancia       (distancia),
        .pwm             (pwm),
        .echo            (echo),
        .trigger         (trigger),
        .db_modo         (db_modo),
        .estado_tx       (estado_tx),
        .dado_tx         (dado_tx),
        .estado_rx       (estado_rx),
        .dado_rx         (dado_rx),
        .pronto_rx       (pronto_rx),
        .paridade_par_rx (paridade_par_rx),
        .entrada_serial  (entrada_serial),
        .estado_tx_sonar (estado_tx_sonar),
        .indice_tx       (indice_tx),
        .dado_sonar      (dado_sonar),
        .estado_sonar    (estado_sonar),
        .angulo_ascii    (angulo_ascii),
        .iniciar_tx      (iniciar_tx),
        .medir           (medir),
        .dados_hex       (dados_hex),
        .dados_led       (dados_led)
    );

    initial begin
        #1;
        sel_mux = 2'b00;
        #1;
        if (dados_hex !== 24'h5AABCD || dados_led !== 10'h2D3)
            $fatal(1, "Mapeamento servo/sensor: HEX=%h LED=%h",
                   dados_hex, dados_led);

        sel_mux = 2'b01;
        #1;
        if (dados_hex !== 24'h353C61 || dados_led !== 10'h30E)
            $fatal(1, "Mapeamento UART: HEX=%h LED=%h", dados_hex, dados_led);

        sel_mux = 2'b10;
        #1;
        if (dados_hex !== 24'h962ACD || dados_led !== 10'h32A)
            $fatal(1, "Mapeamento TX sonar: HEX=%h LED=%h",
                   dados_hex, dados_led);

        sel_mux = 2'b11;
        db_modo = 1'b1;
        #1;
        if (dados_hex !== 24'h7A1020 || dados_led !== 10'h35E)
            $fatal(1, "Mapeamento sonar: HEX=%h LED=%h", dados_hex, dados_led);

        $display("PASSOU: multiplexacao dos quatro grupos HEX/LEDR");
        $finish;
    end

endmodule
