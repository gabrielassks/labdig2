module debouncer #(
    parameter DEBOUNCE_CNT = 1000000 // Ex: 20ms @ 50MHz clock
)(
    input clk,
    input rst_n,
    input button_in,
    output reg button_out
);

    reg [19:0] counter; // Contador longo o suficiente
    reg state;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            counter <= 0;
            state <= 0;
            button_out <= 0;
        end else begin
            if (button_in !== state) begin
                // Se a entrada mudou, reseta o contador
                counter <= 0;
                state <= button_in;
            end else if (counter < DEBOUNCE_CNT) begin
                // Se a entrada está estável, incrementa
                counter <= counter + 1;
            end else begin
                // Tempo estável alcançado, atualiza a saída
                button_out <= state;
            end
        end
    end
endmodule
