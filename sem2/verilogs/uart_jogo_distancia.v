// Compartilha um UNICO transmissor 8N1 entre UC antiga e quadro de distancia.
// Preserva os caracteres S,1,0,P,F,R da versao 1.0.
// Depois de '1' ou '0' envia D + 3 digitos BCD + CR + LF: ex. 1D025\r\n
// CR+LF evita a escadinha em terminais. UART 115200, 8N1.
module uart_jogo_distancia (
    input clock, input reset,
    input evento_jogo,
    input [6:0] ascii_jogo,
    input [11:0] distancia_bcd,
    output serial_tx,
    output wire ocupado,
    output reg perda_evento
);
    localparam OCIOSO=0, AGUARDA_PRONTO=1;
    reg [1:0] estado;
    reg [2:0] indice;
    reg [6:0] letra_jogo;
    reg [11:0] distancia_salva;
    reg anexa_distancia;
    reg partida_tx;
    reg [6:0] dado_tx;
    wire pronto_tx;
    reg evento_pendente;
    reg [6:0] ascii_pendente;
    reg [11:0] dist_pendente;
    wire e_resposta = ascii_jogo == 7'h31 || ascii_jogo == 7'h30;
    function [6:0] digito_ascii;
        input [3:0] digito;
        begin
            digito_ascii = (digito <= 9) ? (7'h30 + digito) : 7'h3F;
        end
    endfunction
    tx_serial_8N1 TX (
        .clock(clock), .reset(reset), .partida(partida_tx),
        .dados_ascii(dado_tx), .saida_serial(serial_tx),
        .pronto(pronto_tx), .db_clock(), .db_tick(),
        .db_partida(), .db_saida_serial(), .db_estado()
    );
    assign ocupado = estado != OCIOSO || evento_pendente;
    always @(posedge clock or posedge reset) begin
        if (reset) begin
            estado <= OCIOSO; indice <= 0; letra_jogo <= 0;
            distancia_salva <= 0; anexa_distancia <= 0;
            partida_tx <= 0; dado_tx <= 0; evento_pendente <= 0;
            ascii_pendente <= 0; dist_pendente <= 0; perda_evento <= 0;
        end else begin
            partida_tx <= 0;
            // Armazena um evento da UC durante a transmissao.
            if (evento_jogo) begin
                // A posicao tambem esta livre quando o evento anterior sai
                // da fila neste mesmo clock para iniciar sua transmissao.
                if (!evento_pendente || estado == OCIOSO) begin
                    evento_pendente <= 1;
                    ascii_pendente <= ascii_jogo;
                    dist_pendente <= distancia_bcd;
                end else perda_evento <= 1;
            end
            case (estado)
                OCIOSO: if (evento_pendente) begin
                    // Preserva um novo evento recebido no mesmo clock.
                    evento_pendente <= evento_jogo;
                    letra_jogo <= ascii_pendente;
                    distancia_salva <= dist_pendente;
                    anexa_distancia <= (ascii_pendente == 7'h31 || ascii_pendente == 7'h30);
                    indice <= 0;
                    dado_tx <= ascii_pendente;
                    partida_tx <= 1;
                    estado <= AGUARDA_PRONTO;
                end
                AGUARDA_PRONTO: if (pronto_tx) begin
                    if (anexa_distancia && indice < 6) begin
                        indice <= indice + 1'b1;
                        case (indice)
                            0: dado_tx <= 7'h44; // D
                            1: dado_tx <= digito_ascii(distancia_salva[11:8]);
                            2: dado_tx <= digito_ascii(distancia_salva[7:4]);
                            3: dado_tx <= digito_ascii(distancia_salva[3:0]);
                            4: dado_tx <= 7'h0D; // CR: retorna a primeira coluna
                            5: dado_tx <= 7'h0A; // LF: avanca uma linha
                        endcase
                        partida_tx <= 1;
                        estado <= AGUARDA_PRONTO;
                    end else estado <= OCIOSO;
                end
                default: estado <= OCIOSO;
            endcase
        end
    end
endmodule
