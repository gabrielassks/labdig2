module mux_debug_sonar (
    input  wire [1:0]  sel_mux,
    input  wire [2:0]  posicao,
    input  wire [3:0]  estado_sensor,
    input  wire [11:0] distancia,
    input  wire        pwm,
    input  wire        echo,
    input  wire        trigger,
    input  wire        db_modo,
    input  wire [3:0]  estado_tx,
    input  wire [6:0]  dado_tx,
    input  wire [3:0]  estado_rx,
    input  wire [6:0]  dado_rx,
    input  wire        pronto_rx,
    input  wire        paridade_par_rx,
    input  wire        entrada_serial,
    input  wire [3:0]  estado_tx_sonar,
    input  wire [2:0]  indice_tx,
    input  wire [6:0]  dado_sonar,
    input  wire [3:0]  estado_sonar,
    input  wire [23:0] angulo_ascii,
    input  wire        iniciar_tx,
    input  wire        medir,
    output reg  [23:0] dados_hex,
    output reg  [9:0]  dados_led
);

    always @(*) begin
        dados_hex = 24'd0;
        dados_led = 10'd0;

        case (sel_mux)
            2'b00: begin
                dados_hex = {
                    1'b0, posicao,
                    estado_sensor,
                    pwm, echo, trigger, db_modo,
                    distancia
                };
                dados_led = {
                    posicao,
                    estado_sensor,
                    echo,
                    trigger,
                    pwm
                };
            end

            2'b01: begin
                dados_hex = {
                    estado_tx,
                    1'b0, dado_tx[6:4],
                    dado_tx[3:0],
                    estado_rx,
                    1'b0, dado_rx[6:4],
                    dado_rx[3:0]
                };
                dados_led = {
                    dado_rx,
                    pronto_rx,
                    paridade_par_rx,
                    entrada_serial
                };
            end

            2'b10: begin
                dados_hex = {
                    estado_tx_sonar,
                    1'b0, indice_tx,
                    1'b0, dado_sonar[6:4],
                    dado_sonar[3:0],
                    distancia[7:4],
                    distancia[3:0]
                };
                dados_led = {indice_tx, dado_sonar};
            end

            2'b11: begin
                dados_hex = {
                    estado_sonar,
                    estado_sensor,
                    3'b000, db_modo,
                    angulo_ascii[19:16],
                    angulo_ascii[11:8],
                    angulo_ascii[3:0]
                };
                dados_led = {
                    db_modo,
                    posicao,
                    estado_sonar,
                    iniciar_tx,
                    medir
                };
            end

            default: begin
                dados_hex = 24'd0;
                dados_led = 10'd0;
            end
        endcase
    end

endmodule
