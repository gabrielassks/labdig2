module control_unit (
    input        clock,
    input        reset,
    input        jogada_feita,
    input        pulso_sistema,       // Pulso do botão de sistema (avança no logo, troca modo na seleção, reseta partida no jogo)
    input        pulso_iniciar,       // Pulso do botão de iniciar (insere o cartucho)
    input        acertou,
    input        fim_de_jogo,
    
    output reg [2:0] leds_rgb,
    output reg       limpaR,
    output reg       registraR,
    output reg       zera_rodada,
    output reg       conta_rodada,
    output reg       modo_jogo,           // 0 = Modo Fotos (padrão), 1 = Modo Vídeos
    output reg       transmite_resultado, // Gatilho (partida) para a UART
    output reg [7:0] tx_dados_ascii,      // Dado enviado para a UART (8 bits)
    output reg [4:0] db_estado
);

    // Declaração dos estados (5 bits: os 16 códigos de 4 bits já estavam ocupados)
    parameter INICIAL          = 5'd0,
              ENVIA_INICIO     = 5'd1,
              ESPERA           = 5'd2,
              REGISTRA         = 5'd3,
              VALIDACAO        = 5'd4,
              ENVIA_RESPOSTA   = 5'd5,
              ENVIA_MODO       = 5'd6,
              ACERTO           = 5'd7,
              ERRO             = 5'd8,
              ENVIA_FIM        = 5'd9,
              AVANCA           = 5'd10,
              ENVIA_PROX       = 5'd11,
              FIM              = 5'd12,
              ENVIA_RESET      = 5'd13,
              BOOT             = 5'd14,
              SELECAO_MODO     = 5'd15,
              AGUARDA_CARTUCHO = 5'd16,  // Tela escura: "insira o cartucho para iniciar"
              ENVIA_CARTUCHO   = 5'd17;  // Transmite 'I' (cartucho inserido -> tela com a logo)

    reg [4:0] Eatual, Eprox;

    // -------------------------------------------------------------------------
    // Memória de Estado
    // -------------------------------------------------------------------------
    always @(posedge clock or posedge reset) begin
        if (reset) Eatual <= BOOT; // <-- AO APERTAR O BOTÃO DE RESET, VAI PARA BOOT
        else       Eatual <= Eprox;
    end

    // -------------------------------------------------------------------------
    // Lógica de Próximo Estado
    // -------------------------------------------------------------------------
    always @* begin
        case (Eatual)
            // Acordando do Reset
            BOOT:           Eprox = ENVIA_RESET; 
            
            // Tela escura (sem cartucho): somente o botão de iniciar leva à Tela Inicial (Logo)
            AGUARDA_CARTUCHO: Eprox = pulso_iniciar ? ENVIA_CARTUCHO : AGUARDA_CARTUCHO;
            ENVIA_CARTUCHO:   Eprox = INICIAL;

            // Tela Inicial (Logo): qualquer botão de alternativa ou de sistema leva à tela de Seleção de Modo
            INICIAL:        Eprox = (jogada_feita || pulso_sistema) ? ENVIA_MODO : INICIAL;
            ENVIA_MODO:     Eprox = SELECAO_MODO;

            // Tela de Seleção de Modo:
            // - Botão de alternativa (jogada_feita) confirma o modo e inicia a partida
            // - Botão de sistema (pulso_sistema) alterna entre Fotos (0) e Vídeos (1)
            SELECAO_MODO:   Eprox = jogada_feita ? ENVIA_INICIO : (pulso_sistema ? ENVIA_MODO : SELECAO_MODO);
            ENVIA_INICIO:   Eprox = ESPERA;
            
            // Loop do Jogo (modo_jogo permanece travado durante todas as 7 fases; pulso_sistema interrompe e volta à Tela Inicial)
            ESPERA:         Eprox = pulso_sistema ? ENVIA_CARTUCHO : (jogada_feita ? REGISTRA : ESPERA);
            REGISTRA:       Eprox = VALIDACAO;
            
            // Validação e transmissão do veredito ('1' ou '0')
            VALIDACAO:      Eprox = ENVIA_RESPOSTA;
            ENVIA_RESPOSTA: Eprox = acertou ? ACERTO : ERRO;
            
            // Caminhos de Acerto e Erro (pulso_sistema interrompe a partida e volta à Tela Inicial)
            ACERTO:         Eprox = pulso_sistema ? ENVIA_CARTUCHO : (jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ACERTO);
            ERRO:           Eprox = pulso_sistema ? ENVIA_CARTUCHO : (jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ERRO);
            
            // Fluxo de Avanço de Fase
            ENVIA_FIM:      Eprox = FIM;
            AVANCA:         Eprox = ENVIA_PROX;
            ENVIA_PROX:     Eprox = ESPERA;
            
            // Fim de Jogo: qualquer botão (alternativa ou sistema) joga novamente voltando à Seleção de Modo
            FIM:            Eprox = (jogada_feita || pulso_sistema) ? ENVIA_MODO : FIM;
            ENVIA_RESET:    Eprox = AGUARDA_CARTUCHO; // Após o reset, aguarda o cartucho (botão iniciar)
            
            default:        Eprox = BOOT;
        endcase
    end

    // -------------------------------------------------------------------------
    // Lógica Sequencial de Modo e Dados da Serial (Latch dos Caracteres)
    // -------------------------------------------------------------------------
    always @(posedge clock or posedge reset) begin
        if (reset) begin
            modo_jogo      <= 1'b0;  // Inicia no Modo Fotos (0) por padrão
            tx_dados_ascii <= 8'd82; // Caractere 'R' pronto no reset
        end else begin
            case (Eatual)
                AGUARDA_CARTUCHO: begin
                    if (pulso_iniciar) tx_dados_ascii <= 8'd73; // Caractere 'I' (cartucho inserido)
                end

                INICIAL: begin
                    if (jogada_feita || pulso_sistema) begin
                        modo_jogo      <= 1'b0;  // Tela de modo sempre inicia com Fotos (0) selecionado
                        tx_dados_ascii <= 8'd77; // Caractere 'M' (abre seleção de modo em Fotos)
                    end
                end

                SELECAO_MODO: begin
                    if (jogada_feita) begin
                        tx_dados_ascii <= 8'd83; // Caractere 'S' (confirma modo e inicia partida)
                    end else if (pulso_sistema) begin
                        modo_jogo      <= ~modo_jogo;
                        tx_dados_ascii <= (~modo_jogo) ? 8'd86 : 8'd77; // 'V' (Vídeos) ou 'M' (Fotos)
                    end
                end

                ESPERA: begin
                    if (pulso_sistema) begin
                        modo_jogo      <= 1'b0;
                        tx_dados_ascii <= 8'd73; // Caractere 'I' (interrompe partida e volta para a tela de logo)
                    end
                end

                VALIDACAO: begin
                    if (acertou) tx_dados_ascii <= 8'h31; // Caractere '1'
                    else         tx_dados_ascii <= 8'h30; // Caractere '0'
                end

                ACERTO, ERRO: begin
                    if (pulso_sistema) begin
                        modo_jogo      <= 1'b0;
                        tx_dados_ascii <= 8'd73; // Caractere 'I' (interrompe partida e volta para a tela de logo)
                    end else if (jogada_feita) begin
                        tx_dados_ascii <= fim_de_jogo ? 8'd70 : 8'd80; // 'F' ou 'P'
                    end
                end

                FIM: begin
                    if (jogada_feita || pulso_sistema) begin
                        modo_jogo      <= 1'b0;  // Ao jogar novamente, inicia seleção em Fotos (0)
                        tx_dados_ascii <= 8'd77; // Caractere 'M' (volta para a tela de seleção de modo)
                    end
                end
            endcase
        end
    end

    // -------------------------------------------------------------------------
    // Lógica de Saída (Máquina de Moore Pura)
    // -------------------------------------------------------------------------
    always @* begin
        // Valores padrão 
        leds_rgb = 3'b000;
        limpaR = 0; 
        registraR = 0; 
        zera_rodada = 0; 
        conta_rodada = 0; 
        transmite_resultado = 0;
        
        case (Eatual)
            BOOT: begin
                // Fica em repouso por 1 clock garantindo que o módulo TX ligou antes de mandar sinal
            end
            AGUARDA_CARTUCHO: begin
                limpaR = 1;
                zera_rodada = 1;
                leds_rgb = 3'b000; // Apagado (tela escura)
            end
            ENVIA_CARTUCHO: begin
                transmite_resultado = 1;
            end
            INICIAL: begin
                limpaR = 1;
                zera_rodada = 1; 
                leds_rgb = 3'b111; // Branco
            end
            ENVIA_MODO: begin
                transmite_resultado = 1;
            end
            SELECAO_MODO: begin
                limpaR = 1;
                zera_rodada = 1;
                leds_rgb = modo_jogo ? 3'b011 : 3'b001; // Azul (Fotos) / Ciano (Vídeos)
            end
            ENVIA_INICIO: begin
                transmite_resultado = 1;
            end
            ESPERA: begin
                // Aguardando
            end
            REGISTRA: begin
                registraR = 1;
            end
            VALIDACAO: begin
                // Espera estabilizar o comparador
            end
            ENVIA_RESPOSTA: begin
                transmite_resultado = 1;
            end
            ACERTO: begin
                leds_rgb = 3'b010; // Verde
            end
            ERRO: begin
                leds_rgb = 3'b100; // Vermelho
            end
            ENVIA_FIM: begin
                transmite_resultado = 1;
            end
            AVANCA: begin
                limpaR = 1;
                conta_rodada = 1;
            end
            ENVIA_PROX: begin
                transmite_resultado = 1;
            end
            FIM: begin
                leds_rgb = 3'b101; // Magenta
            end
            ENVIA_RESET: begin
                transmite_resultado = 1;
            end
        endcase
        
        // Sinal de depuração
        db_estado = Eatual;
    end
endmodule