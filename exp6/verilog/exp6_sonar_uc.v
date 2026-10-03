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
    output reg        db_modo,
    output reg  [3:0] db_estado
);

    localparam INICIAL                  = 4'h0;
    localparam LOCAL_DISPARA_MEDIDA     = 4'h1;
    localparam LOCAL_ESPERA_MEDIDA      = 4'h2;
    localparam LOCAL_DISPARA_TX         = 4'h3;
    localparam LOCAL_ESPERA_TX          = 4'h4;
    localparam LOCAL_AVANCA_POSICAO     = 4'h5;
    localparam LOCAL_FINAL_CICLO        = 4'h6;
    localparam LOCAL_ESPERA_INTERVALO   = 4'h7;
    localparam ATENCAO_DISPARA_MEDIDA   = 4'h8;
    localparam ATENCAO_ESPERA_MEDIDA    = 4'h9;
    localparam ATENCAO_DISPARA_TX       = 4'hA;
    localparam ATENCAO_ESPERA_TX        = 4'hB;
    localparam ATENCAO_FINAL_CICLO      = 4'hC;
    localparam ATENCAO_ESPERA_INTERVALO = 4'hD;

    reg [3:0] estado, proximo_estado;
    reg modo_atencao;

    wire comando_atencao = rx_pronto && rx_paridade_par &&
                           (rx_dados == 7'h61);
    wire comando_voltar = rx_pronto && rx_paridade_par &&
                          (rx_dados == 7'h76);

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

    always @(*) begin
        proximo_estado  = estado;
        medir           = 1'b0;
        iniciar_tx      = 1'b0;
        avancar_posicao = 1'b0;
        zera_tempo      = 1'b0;
        conta_tempo     = 1'b0;
        fim_posicao     = 1'b0;
        db_modo         = modo_atencao;
        db_estado       = estado;

        if (!ligar) begin
            proximo_estado = INICIAL;
        end else begin
            case (estado)
                INICIAL:
                    proximo_estado = LOCAL_DISPARA_MEDIDA;

                LOCAL_DISPARA_MEDIDA: begin
                    medir = 1'b1;
                    proximo_estado = LOCAL_ESPERA_MEDIDA;
                end

                LOCAL_ESPERA_MEDIDA:
                    if (fim_medida)
                        proximo_estado = LOCAL_DISPARA_TX;

                LOCAL_DISPARA_TX: begin
                    iniciar_tx = 1'b1;
                    proximo_estado = LOCAL_ESPERA_TX;
                end

                LOCAL_ESPERA_TX:
                    if (fim_tx)
                        proximo_estado = modo_atencao ?
                                         ATENCAO_FINAL_CICLO :
                                         LOCAL_AVANCA_POSICAO;

                LOCAL_AVANCA_POSICAO: begin
                    if (modo_atencao || comando_atencao) begin
                        proximo_estado = ATENCAO_FINAL_CICLO;
                    end else begin
                        avancar_posicao = 1'b1;
                        proximo_estado = LOCAL_FINAL_CICLO;
                    end
                end

                LOCAL_FINAL_CICLO: begin
                    zera_tempo = 1'b1;
                    fim_posicao = 1'b1;
                    proximo_estado = modo_atencao ?
                                     ATENCAO_ESPERA_INTERVALO :
                                     LOCAL_ESPERA_INTERVALO;
                end

                LOCAL_ESPERA_INTERVALO: begin
                    conta_tempo = 1'b1;
                    if (fim_2seg)
                        proximo_estado = modo_atencao ?
                                         ATENCAO_DISPARA_MEDIDA :
                                         LOCAL_DISPARA_MEDIDA;
                end

                ATENCAO_DISPARA_MEDIDA: begin
                    if (modo_atencao) begin
                        medir = 1'b1;
                        proximo_estado = ATENCAO_ESPERA_MEDIDA;
                    end else begin
                        proximo_estado = LOCAL_DISPARA_MEDIDA;
                    end
                end

                ATENCAO_ESPERA_MEDIDA:
                    if (!modo_atencao)
                        proximo_estado = LOCAL_ESPERA_MEDIDA;
                    else if (fim_medida)
                        proximo_estado = ATENCAO_DISPARA_TX;

                ATENCAO_DISPARA_TX: begin
                    if (modo_atencao) begin
                        iniciar_tx = 1'b1;
                        proximo_estado = ATENCAO_ESPERA_TX;
                    end else begin
                        proximo_estado = LOCAL_DISPARA_TX;
                    end
                end

                ATENCAO_ESPERA_TX:
                    if (!modo_atencao)
                        proximo_estado = LOCAL_ESPERA_TX;
                    else if (fim_tx)
                        proximo_estado = ATENCAO_FINAL_CICLO;

                ATENCAO_FINAL_CICLO: begin
                    zera_tempo = 1'b1;
                    fim_posicao = 1'b1;
                    proximo_estado = modo_atencao ?
                                     ATENCAO_ESPERA_INTERVALO :
                                     LOCAL_DISPARA_MEDIDA;
                end

                ATENCAO_ESPERA_INTERVALO: begin
                    if (!modo_atencao) begin
                        proximo_estado = LOCAL_DISPARA_MEDIDA;
                    end else begin
                        conta_tempo = 1'b1;
                        if (fim_2seg)
                            proximo_estado = ATENCAO_DISPARA_MEDIDA;
                    end
                end

                default:
                    proximo_estado = INICIAL;
            endcase
        end
    end

endmodule