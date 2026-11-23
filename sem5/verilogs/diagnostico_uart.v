// Diagnostico independente do jogo: envia U + CR + LF a cada segundo.
// Clock de 50 MHz; UART 115200 baud, 8N1. Nao depende de botoes/reset externos.
module diagnostico_uart #(
    parameter integer INTERVALO_CICLOS = 50000000
)(
    input clock,
    output UART_TX,
    output reg led_atividade
);
    // Inicializacao de registradores suportada pela FPGA Cyclone V.
    reg [3:0] powerup = 0;
    wire reset_interno = (powerup != 4'hF);
    always @(posedge clock)
        if (reset_interno) powerup <= powerup + 1'b1;

    localparam ESPERA = 0, AGUARDA_TX = 1, PROXIMO = 2;
    reg [1:0] estado;
    reg [25:0] contador;
    reg [1:0] indice;
    reg partida;
    reg [6:0] dado;
    wire pronto;

    tx_serial_8N1 TX (
        .clock(clock), .reset(reset_interno), .partida(partida),
        .dados_ascii(dado), .saida_serial(UART_TX), .pronto(pronto),
        .db_clock(), .db_tick(), .db_partida(), .db_saida_serial(), .db_estado()
    );

    always @(posedge clock) begin
        if (reset_interno) begin
            estado <= ESPERA;
            contador <= 0;
            indice <= 0;
            partida <= 0;
            dado <= 7'h55;
            led_atividade <= 0;
        end else begin
            partida <= 0;
            case (estado)
                ESPERA: if (contador == INTERVALO_CICLOS-1) begin
                    contador <= 0;
                    indice <= 0;
                    dado <= 7'h55; // U: padrao alternado de bits
                    partida <= 1;
                    led_atividade <= ~led_atividade;
                    estado <= AGUARDA_TX;
                end else contador <= contador + 1'b1;
                AGUARDA_TX: if (pronto) begin
                    if (indice == 2) estado <= ESPERA;
                    else estado <= PROXIMO;
                end
                PROXIMO: begin
                    indice <= indice + 1'b1;
                    dado <= (indice == 0) ? 7'h0D : 7'h0A;
                    partida <= 1;
                    estado <= AGUARDA_TX;
                end
                default: estado <= ESPERA;
            endcase
        end
    end
endmodule
