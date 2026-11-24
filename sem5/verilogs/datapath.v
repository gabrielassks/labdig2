// ============================================================================
// PROJETO LITERALMENTE - FLUXO DE DADOS (Hardware como Mestre)
// ============================================================================
module datapath (
    input        clock,
    input        reset,
    input  [3:0] botoes_fisicos,
    input        botao_sistema,  // Push button de sistema / modo (ativo baixo na placa)
    input        botao_iniciar,  // Push button de iniciar / inserir cartucho (ativo baixo na placa)
    input        modo_jogo,      // 0 = Modo Fotos, 1 = Modo Vídeos
    input        limpaR,
    input        registraR,
    input        zera_rodada,   
    input        conta_rodada,  
    
    output       jogada_feita,
    output       pulso_sistema,  // Pulso de 1 clock ao pressionar o botão de sistema
    output       pulso_iniciar,  // Pulso de 1 clock ao pressionar o botão de iniciar
    output       acertou,
    output       fim_de_jogo,   
    output [3:0] db_jogada,
    output [3:0] db_rodada,      // Contador de fases (0 a 6)
    output [3:0] db_gabarito,    // Saída atual da ROM
    output       reset_limpo,
    output [3:0] db_botoes,
    output       db_sistema,     // Botão de sistema limpo (1 = apertado), para LED de debug
    output       db_iniciar      // Botão iniciar limpo (1 = apertado), para LED de debug
);

    wire [3:0] botoes_limpos;
    wire [3:0] botoes_corrigidos;
    wire       s_reset_limpo;
    wire       s_sistema_limpo;
    wire       s_sistema_corrigido;
    wire       s_iniciar_limpo;
    wire       s_iniciar_corrigido;
     
    assign botoes_corrigidos   = ~botoes_limpos;
    assign reset_limpo         = ~s_reset_limpo;
    assign s_sistema_corrigido = ~s_sistema_limpo;
    assign s_iniciar_corrigido = ~s_iniciar_limpo;
    assign db_botoes           = botoes_corrigidos;
    assign db_sistema          = s_sistema_corrigido;
    assign db_iniciar          = s_iniciar_corrigido;

    // 1. Debouncers dos botões de alternativa, reset, botão de sistema e botão de iniciar
    debouncer db0 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[0]), .button_out(botoes_limpos[0]));
    debouncer db1 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[1]), .button_out(botoes_limpos[1]));
    debouncer db2 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[2]), .button_out(botoes_limpos[2]));
    debouncer db3 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[3]), .button_out(botoes_limpos[3]));
    debouncer db4 (.clk(clock), .rst_n(1'b1), .button_in(reset),             .button_out(s_reset_limpo));
    debouncer db5 (.clk(clock), .rst_n(1'b1), .button_in(botao_sistema),     .button_out(s_sistema_limpo));
    debouncer db6 (.clk(clock), .rst_n(1'b1), .button_in(botao_iniciar),     .button_out(s_iniciar_limpo));
     
    // 2. Lógica OR dos 4 botões de alternativa
    wire s_or = botoes_corrigidos[0] | botoes_corrigidos[1] | botoes_corrigidos[2] | botoes_corrigidos[3];

    // 3. Detectores de Borda (alternativas, botão de sistema e botão de iniciar)
    edge_detector Detector (
        .clock(clock), 
        .reset(~s_reset_limpo), 
        .sinal(s_or), 
        .pulso(jogada_feita)
    );

    edge_detector DetectorSistema (
        .clock(clock),
        .reset(~s_reset_limpo),
        .sinal(s_sistema_corrigido),
        .pulso(pulso_sistema)
    );

    edge_detector DetectorIniciar (
        .clock(clock),
        .reset(~s_reset_limpo),
        .sinal(s_iniciar_corrigido),
        .pulso(pulso_iniciar)
    );

    // 4. Registrador da Jogada
    registrador_n #(.N(4)) reg_jogada (
        .clock(clock), 
        .clear(limpaR), 
        .enable(registraR), 
        .D(botoes_corrigidos), 
        .Q(db_jogada)
    );

    // 5. Contador de Rodadas (Fase 0 a 6)
    contador_163 ContRodada (
        .clock(clock),
        .clr(~zera_rodada),  
        .ld(1'b1),           
        .ent(1'b1),          
        .enp(conta_rodada),  
        .D(4'b0000),         
        .Q(db_rodada),       
        .rco()               
    );

    assign fim_de_jogo = (db_rodada == 4'd6); // Fim de jogo após 7 rodadas

    // 6. Memória ROM do Gabarito (bit 3 = modo_jogo: 0 para Fotos, 1 para Vídeos)
    sync_rom_16x4 MemoriaGabarito (
        .clock(clock),
        .address({modo_jogo, db_rodada[2:0]}),
        .data_out(db_gabarito)
    );

    // 7. Comparador de Lógica (Jogada vs Gabarito)
    comparador_85 CompJog (
        .A(db_jogada),
        .B(db_gabarito),
        .ALBi(1'b0),
        .AGBi(1'b0),
        .AEBi(1'b1),
        .ALBo(),
        .AGBo(),
        .AEBo(acertou) // Sinaliza se a resposta atual está correta
    );


endmodule