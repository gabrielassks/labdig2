`timescale 1ns/1ps
/* Testbench do controle serial (plano B: joystick USB).
 * Envia '3', 'I', 'S', 'x' (ignorado) e 'R' serializados a 115200 bauds
 * e confere a linha virtual de cada botao (ativa em nivel baixo).
 * TEMPO_APERTO reduzido para a simulacao ficar curta. */
module controle_serial_tb;
    localparam CLK_NS = 20;               // 50 MHz
    localparam BIT_NS = 434 * CLK_NS;     // 115200 bauds
    localparam APERTO = 2000;             // clocks (60 ms na placa)

    reg clock = 0, rx = 1;
    wire [3:0] botoes_n;
    wire sistema_n, iniciar_n, reset_n;
    wire [7:0] ultimo;
    integer erros = 0;

    always #(CLK_NS/2) clock = ~clock;

    controle_serial #(.TEMPO_APERTO(APERTO)) DUT (
        .clock(clock), .reset(1'b0), .UART_RX(rx),
        .virt_botoes_n(botoes_n), .virt_sistema_n(sistema_n),
        .virt_iniciar_n(iniciar_n), .virt_reset_n(reset_n),
        .db_ultimo_byte(ultimo)
    );

    task envia(input [7:0] b);
        integer i;
        begin
            rx = 0; #(BIT_NS);
            for (i = 0; i < 8; i = i + 1) begin rx = b[i]; #(BIT_NS); end
            rx = 1; #(BIT_NS);
        end
    endtask

    task confere(input [6:0] esperado_n, input [8*16-1:0] nome);
        begin
            if ({reset_n, iniciar_n, sistema_n, botoes_n} !== esperado_n) begin
                $display("ERRO %0s: linhas=%b esperado=%b", nome, {reset_n, iniciar_n, sistema_n, botoes_n}, esperado_n);
                erros = erros + 1;
            end else
                $display("ok   %0s: linhas=%b", nome, {reset_n, iniciar_n, sistema_n, botoes_n});
        end
    endtask

    task espera_soltar;
        begin #(APERTO * CLK_NS + 100); end
    endtask

    initial begin
        #(5 * BIT_NS);
        confere(7'b111_1111, "ocioso");

        envia("3");  #(CLK_NS * 10); confere(7'b111_1011, "'3'");
        espera_soltar;               confere(7'b111_1111, "solta '3'");

        envia("I");  #(CLK_NS * 10); confere(7'b101_1111, "'I'");
        espera_soltar;
        envia("S");  #(CLK_NS * 10); confere(7'b110_1111, "'S'");
        espera_soltar;
        envia("x");  #(CLK_NS * 10); confere(7'b111_1111, "'x' ignorado");
        envia("R");  #(CLK_NS * 10); confere(7'b011_1111, "'R'");
        espera_soltar;               confere(7'b111_1111, "solta 'R'");

        if (erros == 0) $display("TESTE OK: controle_serial");
        else            $display("TESTE FALHOU: %0d erro(s)", erros);
        $finish;
    end
endmodule
