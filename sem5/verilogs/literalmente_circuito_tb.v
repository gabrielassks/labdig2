`timescale 1ns/1ps

// ============================================================================
// Testbench da Semana 2 - Projeto LiteralMente 2.0
// Cobre integralmente os 3 Cenarios de Teste da Secao 4.3 do Relatorio:
//   - Cenario 1 (Tabela 19): Reset e medicao periodica valida (25cm, 150cm, 10cm)
//   - Cenario 2 (Tabela 20): Timeout do Sensor (echo=0, echo=1 travado e recuperacao)
//   - Cenario 3 (Tabela 21): Distancia na jogada, casos de borda e envio pela UART
// ============================================================================
module literalmente_circuito_tb;

    reg        clock;
    reg        reset;
    reg  [3:0] botoes;
    reg        botao_modo;
    reg        botao_iniciar;
    reg        sensor_echo;
    wire       sensor_trigger;
    wire [6:0] sensor_db_estado;
    wire       sensor_pronto;
    wire       uart_perda_evento;
    wire       UART_TX;
    wire [2:0] leds_rgb;
    wire [6:0] db_estado;
    wire [6:0] db_user;
    wire [6:0] db_gab;
    wire [6:0] db_endereco;
    wire [3:0] leds;

    // Parametros reduzidos para viabilizar a simulacao rapida no ModelSim/Icarus,
    // preservando exatamente o comportamento ciclico das FSMs:
    // - Debounce: 10 clocks
    // - Periodo entre medicoes: 2000 clocks (40 us)
    // - Timeout do Echo: 500000 clocks (10 ms, suficiente para ecos de ate 150 cm = 8.85 ms)
    defparam DUT.FD.db0.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db1.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db2.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db3.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db4.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db5.DEBOUNCE_CNT = 10;
    defparam DUT.FD.db6.DEBOUNCE_CNT = 10;
    defparam DUT.SENSOR_TIMER.PERIODO_CICLOS = 2000;
    defparam DUT.SENSOR.TIMEOUT_ECHO_CICLOS  = 500000;

    literalmente_circuito DUT (
        .clock            (clock),
        .reset            (reset),
        .botoes           (botoes),
        .botao_modo       (botao_modo),
        .botao_iniciar    (botao_iniciar),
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

    // Receptor UART de testbench (115200 baud, 8N1 -> 434 clocks = 8680 ns por bit)
    localparam BIT_PERIOD = 434 * 20;
    reg [7:0] rx_char;
    integer   bit_idx;
    reg [8*8-1:0] ultimo_quadro_uart;

    always @(negedge UART_TX) begin
        #(BIT_PERIOD / 2);
        if (UART_TX == 1'b0) begin
            #(BIT_PERIOD);
            for (bit_idx = 0; bit_idx < 8; bit_idx = bit_idx + 1) begin
                rx_char[bit_idx] = UART_TX;
                #(BIT_PERIOD);
            end
            // Verifica o stop bit unico (8N1)
            #(BIT_PERIOD);
            if (UART_TX !== 1'b1)
                $display("   [UART RX @ %0t ns] Erro: stop bit invalido", $time);
            if (rx_char == 8'h0A)
                $display("   [UART RX @ %0t ns] Recebido: 'LF' (0x0A) -> Fim do quadro de distancia", $time);
            else
                $display("   [UART RX @ %0t ns] Recebido: '%c' (0x%02h)", $time, rx_char, rx_char);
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

    // Task para pressionar e soltar o push button seletor de modo (ativo em nivel baixo)
    task pressionar_botao_modo;
        begin
            botao_modo = 1'b0;
            #2000;
            botao_modo = 1'b1;
            #2000;
        end
    endtask

    // Task para pressionar e soltar o push button de iniciar / inserir cartucho (ativo em nivel baixo)
    task pressionar_botao_iniciar;
        begin
            botao_iniciar = 1'b0;
            #2000;
            botao_iniciar = 1'b1;
            #2000;
        end
    endtask

    // Task para responder ao pulso de trigger com um eco de duracao controlada
    task enviar_echo_cm(input integer cm);
        begin
            @(negedge sensor_trigger);
            #1000; // Pequeno atraso acustico antes do Echo subir
            sensor_echo = 1'b1;
            // Cada cm = 2941 clocks de 20 ns = 58820 ns (ex: 25 cm ~ 1.47 ms, 150 cm ~ 8.82 ms, 10 cm ~ 588 us)
            #((cm * 2941) * 20);
            sensor_echo = 1'b0;
        end
    endtask

    integer trigger_clocks;

    initial begin
        reset       = 1'b1;
        botoes      = 4'b1111;
        botao_modo  = 1'b1;
        botao_iniciar = 1'b1;
        sensor_echo = 1'b0;

        $display("========================================================================");
        $display(" INICIANDO SIMULACAO - LITERALMENTE 2.0 (SEMANA 2: CENARIOS 1, 2 e 3)");
        $display("========================================================================");

        // ====================================================================
        // CENARIO DE TESTE 1 - Reset e medicao periodica valida (Tabela 19)
        // ====================================================================
        $display("\n[CENARIO 1] Reset e medicao periodica valida (25 cm, 150 cm, 10 cm)");

        // 1.1 Pulso de Reset ativo baixo
        #200;
        reset = 1'b0;
        #1000;
        reset = 1'b1;
        #200;

        $display(" -> Pos-reset: trigger=%b, pronto=%b, FSM_sensor=%h, ultima_distancia_valida=%03h (esperado: 999)",
                 sensor_trigger, sensor_pronto, DUT.sensor_estado_fsm, DUT.ultima_distancia_valida);

        // 1.2 Aguarda disparo automatico da 1a medicao e mede largura do trigger (500 clocks = 10 us)
        @(posedge sensor_trigger);
        trigger_clocks = 0;
        while (sensor_trigger == 1'b1) begin
            @(posedge clock);
            trigger_clocks = trigger_clocks + 1;
        end
        $display(" -> Disparo de sensor_trigger medido: %0d clocks (esperado: ~500 clocks = 10 us), FSM=%h",
                 trigger_clocks, DUT.sensor_estado_fsm);

        // 1.3 Aplicando 1o Echo: 25 cm (~1.5 ms)
        #1000;
        sensor_echo = 1'b1;
        #((25 * 2941) * 20);
        sensor_echo = 1'b0;
        @(posedge sensor_pronto);
        #40;
        $display(" -> Medicao 1 concluida (25 cm): pronto=%b, FSM=%h, leitura=%03h (esperado: 025)",
                 sensor_pronto, DUT.sensor_estado_fsm, DUT.ultima_distancia_valida);

        // 1.4 Aplicando 2o Echo: 150 cm (~8.85 ms) e verificando retencao de '025' durante a medicao
        @(negedge sensor_trigger);
        #1000;
        sensor_echo = 1'b1;
        #10000; // No meio da medicao de 150 cm
        $display(" -> Durante Medicao 2 (150 cm em andamento): pronto=%b, leitura_mantida=%03h (esperado: 025)",
                 sensor_pronto, DUT.ultima_distancia_valida);
        #(((150 * 2941) * 20) - 10000);
        sensor_echo = 1'b0;
        @(posedge sensor_pronto);
        #40;
        $display(" -> Medicao 2 concluida (150 cm): pronto=%b, FSM=%h, leitura=%03h (esperado: 150)",
                 sensor_pronto, DUT.sensor_estado_fsm, DUT.ultima_distancia_valida);

        // 1.5 Aplicando 3o Echo: 10 cm (~600 us, verifica carry BCD)
        enviar_echo_cm(10);
        @(posedge sensor_pronto);
        #40;
        $display(" -> Medicao 3 concluida (10 cm): pronto=%b, FSM=%h, leitura=%03h (esperado: 010)",
                 sensor_pronto, DUT.sensor_estado_fsm, DUT.ultima_distancia_valida);

        // ====================================================================
        // CENARIO DE TESTE 2 - Timeout do Sensor (Tabela 20)
        // ====================================================================
        $display("\n[CENARIO 2] Timeout do Sensor (echo=0, echo=1 travado e recuperacao)");

        // 2.1 Trigger enviado e sensor_echo = 0 (sensor desconectado)
        @(negedge sensor_trigger);
        sensor_echo = 1'b0;
        @(posedge DUT.SENSOR.U1.medida_invalida); // Estado TIMEOUT (4'hE -> HEX5 = 0000110)
        $display(" -> Timeout por ausencia de echo detectado! FSM_sensor=%h, HEX5=%b (esperado: E / 0000110)",
                 DUT.sensor_estado_fsm, sensor_db_estado);
        @(posedge sensor_pronto);
        #40;
        $display(" -> Pos-Timeout 1 (echo=0): pronto=%b, leitura=%03h (esperado: 999)",
                 sensor_pronto, DUT.ultima_distancia_valida);

        // 2.2 Trigger enviado e sensor_echo = 1 travado em nivel alto
        @(negedge sensor_trigger);
        #1000;
        sensor_echo = 1'b1; // Sobe e nunca desce ate o timeout
        @(posedge DUT.SENSOR.U1.medida_invalida);
        $display(" -> Timeout com echo=1 travado detectado! FSM_sensor=%h, HEX5=%b",
                 DUT.sensor_estado_fsm, sensor_db_estado);
        @(posedge sensor_pronto);
        #40;
        sensor_echo = 1'b0; // Libera linha apos timeout
        $display(" -> Pos-Timeout 2 (echo=1 travado): pronto=%b, leitura=%03h (esperado: 999, parcial descartado)",
                 sensor_pronto, DUT.ultima_distancia_valida);

        // 2.3 Recuperacao automatica sem reset: Echo valido de 25 cm (1.5 ms)
        enviar_echo_cm(25);
        @(posedge sensor_pronto);
        #40;
        $display(" -> Recuperacao pos-timeout (25 cm): pronto=%b, leitura=%03h (esperado: 025)",
                 sensor_pronto, DUT.ultima_distancia_valida);

        // ====================================================================
        // CENARIO DE TESTE 3 - Distancia na jogada e envio pela UART (Tabela 21)
        // ====================================================================
        $display("\n[CENARIO 3] Distancia na jogada, casos de borda e envio pela UART");

        // 3.1 Sai da Tela Inicial para a Seleção de Modo ('M'), alterna para Modo Vídeos ('V') e inicia ('S')
        #600000; // Aguarda eventual transmissao anterior concluir
        $display(" -> Tela escura (sem cartucho): estado UC=%0d (esperado: 16 = AGUARDA_CARTUCHO)", DUT.s_estado);
        $display(" -> Pressionando botao de alternativa sem cartucho (esperado: nada transmitido, continua no estado 16)");
        pressionar_botao(4'b0001);
        #200000;
        $display(" -> Estado UC=%0d (esperado: 16)", DUT.s_estado);
        $display(" -> Pressionando botao de iniciar (esperado UART: 'I' -> Tela Inicial com a logo)");
        pressionar_botao_iniciar();
        #200000;
        $display(" -> Estado UC=%0d (esperado: 0 = INICIAL)", DUT.s_estado);
        $display(" -> Pressionando botao na Tela Inicial para ir a Selecao de Modo (esperado UART: 'M' -> Modo Fotos)");
        pressionar_botao(4'b0001);
        #200000;
        $display(" -> Pressionando botao de modo para alternar para Modo Videos (esperado UART: 'V', modo_jogo=1)");
        pressionar_botao_modo();
        #200000;
        $display(" -> Pressionando botao para confirmar modo e iniciar partida (esperado UART: 'S')");
        pressionar_botao(4'b0001);
        #200000;

        // Verifica que apertar botao_modo durante a partida NAO altera modo_jogo
        pressionar_botao_modo();
        $display(" -> Verificacao travamento de modo em partida: modo_jogo=%b (esperado: 1)", DUT.modo_jogo_w);

        // 3.2 Leitura atual = 25 cm; botao CORRETO pressionado na Rodada 0 do Modo Videos (Gabarito = 4'b0010 -> Botao 2)
        // Enquanto uma nova medicao de 150 cm esta em andamento (Caso de borda: jogada no meio da medicao!)
        @(negedge sensor_trigger);
        #1000;
        sensor_echo = 1'b1;
        #20000; // Medicao em andamento (leitura anterior = 025)
        $display(" -> [Caso de Borda + Jogada Correta] Botao 2 pressionado no meio de nova medicao (esperado: '1D025\\n', leds_rgb=010)");
        pressionar_botao(4'b0010);
        // Conclui o eco da nova medicao em 150 cm enquanto a UART transmite '1D025\n'
        #(((150 * 2941) * 20) - 24000);
        sensor_echo = 1'b0;
        #800000;
        $display(" -> Verificacao LED RGB Acerto: leds_rgb=%b (esperado: 010), distancia_jogada=%03h (esperado: 025)",
                 leds_rgb, DUT.distancia_jogada);

        // 3.3 Avanca para a Rodada 1 ('P' sozinho)
        $display(" -> Confirmando avanco para Rodada 1 (esperado UART: 'P' sozinho)");
        pressionar_botao(4'b0001);
        #200000;

        // 3.4 Agora ultima_distancia_valida = 150 cm; botao ERRADO na Rodada 1 (Gabarito = 4'b0100, aperta Botao 1)
        $display(" -> [Jogada Errada a 150 cm] Botao 1 pressionado na Rodada 1 (esperado: '0D150\\n', leds_rgb=100)");
        pressionar_botao(4'b0001);
        #800000;
        $display(" -> Verificacao LED RGB Erro: leds_rgb=%b (esperado: 100), distancia_jogada=%03h (esperado: 150)",
                 leds_rgb, DUT.distancia_jogada);

        // 3.5 Caso de borda: Jogada no Modo Decifrador de Indiretas sem leitura valida (logo apos reset -> 'R', 'I', 'M', 'S', '1D999\n')
        $display(" -> [Caso de Borda D999 + Modo Decifrador de Indiretas] Acionando Reset e jogando (Gabarito Rodada 0 = 4'b1000 -> Botao 4)");
        reset = 1'b0;
        #1000;
        reset = 1'b1;
        #250000; // Aguarda envio do 'R' de boot concluir
        pressionar_botao_iniciar(); // Envia 'I' (sai da tela escura para a Tela Inicial)
        #250000; // Aguarda envio do 'I' concluir
        pressionar_botao(4'b0001); // Envia 'M' (entra em SELECAO_MODO com Decifrador de Indiretas selecionado, modo_jogo=0)
        #250000; // Aguarda envio do 'M' concluir
        pressionar_botao(4'b0001); // Envia 'S' (inicia partida em Modo Decifrador de Indiretas)
        #250000; // Aguarda envio do 'S' concluir
        pressionar_botao(4'b1000); // Responde Rodada 0 (Botao 4 = 4'b1000) imediatamente (leitura ainda e 999)
        #800000;
        $display(" -> Verificacao D999 (Modo Decifrador de Indiretas): leds_rgb=%b (esperado: 010), distancia_jogada=%03h (esperado: 999), uart_perda_evento=%b (esperado: 0)",
                 leds_rgb, DUT.distancia_jogada, uart_perda_evento);

        $display("\n========================================================================");
        $display(" SIMULACAO SEMANA 2 CONCLUIDA COM SUCESSO! (uart_perda_evento = %b)", uart_perda_evento);
        $display("========================================================================");
        $finish;
    end

endmodule
