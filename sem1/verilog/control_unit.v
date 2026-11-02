module control_unit (
    input        clock,
    input        reset,
    input        jogada_feita,
    input        acertou,
    input        fim_de_jogo,
    
    output reg [2:0] leds_rgb,
    output reg       limpaR,
    output reg       registraR,
    output reg       zera_rodada,
    output reg       conta_rodada,
    output reg       transmite_resultado, // Gatilho (partida) para a UART
    output reg [7:0] tx_dados_ascii,      // Dado enviado para a UART (Corrigido para 8 bits)
    output reg [3:0] db_estado
);

    // Declaração dos estados (4 bits)
    parameter INICIAL       = 4'd0,
              ENVIA_INICIO  = 4'd1,
              ESPERA        = 4'd2,
              REGISTRA      = 4'd3,
              VALIDACAO     = 4'd4,
              ENVIA_ACERTO  = 4'd5,
              ENVIA_ERRO    = 4'd6,
              ACERTO        = 4'd7,
              ERRO          = 4'd8,
              ENVIA_FIM     = 4'd9,
              AVANCA        = 4'd10,
              ENVIA_PROX    = 4'd11,
              FIM           = 4'd12,
              ENVIA_RESET   = 4'd13,
              BOOT          = 4'd14; // <-- NOVO ESTADO DE BOOT

    reg [3:0] Eatual, Eprox;

    // -------------------------------------------------------------------------
    // Memória de Estado
    // -------------------------------------------------------------------------
    always @(posedge clock or posedge reset) begin
        if (reset) Eatual <= BOOT; // <-- AO APERTAR O BOTÃO, VAI PARA BOOT
        else       Eatual <= Eprox;
    end

    // -------------------------------------------------------------------------
    // Lógica de Próximo Estado
    // -------------------------------------------------------------------------
    always @* begin
        case (Eatual)
            // Acordando do Reset
            BOOT:         Eprox = ENVIA_RESET; 
            
            // Tela de Título
            INICIAL:      Eprox = jogada_feita ? ENVIA_INICIO : INICIAL;
            ENVIA_INICIO: Eprox = ESPERA;
            
            // Loop do Jogo
            ESPERA:       Eprox = jogada_feita ? REGISTRA : ESPERA;
            REGISTRA:     Eprox = VALIDACAO;
            
            // Validação pura e bifurcação para mensagens
            VALIDACAO:    Eprox = acertou ? ENVIA_ACERTO : ENVIA_ERRO;
            
            ENVIA_ACERTO: Eprox = ACERTO;
            ENVIA_ERRO:   Eprox = ERRO;
            
            // Caminhos de Acerto e Erro
            ACERTO:       Eprox = jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ACERTO;
            ERRO:         Eprox = jogada_feita ? (fim_de_jogo ? ENVIA_FIM : AVANCA) : ERRO;
            
            // Fluxo de Avanço de Fase
            ENVIA_FIM:    Eprox = FIM;
            AVANCA:       Eprox = ENVIA_PROX;
            ENVIA_PROX:   Eprox = ESPERA;
            
            // Fim de Jogo e Retorno ao Início
            FIM:          Eprox = jogada_feita ? ENVIA_RESET : FIM;
            ENVIA_RESET:  Eprox = INICIAL;
            
            default:      Eprox = BOOT;
        endcase
    end

    // -------------------------------------------------------------------------
    // Lógica Sequencial de Dados da Serial (Latch dos Caracteres)
    // -------------------------------------------------------------------------
    always @(posedge clock or posedge reset) begin
        if (reset) begin
            tx_dados_ascii <= 8'd82; // Garante que o 'R' já está pronto enquanto segura o botão
        end else begin
            // Atualiza o dado a ser transmitido
            case (Eatual)
                INICIAL:      if (jogada_feita) tx_dados_ascii <= 8'd83; // Caractere 'S'
                VALIDACAO:    if (acertou)      tx_dados_ascii <= 8'h31; // Caractere '1'
                              else              tx_dados_ascii <= 8'h30; // Caractere '0'
                ACERTO, ERRO: if (jogada_feita) tx_dados_ascii <= fim_de_jogo ? 8'd70 : 8'd80; // 'F' ou 'P'
                FIM:          if (jogada_feita) tx_dados_ascii <= 8'd82; // Caractere 'R'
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
            ENVIA_ACERTO: begin
                transmite_resultado = 1;
            end
            ENVIA_ERRO: begin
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