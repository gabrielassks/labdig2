/* -------------------------------------------------------------
 * Arquivo   : rx_serial_8N1.v
 *--------------------------------------------------------------
 * Descricao : receptor serial assincrono 8N1 (115200 bauds @ 50 MHz)
 *             Usado no plano B do controle: o PC (joystick USB) envia
 *             1 byte por aperto de botao pelo TXD do CP2102 -> UART_RX.
 *
 *  - Sincronizador de 2 FF na entrada (sinal assincrono).
 *  - Detecta o start bit (borda de descida), confirma no meio do bit
 *    e amostra cada bit de dado no meio (LSB primeiro).
 *  - 'pronto' fica em 1 por 1 clock quando um byte valido chega
 *    (stop bit em 1). Byte com stop bit errado e descartado.
 *--------------------------------------------------------------
 */
module rx_serial_8N1 #(
    parameter CLOCKS_POR_BIT = 434        // 50_000_000 / 115_200
)(
    input            clock,
    input            reset,
    input            entrada_serial,
    output reg [7:0] dado,
    output reg       pronto
);

    localparam OCIOSO = 2'd0, START = 2'd1, DADOS = 2'd2, STOP = 2'd3;

    reg        rx_ff1, rx_ff2;
    reg [1:0]  estado;
    reg [8:0]  contador;
    reg [2:0]  indice_bit;
    reg [7:0]  deslocador;

    initial begin
        rx_ff1 = 1'b1; rx_ff2 = 1'b1;
        estado = OCIOSO; contador = 0; indice_bit = 0;
        deslocador = 0; dado = 0; pronto = 1'b0;
    end

    always @(posedge clock or posedge reset) begin
        if (reset) begin
            rx_ff1 <= 1'b1;
            rx_ff2 <= 1'b1;
        end else begin
            rx_ff1 <= entrada_serial;
            rx_ff2 <= rx_ff1;
        end
    end

    always @(posedge clock or posedge reset) begin
        if (reset) begin
            estado     <= OCIOSO;
            contador   <= 0;
            indice_bit <= 0;
            deslocador <= 0;
            dado       <= 0;
            pronto     <= 1'b0;
        end else begin
            pronto <= 1'b0;
            case (estado)
                OCIOSO: begin
                    contador   <= 0;
                    indice_bit <= 0;
                    if (rx_ff2 == 1'b0) estado <= START;
                end

                // Espera meio bit e confere se ainda e start bit (filtra ruido)
                START: begin
                    if (contador == (CLOCKS_POR_BIT / 2) - 1) begin
                        contador <= 0;
                        estado   <= (rx_ff2 == 1'b0) ? DADOS : OCIOSO;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                // Amostra cada bit no meio (1 bit inteiro depois do meio do anterior)
                DADOS: begin
                    if (contador == CLOCKS_POR_BIT - 1) begin
                        contador   <= 0;
                        deslocador <= {rx_ff2, deslocador[7:1]};
                        if (indice_bit == 3'd7) estado <= STOP;
                        indice_bit <= indice_bit + 1'b1;
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end

                STOP: begin
                    if (contador == CLOCKS_POR_BIT - 1) begin
                        contador <= 0;
                        estado   <= OCIOSO;
                        if (rx_ff2 == 1'b1) begin
                            dado   <= deslocador;
                            pronto <= 1'b1;
                        end
                    end else begin
                        contador <= contador + 1'b1;
                    end
                end
            endcase
        end
    end
endmodule
