module exp6_sonar_uc (
    input  wire       clock,
    input  wire       reset,
    input  wire       ligar,
    input  wire       fim_medida,
    input  wire       fim_tx,
    input  wire       fim_2seg,
    input  wire       rx_pronto,
    input  wire [6:0] rx_dados,
    input  wire       rx_paridade_par,
    output reg        medir,
    output reg        iniciar_tx,
    output reg        avancar_posicao,
    output reg        zera_tempo,
    output reg        conta_tempo,
    output reg        fim_posicao,
    output wire       db_modo,       // Alterado para wire
    output wire [3:0] db_estado      // Alterado para wire
);

    // Definição dos Estados (Otimizados com fluxo compartilhado)
    localparam INICIAL          = 4'h0;
    localparam DISPARA_MEDIDA   = 4'h1;
    localparam ESPERA_MEDIDA    = 4'h2;
    localparam DISPARA_TX       = 4'h3;
    localparam ESPERA_TX        = 4'h4;
    localparam AVANCA_POSICAO   = 4'h5;
    localparam FINAL_CICLO      = 4'h6;
    localparam ESPERA_INTERVALO = 4'h7;

    // Inicialização estática para evitar problema de tempo 0 ns no ModelSim
    reg [3:0] estado = INICIAL, proximo_estado;
    reg modo_atencao = 1'b0;

    // Atribuição contínua para os sinais de depuração
    assign db_modo   = modo_atencao;
    assign db_estado = estado;

    // Decodificação dos comandos seriais recebidos
    wire comando_atencao = rx_pronto && rx_paridade_par && (rx_dados == 7'h61); // 'a'
    wire comando_voltar  = rx_pronto && rx_paridade_par && (rx_dados == 7'h76); // 'v'

    // Bloco Sequencial: Atualização de Estado e Modo
    always @(posedge clock or posedge reset) begin
        if (reset) begin
            estado <= INICIAL;
            modo_atencao <= 1'b0;
        end else begin
            estado <= proximo_estado;

            if (!ligar)
                modo_atencao <= 1'b0;
            else if (comando_atencao)
                modo_atencao <= 1'b1;
            else if (comando_voltar)
                modo_atencao <= 1'b0;
        end
    end

    // Bloco Combinacional 1: Lógica de Transição de Estados (Próximo Estado)
    always @(*) begin
        if (!ligar) begin
            proximo_estado = INICIAL;
        end else begin
            case (estado)
                INICIAL:
                    proximo_estado = DISPARA_MEDIDA;

                DISPARA_MEDIDA:
                    proximo_estado = ESPERA_MEDIDA;

                ESPERA_MEDIDA:
                    proximo_estado = fim_medida ? DISPARA_TX : ESPERA_MEDIDA;

                DISPARA_TX:
                    proximo_estado = ESPERA_TX;

                ESPERA_TX:
                    // BIFURCAÇÃO: Pula o avanço do motor se estiver no modo atenção
                    if (fim_tx)
                        proximo_estado = modo_atencao ? FINAL_CICLO : AVANCA_POSICAO;
                    else
                        proximo_estado = ESPERA_TX;

                AVANCA_POSICAO:
                    proximo_estado = FINAL_CICLO;

                FINAL_CICLO:
                    proximo_estado = ESPERA_INTERVALO;

                ESPERA_INTERVALO:
                    proximo_estado = fim_2seg ? DISPARA_MEDIDA : ESPERA_INTERVALO;

                default:
                    proximo_estado = INICIAL;
            endcase
        end
    end

    // Bloco Combinacional 2: Lógica de Saída (Sinais de Controle)
    always @(*) begin
        // Valores default para evitar latches
        medir           = 1'b0;
        iniciar_tx      = 1'b0;
        avancar_posicao = 1'b0;
        zera_tempo      = 1'b0;
        conta_tempo     = 1'b0;
        fim_posicao     = 1'b0;

        case (estado)
            DISPARA_MEDIDA: begin
                medir = 1'b1;
            end
            
            // ESPERA_MEDIDA: Mantém os defaults (apenas aguarda)

            DISPARA_TX: begin
                iniciar_tx = 1'b1;
            end
            
            // ESPERA_TX: Mantém os defaults (apenas aguarda)

            AVANCA_POSICAO: begin
                avancar_posicao = 1'b1;
            end

            FINAL_CICLO: begin
                zera_tempo  = 1'b1;
                fim_posicao = 1'b1;
            end

            ESPERA_INTERVALO: begin
                conta_tempo = 1'b1;
            end

            default: begin
                // Mantém os defaults inicializados no topo do bloco
            end
        endcase
    end

endmodule
