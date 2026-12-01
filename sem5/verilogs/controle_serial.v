/* -------------------------------------------------------------
 * Arquivo   : controle_serial.v
 *--------------------------------------------------------------
 * Descricao : "aperto virtual" de botao vindo da serial (plano B do
 *             controle: joystick USB no PC).
 *
 *  Cada byte recebido no UART_RX segura a linha do botao correspondente
 *  em nivel BAIXO (mesma polaridade dos botoes da placa) por TEMPO_APERTO
 *  clocks, tempo maior que o debouncer (20 ms), e depois solta. Assim o
 *  resto do circuito (debounce -> detector de borda -> UC) ve exatamente
 *  um aperto, como se fosse o botao fisico.
 *
 *    '1' '2' '3' '4' -> botoes[0..3] (alternativas)
 *    'S'             -> botao_sistema
 *    'I'             -> botao_iniciar
 *    'R'             -> reset (KEY0)
 *    outros bytes    -> ignorados
 *
 *  Saidas ativas em nivel baixo: combinar com AND nos botoes fisicos.
 *  Sem byte nenhum (RX desconectado com pull-up), todas ficam em 1 e o
 *  controle impresso funciona normalmente.
 *--------------------------------------------------------------
 */
module controle_serial #(
    parameter CLOCKS_POR_BIT = 434,       // 115200 bauds @ 50 MHz
    parameter TEMPO_APERTO   = 3_000_000  // 60 ms @ 50 MHz
)(
    input            clock,
    input            reset,
    input            UART_RX,
    output     [3:0] virt_botoes_n,
    output           virt_sistema_n,
    output           virt_iniciar_n,
    output           virt_reset_n,
    output     [7:0] db_ultimo_byte
);

    wire [7:0] dado;
    wire       pronto;

    rx_serial_8N1 #(.CLOCKS_POR_BIT(CLOCKS_POR_BIT)) RX (
        .clock(clock),
        .reset(reset),
        .entrada_serial(UART_RX),
        .dado(dado),
        .pronto(pronto)
    );

    reg [6:0]  apertado;   // {reset, iniciar, sistema, botoes[3:0]}, ativo alto
    reg [21:0] contador;
    reg [7:0]  ultimo;

    initial begin
        apertado = 7'd0; contador = 0; ultimo = 8'd0;
    end

    function [6:0] decodifica(input [7:0] c);
        case (c)
            "1":     decodifica = 7'b000_0001;
            "2":     decodifica = 7'b000_0010;
            "3":     decodifica = 7'b000_0100;
            "4":     decodifica = 7'b000_1000;
            "S":     decodifica = 7'b001_0000;
            "I":     decodifica = 7'b010_0000;
            "R":     decodifica = 7'b100_0000;
            default: decodifica = 7'b000_0000;
        endcase
    endfunction

    always @(posedge clock or posedge reset) begin
        if (reset) begin
            apertado <= 7'd0;
            contador <= 0;
            ultimo   <= 8'd0;
        end else if (pronto && decodifica(dado) != 7'd0) begin
            // Novo aperto: substitui o anterior e reinicia o tempo
            apertado <= decodifica(dado);
            contador <= TEMPO_APERTO;
            ultimo   <= dado;
        end else if (contador != 0) begin
            contador <= contador - 1'b1;
            if (contador == 1) apertado <= 7'd0;
        end
    end

    assign virt_botoes_n  = ~apertado[3:0];
    assign virt_sistema_n = ~apertado[4];
    assign virt_iniciar_n = ~apertado[5];
    assign virt_reset_n   = ~apertado[6];
    assign db_ultimo_byte = ultimo;
endmodule
