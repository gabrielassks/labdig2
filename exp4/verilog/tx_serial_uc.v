/* --------------------------------------------------------------------------
 *  Arquivo   : tx_serial_uc.v
 * --------------------------------------------------------------------------
 *  Descricao : unidade de controle do transmissor serial.
 *              Mantem a estrutura usada na Experiencia 2: preparacao,
 *              espera pelo tick, transmissao de um bit e finalizacao.
 * --------------------------------------------------------------------------
 */

module tx_serial_uc (
    input  wire       clock,
    input  wire       reset,
    input  wire       partida,
    input  wire       tick,
    input  wire       fim,
    output reg        zera,
    output reg        conta,
    output reg        carrega,
    output reg        desloca,
    output reg        pronto,
    output reg  [3:0] db_estado
);

    reg [2:0] Eatual, Eprox;

    localparam INICIAL     = 3'b000;
    localparam PREPARACAO  = 3'b001;
    localparam ESPERA      = 3'b010;
    localparam TRANSMISSAO = 3'b011;
    localparam FINAL_TX    = 3'b100;

    always @(posedge clock or posedge reset) begin
        if (reset)
            Eatual <= INICIAL;
        else
            Eatual <= Eprox;
    end

    always @(*) begin
        case (Eatual)
            INICIAL:
                Eprox = partida ? PREPARACAO : INICIAL;

            PREPARACAO:
                Eprox = ESPERA;

            ESPERA:
                if (fim)
                    Eprox = FINAL_TX;
                else if (tick)
                    Eprox = TRANSMISSAO;
                else
                    Eprox = ESPERA;

            TRANSMISSAO:
                Eprox = fim ? FINAL_TX : ESPERA;

            FINAL_TX:
                Eprox = INICIAL;

            default:
                Eprox = INICIAL;
        endcase
    end

    always @(*) begin
        zera    = (Eatual == PREPARACAO);
        carrega = (Eatual == PREPARACAO);
        desloca = (Eatual == TRANSMISSAO);
        conta   = (Eatual == TRANSMISSAO);
        pronto  = (Eatual == FINAL_TX);

        case (Eatual)
            INICIAL:     db_estado = 4'h0;
            PREPARACAO:  db_estado = 4'h1;
            ESPERA:      db_estado = 4'h2;
            TRANSMISSAO: db_estado = 4'h3;
            FINAL_TX:    db_estado = 4'h4;
            default:     db_estado = 4'hF;
        endcase
    end

endmodule
