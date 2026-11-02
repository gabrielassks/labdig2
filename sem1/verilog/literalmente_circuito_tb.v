`timescale 1ns/1ps

module literalmente_circuito_tb;

    reg        clock;
    reg        reset;
    reg  [3:0] botoes;
    reg        sensor_echo;
    wire       sensor_trigger;
    wire [3:0] sensor_db_estado;
    wire       sensor_pronto;
    wire       uart_perda_evento;
    wire       UART_TX;
    wire [2:0] leds_rgb;
    wire [6:0] db_estado;
    wire [6:0] db_user;
    wire [6:0] db_gab;
    wire [6:0] db_endereco;
    wire [3:0] leds;

    // Instancia o DUT com parametros reduzidos para simulacao rapida:
    // - Sensor mede a cada 2000 clocks (40 us)
    // - Debounce de 10 clocks
    defparam DUT.FD.db0.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db1.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db2.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db3.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db4.DEBOUNCE_CNT = 10;
    defparam DUT.SENSOR_TIMER.PERIODO_CICLOS = 2000;

    literalmente_circuito DUT (
        .clock            (clock),
        .reset            (reset),
        .botoes           (botoes),
        .sensor_echo      (sensor_echo),
        .sensor_trigger   (sensor_trigger),
        .sensor_db_estado (sensor_db_estado),
        .sensor_pronto    (sensor_pronto),
        .uart_perda_evento(uart_perda_evento),
        .UART_RX          (1'b1),
        .UART_TX          (UART_TX),
        .leds_rgb         (leds_rgb),
        .db_estado        (db_estado),
        .db_user          (db_user),
        .db_gab           (db_gab),
        .db_endereco      (db_endereco),
        .leds             (leds)
    );

    // Clock de 50 MHz (periodo = 20 ns)
    initial clock = 1'b0;
    always #10 clock = ~clock;

    // Simulador automatico do sensor HC-SR04
    integer distancia_simulada_cm = 15;
    always @(negedge sensor_trigger) begin
        #1000; // Pequeno atraso antes do Echo subir
        sensor_echo = 1'b1;
        // Cada cm corresponde a 2941 clocks de 20ns = 58820 ns
        #((distancia_simulada_cm * 2941) * 20);
        sensor_echo = 1'b0;
    end

    // Receptor UART de testbench (115200 baud -> 434 clocks = 8680 ns por bit)
    localparam BIT_PERIOD = 434 * 20;
    reg [7:0] rx_byte;
    integer bit_idx;

    always @(negedge UART_TX) begin
        #(BIT_PERIOD / 2);
        if (UART_TX == 1'b0) begin
            #(BIT_PERIOD);
            for (bit_idx = 0; bit_idx < 8; bit_idx = bit_idx + 1) begin
                rx_byte[bit_idx] = UART_TX;
                #(BIT_PERIOD);
            end
            if (rx_byte == 8'h0A)
                $display("[UART RX @ %0t ns] Recebido: '\\n' (0x%02h) -> Fim do pacote de distancia", $time, rx_byte);
            else
                $display("[UART RX @ %0t ns] Recebido: '%c' (0x%02h)", $time, rx_byte, rx_byte);
        end
    end

    // Task para pressionar e soltar um botao (ativos em nivel baixo na DE0-CV)
    task pressionar_botao(input [3:0] mascara_ativa_alta);
        begin
            botoes = ~mascara_ativa_alta;
            #2000; // Segura por 100 clocks (> debounce de 10 clocks)
            botoes = 4'b1111;
            #2000;
        end
    endtask

    initial begin
        // Inicializacao (botoes e reset soltos = nivel alto devido ao pull-up)
        reset       = 1'b1;
        botoes      = 4'b1111;
        sensor_echo = 1'b0;

        $display("================================================================");
        $display(" INICIANDO SIMULACAO - LITERALMENTE SEMANA 1 (FPGA + HC-SR04)");
        $display("================================================================");

        // 1. Pulso de Reset (ativo baixo na entrada fisica)
        #500;
        reset = 1'b0;
        #2000;
        reset = 1'b1;
        // Aguarda envio do 'R' de boot e primeira medicao do sensor (15 cm)
        @(posedge sensor_pronto);
        #200000;

        // 2. Inicia o jogo (Estado INICIAL -> ENVIA_INICIO 'S' -> ESPERA)
        $display("\n--- [Teste] Iniciando o jogo (Botao 1) ---");
        pressionar_botao(4'b0001);
        #200000;

        // 3. Cenario 1: Rodada 0 (Gabarito = 4'b0010 -> Botao 2) com objeto a 15 cm
        $display("\n--- [Cenario 1] Rodada 0: Jogada CORRETA (Botao 2) com sensor a 15 cm ---");
        pressionar_botao(4'b0010);
        // Aguarda transmissao de '1' + 'D' + '0' + '1' + '5' + '\n' (6 bytes ~ 600 us)
        #800000;

        // 4. Confirma avanco para Rodada 1 ('P')
        $display("\n--- [Cenario 1] Confirmando avanco para a Rodada 1 ('P') ---");
        distancia_simulada_cm = 30; // Move objeto para 30 cm
        @(negedge sensor_pronto);   // Aguarda iniciar nova medicao
        @(posedge sensor_pronto);   // Aguarda nova leitura de 30 cm ficar pronta
        #100;
        pressionar_botao(4'b0001);
        #200000;

        // 5. Cenario 2: Rodada 1 (Gabarito = 4'b0100 -> Botao 3) -> Jogada INCORRETA (Botao 1) a 30 cm
        $display("\n--- [Cenario 2] Rodada 1: Jogada INCORRETA (Botao 1) com sensor a 30 cm ---");
        pressionar_botao(4'b0001);
        #800000;

        $display("\n================================================================");
        $display(" SIMULACAO CONCLUIDA COM SUCESSO!");
        $display("================================================================");
        $finish;
    end

endmodule
