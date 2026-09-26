/* --------------------------------------------------------------------------
 *  Arquivo   : contador_cm_uc.v
 * --------------------------------------------------------------------------
 *  Descricao : unidade de controle do componente contador_cm
 *              
 *              incrementa contagem de cm a cada sinal de tick enquanto
 *              o pulso de entrada permanece ativo
 *              
 * --------------------------------------------------------------------------
 *  Revisoes  :
 *      Data        Versao  Autor             Descricao
 *      13/09/2026  2.0     T6BA3             versao em Verilog
 * --------------------------------------------------------------------------
 */

module contador_cm_uc (
    input wire clock,
    input wire reset,
    input wire pulso,
    input wire tick,
    output reg zera_tick,
    output reg conta_tick,
    output reg zera_bcd,
    output reg conta_bcd,
    output reg pronto
);

    // Tipos e sinais
    reg [2:0] Eatual, Eprox; // 3 bits são suficientes para os estados

    // Parâmetros para os estados
    parameter inicial        = 3'b000;
    parameter preparacao     = 3'b001;
    parameter contagem       = 3'b010;
    parameter incrementa     = 3'b011;
    parameter final_contagem = 3'b100;

    // Memória de estado
    always @(posedge clock, posedge reset) begin
        if (reset)
            Eatual <= inicial;
        else
            Eatual <= Eprox; 
    end

    // Lógica de próximo estado
    always @(*) begin
        case (Eatual)
            inicial: 
                Eprox = pulso ? preparacao : inicial;
                
            preparacao: 
                Eprox = contagem;
                
            contagem: 
                if (!pulso)
                    Eprox = final_contagem;
                else if (tick)
                    Eprox = incrementa;
                else
                    Eprox = contagem;
                    
            incrementa: 
                if (!pulso)
                    Eprox = final_contagem;
                else
                    Eprox = contagem;
                    
            final_contagem: 
                Eprox = inicial;
                
            default: 
                Eprox = inicial;
        endcase
    end

    // Lógica de saída (Moore)
    always @(*) begin
        zera_tick  = (Eatual == preparacao) ? 1'b1 : 1'b0;
        zera_bcd   = (Eatual == preparacao) ? 1'b1 : 1'b0;
        
        conta_tick = (Eatual == contagem || Eatual == incrementa) ? 1'b1 : 1'b0;
        conta_bcd  = (Eatual == incrementa) ? 1'b1 : 1'b0;
        
        pronto     = (Eatual == final_contagem) ? 1'b1 : 1'b0;
    end

endmodule