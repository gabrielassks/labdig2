/* --------------------------------------------------------------------------
 *  Arquivo   : interface_hcsr04_uc.v
 * --------------------------------------------------------------------------
 *  Descricao : unidade de controle da interface com o sensor HC-SR04.
 *              Refatoracao da Experiencia 3 para permitir novas medicoes
 *              sem a necessidade de reset entre elas.
 * --------------------------------------------------------------------------
 */

module interface_hcsr04_uc (
    input  wire       clock,
    input  wire       reset,
    input  wire       medir,
    input  wire       echo,
    input  wire       fim_medida,
    output reg        zera,
    output reg        gera,
    output reg        registra,
    output reg        pronto,
    output reg  [3:0] db_estado
);

    reg [2:0] Eatual, Eprox;

    localparam INICIAL       = 3'b000;
    localparam PREPARACAO    = 3'b001;
    localparam ENVIA_TRIGGER = 3'b010;
    localparam ESPERA_ECHO   = 3'b011;
    localparam MEDIDA        = 3'b100;
    localparam ARMAZENAMENTO = 3'b101;
    localparam FINAL_MEDIDA  = 3'b110;

    always @(posedge clock or posedge reset) begin
        if (reset)
            Eatual <= INICIAL;
        else
            Eatual <= Eprox;
    end

    always @(*) begin
        case (Eatual)
            INICIAL:
                Eprox = medir ? PREPARACAO : INICIAL;

            PREPARACAO:
                Eprox = ENVIA_TRIGGER;

            ENVIA_TRIGGER:
                Eprox = ESPERA_ECHO;

            ESPERA_ECHO:
                Eprox = echo ? MEDIDA : ESPERA_ECHO;

            MEDIDA:
                Eprox = fim_medida ? ARMAZENAMENTO : MEDIDA;

            ARMAZENAMENTO:
                Eprox = FINAL_MEDIDA;

            // PRONTO permanece ativo ate o inicio de uma nova medida.
            // Assim a placa indica de forma visivel que ha uma medida valida.
            FINAL_MEDIDA:
                Eprox = medir ? PREPARACAO : FINAL_MEDIDA;

            default:
                Eprox = INICIAL;
        endcase
    end

    always @(*) begin
        zera     = (Eatual == PREPARACAO);
        gera     = (Eatual == ENVIA_TRIGGER);
        registra = (Eatual == ARMAZENAMENTO);
        pronto   = (Eatual == FINAL_MEDIDA);

        case (Eatual)
            INICIAL:       db_estado = 4'h0;
            PREPARACAO:    db_estado = 4'h1;
            ENVIA_TRIGGER: db_estado = 4'h2;
            ESPERA_ECHO:   db_estado = 4'h3;
            MEDIDA:        db_estado = 4'h4;
            ARMAZENAMENTO: db_estado = 4'h5;
            FINAL_MEDIDA:  db_estado = 4'h6;
            default:       db_estado = 4'hF;
        endcase
    end

endmodule
