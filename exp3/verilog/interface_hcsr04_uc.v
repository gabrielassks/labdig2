/* --------------------------------------------------------------------------
 *  Arquivo   : interface_hcsr04_uc.v
 * --------------------------------------------------------------------------
 *  Descricao : CODIGO DA unidade de controle do circuito de 
 *              interface com sensor ultrassonico de distancia
 *              
 * --------------------------------------------------------------------------
 *  Revisoes  :
 *      Data        Versao  Autor             Descricao
 *      13/09/2026  2.0     T6BA3             versao em Verilog
 * --------------------------------------------------------------------------
 */

module interface_hcsr04_uc (
    input wire       clock,
    input wire       reset,
    input wire       medir,
    input wire       echo,
    input wire       fim_medida,
    output reg       zera,
    output reg       gera,
    output reg       registra,
    output reg       pronto,
    output reg [3:0] db_estado 
);

    // Tipos e sinais
    reg [2:0] Eatual, Eprox; // 3 bits são suficientes para 7 estados

    // Parâmetros para os estados
    parameter INICIAL       = 3'b000;
    parameter PREPARACAO    = 3'b001;
    parameter ENVIA_TRIGGER = 3'b010;
    parameter ESPERA_ECHO   = 3'b011;
    parameter MEDIDA        = 3'b100;
    parameter ARMAZENAMENTO = 3'b101;
    parameter FINAL_MEDIDA  = 3'b110;

    // Estado
    always @(posedge clock, posedge reset) begin
        if (reset) 
            Eatual <= INICIAL;
        else
            Eatual <= Eprox; 
    end

    // Lógica de próximo estado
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

            FINAL_MEDIDA: 
                Eprox = reset ? INICIAL : FINAL_MEDIDA;

            default: 
                Eprox = INICIAL;
        endcase
    end

    // Saídas de controle
    always @(*) begin
        zera     = (Eatual == PREPARACAO) ? 1'b1 : 1'b0;
        gera     = (Eatual == ENVIA_TRIGGER) ? 1'b1 : 1'b0;
        registra = (Eatual == ARMAZENAMENTO) ? 1'b1 : 1'b0;
        pronto   = (Eatual == FINAL_MEDIDA) ? 1'b1 : 1'b0;



        case (Eatual)
            INICIAL:       db_estado = 4'b0000;
            PREPARACAO:    db_estado = 4'b0001;
            ENVIA_TRIGGER: db_estado = 4'b0010;
            ESPERA_ECHO:   db_estado = 4'b0011;
            MEDIDA:        db_estado = 4'b0100;
            ARMAZENAMENTO: db_estado = 4'b0101;
            FINAL_MEDIDA:  db_estado = 4'b1111;
            default:       db_estado = 4'b1110;
        endcase
    end

endmodule
