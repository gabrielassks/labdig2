module control_unit (
    input        clock,
    input        reset,
    input        jogada_feita,
    input        pulso_modo,          // Pulso do botão seletor de modo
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
    output reg [3:0] db_estado
);

    // Declaração dos estados (4 bits)
    parameter INICIAL        = 4'd0,
              ENVIA_INICIO   = 4'd1,
              ESPERA         = 4'd2,
              REGISTRA       = 4'd3,
              VALIDACAO      = 4'd4,
              ENVIA_RESPOSTA = 4'd5,
              ENVIA_MODO     = 4'd6,
              ACERTO         = 4'd7,
              ERRO           = 4'd8,
              ENVIA_FIM      = 4'd9,
              AVANCA         = 4'd10,
              ENVIA_PROX     = 4'd11,
              FIM            = 4'd12,
              ENVIA_RESET    = 4'd13,
              BOOT           = 4'd14,
              SELECAO_MODO   = 4'd15;

    reg [3:0] Eatual, Eprox;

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
            
            // Tela Inicial (Logo): qualquer botão de alternativa leva à tela de Seleção de Modo
            INICIAL:        Eprox = jogada_feita ? ENVIA_MODO : INICIAL;
            ENVIA_MODO:     Eprox = SELECAO_MODO;

            // Tela de Seleção de Modo:
            // - Botão de alternativa (jogada_feita) confirma o modo e inicia a partida
            // - Botão de modo (pulso_modo) alterna entre Fotos (0) e Vídeos (1)
            SELECAO_MODO:   Eprox = jogada_feita ? ENVIA_INICIO : (pulso_modo ? ENVIA_MODO : SELECAO_MODO);
            ENVIA_INICIO:   Eprox = ESPERA;
            
            // Loop do Jogo (modo_jogo permanece travado durante todas as 7 fases)
            ESPERA:         Eprox = jogada_feita ? REGISTRA : ESPERA;
            REGISTRA:       Eprox = VALIDACAO;
            
            // Validação e transmissão do veredito ('1' ou '0')
            VALIDACAO:      Eprox = ENVIA_RESPOSTA;
            ENVIA_RESPOSTA: Eprox = acertou ? ACERTO : ERRO;
            
            // Caminhos de Acerto e Erro
            ACERTO:         Eprox = jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ACERTO;
            ERRO:           Eprox = jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ERRO;
            
            // Fluxo de Avanço de Fase
            ENVIA_FIM:      Eprox = FIM;
            AVANCA:         Eprox = ENVIA_PROX;
            ENVIA_PROX:     Eprox = ESPERA;
            
            // Fim de Jogo: qualquer botão joga novamente voltando à Seleção de Modo
            FIM:            Eprox = jogada_feita ? ENVIA_MODO : FIM;
            ENVIA_RESET:    Eprox = INICIAL;
            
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
                INICIAL: begin
                    if (jogada_feita) begin
                        modo_jogo      <= 1'b0;  // Tela de modo sempre inicia com Fotos (0) selecionado
                        tx_dados_ascii <= 8'd77; // Caractere 'M' (abre seleção de modo em Fotos)
                    end
                end

                SELECAO_MODO: begin
                    if (jogada_feita) begin
                        tx_dados_ascii <= 8'd83; // Caractere 'S' (confirma modo e inicia partida)
                    end else if (pulso_modo) begin
                        modo_jogo      <= ~modo_jogo;
                        tx_dados_ascii <= (~modo_jogo) ? 8'd86 : 8'd77; // 'V' (Vídeos) ou 'M' (Fotos)
                    end
                end

                VALIDACAO: begin
                    if (acertou) tx_dados_ascii <= 8'h31; // Caractere '1'
                    else         tx_dados_ascii <= 8'h30; // Caractere '0'
                end

                ACERTO, ERRO: begin
                    if (jogada_feita) tx_dados_ascii <= fim_de_jogo ? 8'd70 : 8'd80; // 'F' ou 'P'
                end

                FIM: begin
                    if (jogada_feita) begin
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