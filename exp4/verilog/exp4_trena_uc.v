/* --------------------------------------------------------------------------
 *  Arquivo   : exp4_trena_uc.v
 * --------------------------------------------------------------------------
 *  Descricao : unidade de controle da Trena Digital com Saida Serial.
 *              Sequencia uma medida e, quando ela fica pronta, transmite
 *              os quatro caracteres: centena, dezena, unidade e '#'.
 * --------------------------------------------------------------------------
 */

module exp4_trena_uc (
    input  wire       clock,
    input  wire       reset,
    input  wire       mensurar,
    input  wire       medida_pronta,
    input  wire       serial_pronto,
    output reg        inicia_medida,
    output reg        inicia_serial,
    output reg  [1:0] sel_ascii,
    output reg  [3:0] db_estado
);

    reg [3:0] Eatual, Eprox;

    localparam INICIAL             = 4'h0;
    localparam DISPARA_MEDIDA      = 4'h1;
    localparam ESPERA_MEDIDA       = 4'h2;
    localparam DISPARA_CENTENA     = 4'h3;
    localparam ESPERA_CENTENA      = 4'h4;
    localparam DISPARA_DEZENA      = 4'h5;
    localparam ESPERA_DEZENA       = 4'h6;
    localparam DISPARA_UNIDADE     = 4'h7;
    localparam ESPERA_UNIDADE      = 4'h8;
    localparam DISPARA_TERMINADOR  = 4'h9;
    localparam ESPERA_TERMINADOR   = 4'hA;
    localparam FINAL_OPERACAO      = 4'hB;

    always @(posedge clock or posedge reset) begin
        if (reset)
            Eatual <= INICIAL;
        else
            Eatual <= Eprox;
    end

    always @(*) begin
        case (Eatual)
            INICIAL:
                Eprox = mensurar ? DISPARA_MEDIDA : INICIAL;

            DISPARA_MEDIDA:
                Eprox = ESPERA_MEDIDA;

            ESPERA_MEDIDA:
                Eprox = medida_pronta ? DISPARA_CENTENA : ESPERA_MEDIDA;

            DISPARA_CENTENA:
                Eprox = ESPERA_CENTENA;

            ESPERA_CENTENA:
                Eprox = serial_pronto ? DISPARA_DEZENA : ESPERA_CENTENA;

            DISPARA_DEZENA:
                Eprox = ESPERA_DEZENA;

            ESPERA_DEZENA:
                Eprox = serial_pronto ? DISPARA_UNIDADE : ESPERA_DEZENA;

            DISPARA_UNIDADE:
                Eprox = ESPERA_UNIDADE;

            ESPERA_UNIDADE:
                Eprox = serial_pronto ? DISPARA_TERMINADOR : ESPERA_UNIDADE;

            DISPARA_TERMINADOR:
                Eprox = ESPERA_TERMINADOR;

            ESPERA_TERMINADOR:
                Eprox = serial_pronto ? FINAL_OPERACAO : ESPERA_TERMINADOR;

            FINAL_OPERACAO:
                Eprox = INICIAL;

            default:
                Eprox = INICIAL;
        endcase
    end

    always @(*) begin
        inicia_medida = 1'b0;
        inicia_serial = 1'b0;
        sel_ascii     = 2'b00;
        db_estado     = Eatual;

        case (Eatual)
            DISPARA_MEDIDA: begin
                inicia_medida = 1'b1;
            end

            DISPARA_CENTENA: begin
                sel_ascii     = 2'b00;
                inicia_serial = 1'b1;
            end
            ESPERA_CENTENA:
                sel_ascii = 2'b00;

            DISPARA_DEZENA: begin
                sel_ascii     = 2'b01;
                inicia_serial = 1'b1;
            end
            ESPERA_DEZENA:
                sel_ascii = 2'b01;

            DISPARA_UNIDADE: begin
                sel_ascii     = 2'b10;
                inicia_serial = 1'b1;
            end
            ESPERA_UNIDADE:
                sel_ascii = 2'b10;

            DISPARA_TERMINADOR: begin
                sel_ascii     = 2'b11;
                inicia_serial = 1'b1;
            end
            ESPERA_TERMINADOR:
                sel_ascii = 2'b11;

            default: begin
                inicia_medida = 1'b0;
                inicia_serial = 1'b0;
            end
        endcase
    end

endmodule
