module exp5_sonar_uc (
    input  wire       clock,
    input  wire       reset,
    input  wire       ligar,
    input  wire       fim_medida,
    input  wire       fim_tx,
    input  wire       fim_2seg,
    output reg        medir,
    output reg        iniciar_tx,
    output reg        avancar_posicao,
    output reg        zera_tempo,
    output reg        conta_tempo,
    output reg        fim_posicao,
    output reg  [3:0] db_estado
);

    localparam INICIAL          = 4'h0;
    localparam DISPARA_MEDIDA   = 4'h1;
    localparam ESPERA_MEDIDA    = 4'h2;
    localparam DISPARA_TX       = 4'h3;
    localparam ESPERA_TX        = 4'h4;
    localparam REPOSICIONA      = 4'h5;
    localparam FINAL_POSICAO    = 4'h6;
    localparam ESPERA_INTERVALO = 4'h7;

    reg [3:0] estado, proximo_estado;

    always @(posedge clock or posedge reset) begin
        if (reset)
            estado <= INICIAL;
        else
            estado <= proximo_estado;
    end

    always @(*) begin
        proximo_estado  = estado;
        medir           = 1'b0;
        iniciar_tx      = 1'b0;
        avancar_posicao = 1'b0;
        zera_tempo      = 1'b0;
        conta_tempo     = 1'b0;
        fim_posicao     = 1'b0;
        db_estado       = estado;

        if (!ligar) begin
            proximo_estado = INICIAL;
        end else begin
            case (estado)
                INICIAL:
                    proximo_estado = DISPARA_MEDIDA;

                DISPARA_MEDIDA: begin
                    medir = 1'b1;
                    proximo_estado = ESPERA_MEDIDA;
                end

                ESPERA_MEDIDA:
                    if (fim_medida)
                        proximo_estado = DISPARA_TX;

                DISPARA_TX: begin
                    iniciar_tx = 1'b1;
                    proximo_estado = ESPERA_TX;
                end

                ESPERA_TX:
                    if (fim_tx)
                        proximo_estado = REPOSICIONA;

                REPOSICIONA: begin
                    avancar_posicao = 1'b1;
                    proximo_estado = FINAL_POSICAO;
                end

                FINAL_POSICAO: begin
                    zera_tempo = 1'b1;
                    fim_posicao = 1'b1;
                    proximo_estado = ESPERA_INTERVALO;
                end

                ESPERA_INTERVALO: begin
                    conta_tempo = 1'b1;
                    if (fim_2seg)
                        proximo_estado = DISPARA_MEDIDA;
                end

                default:
                    proximo_estado = INICIAL;
            endcase
        end
    end

endmodule