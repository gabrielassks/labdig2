`timescale 1ns/1ps

// Teste isolado do transmissor UART e do empacotador do SEM2.
// Espera a sequencia S, 1D015\r\n e P no formato 115200 baud, 8N1.
module teste_serial_uart_tb;

    localparam integer PERIODO_BIT_NS = 434 * 20;

    reg clock = 1'b0;
    reg reset = 1'b1;
    reg evento_jogo = 1'b0;
    reg [6:0] ascii_jogo = 7'h00;
    reg [11:0] distancia_bcd = 12'h000;
    wire serial_tx;
    wire ocupado;
    wire perda_evento;

    uart_jogo_distancia DUT (
        .clock(clock),
        .reset(reset),
        .evento_jogo(evento_jogo),
        .ascii_jogo(ascii_jogo),
        .distancia_bcd(distancia_bcd),
        .serial_tx(serial_tx),
        .ocupado(ocupado),
        .perda_evento(perda_evento)
    );

    always #10 clock = ~clock;

    task emitir_evento;
        input [6:0] evento;
        input [11:0] distancia;
        begin
            @(negedge clock);
            ascii_jogo = evento;
            distancia_bcd = distancia;
            evento_jogo = 1'b1;
            @(negedge clock);
            evento_jogo = 1'b0;
        end
    endtask

    task conferir_byte;
        input [7:0] esperado;
        reg [7:0] recebido;
        integer bit_idx;
        begin
            @(negedge serial_tx);
            #(PERIODO_BIT_NS / 2);
            if (serial_tx !== 1'b0)
                $fatal(1, "Start bit invalido antes do byte esperado 0x%02h", esperado);

            #(PERIODO_BIT_NS);
            for (bit_idx = 0; bit_idx < 8; bit_idx = bit_idx + 1) begin
                recebido[bit_idx] = serial_tx;
                #(PERIODO_BIT_NS);
            end

            if (serial_tx !== 1'b1)
                $fatal(1, "Stop bit invalido no byte recebido 0x%02h", recebido);
            if (recebido !== esperado)
                $fatal(1, "Byte recebido 0x%02h, esperado 0x%02h", recebido, esperado);

            if (esperado == 8'h0A)
                $display("[OK] RX '\\n' (0x0A), stop bit valido");
            else
                $display("[OK] RX '%c' (0x%02h), stop bit valido", recebido, recebido);
        end
    endtask

    task aguardar_ocioso;
        begin
            wait (ocupado == 1'b0);
            #1;
        end
    endtask

    initial begin
        #100;
        reset = 1'b0;

        emitir_evento(7'h53, 12'h015); // S: jogo iniciado
        conferir_byte(8'h53);
        aguardar_ocioso();

        emitir_evento(7'h31, 12'h015); // 1D015\r\n: acerto + distancia
        conferir_byte(8'h31);
        conferir_byte(8'h44);
        conferir_byte(8'h30);
        conferir_byte(8'h31);
        conferir_byte(8'h35);
        conferir_byte(8'h0D);
        conferir_byte(8'h0A);
        aguardar_ocioso();

        emitir_evento(7'h50, 12'h015); // P: proxima rodada
        conferir_byte(8'h50);
        aguardar_ocioso();

        if (perda_evento !== 1'b0)
            $fatal(1, "A UART sinalizou perda de evento inesperada");

        $display("Teste serial SEM2 concluido: quadros 8N1 e bytes do protocolo corretos.");
        $finish;
    end

    initial begin
        #20_000_000;
        $fatal(1, "Timeout no teste serial SEM2");
    end

endmodule
