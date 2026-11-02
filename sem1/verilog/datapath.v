// ============================================================================
// PROJETO LITERALMENTE - FLUXO DE DADOS (Hardware como Mestre)
// ============================================================================
module datapath (
    input        clock,
    input        reset,
    input  [3:0] botoes_fisicos,
    input        limpaR,
    input        registraR,
    input        zera_rodada,   
    input        conta_rodada,  
    
    output       jogada_feita,
    output       acertou,
    output       fim_de_jogo,   
    output [3:0] db_jogada,
    output [3:0] db_rodada,      // Endereço atual da ROM
    output [3:0] db_gabarito,     // Saída atual da ROM
	 output reset_limpo,
	 output [3:0] db_botoes
);

    wire [3:0] botoes_limpos;
	 wire [3:0] botoes_corrigidos;
	 wire s_reset_limpo;
	 
	 assign botoes_corrigidos = ~botoes_limpos;
	 assign reset_limpo = ~s_reset_limpo;
	 assign db_botoes = botoes_corrigidos;

    // 1. Debouncers e Detector de Borda
    debouncer db0 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[0]), .button_out(botoes_limpos[0]));
    debouncer db1 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[1]), .button_out(botoes_limpos[1]));
    debouncer db2 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[2]), .button_out(botoes_limpos[2]));
    debouncer db3 (.clk(clock), .rst_n(1'b1), .button_in(botoes_fisicos[3]), .button_out(botoes_limpos[3]));
	 debouncer db4 (.clk(clock), .rst_n(1'b1), .button_in(reset), .button_out(s_reset_limpo));
	 
	 // 2. Lógica OR 
    wire s_or = botoes_corrigidos[0] | botoes_corrigidos[1] | botoes_corrigidos[2] | botoes_corrigidos[3];

	 // 3. Detector de Borda
    edge_detector Detector (
        .clock(clock), 
        .reset(~s_reset_limpo), 
        .sinal(s_or), 
        .pulso(jogada_feita)
    );

    // 4. Registrador da Jogada
    registrador_n #(.N(4)) reg_jogada (
        .clock(clock), 
        .clear(limpaR), 
        .enable(registraR), 
        .D(botoes_corrigidos), 
        .Q(db_jogada)
    );

    // 5. Contador de Rodadas (Endereço da ROM)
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

    // 6. Memória ROM do Gabarito
    sync_rom_16x4 MemoriaGabarito (
        .clock(clock),
        .address(db_rodada),   // O contador aponta para a fase atual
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