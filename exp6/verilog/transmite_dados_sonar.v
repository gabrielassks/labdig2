module transmite_dados_sonar (
    input  wire        clock,
    input  wire        reset,
    input  wire        partida,
    input  wire [23:0] angulo_ascii,
    input  wire [11:0] distancia_bcd,
    output wire        saida_serial,
    output reg         fim_tx,
    output reg  [3:0]  db_estado,
    output wire [2:0]  db_indice,
    output wire [6:0]  db_dados_ascii,
    output wire [3:0]  db_estado_caractere
);

    localparam AGUARDA    = 3'd0;
    localparam DISPARA    = 3'd1;
    localparam ESPERA_TX  = 3'd2;
    localparam FINALIZA   = 3'd3;
    localparam ESPERA_BAIXA = 3'd4;

    reg [2:0] estado;
    reg [2:0] indice;
    reg [23:0] angulo_reg;
    reg [11:0] distancia_reg;
    reg [6:0] dados_ascii;
    reg partida_caractere;
    wire pronto_caractere;
    wire [3:0] estado_caractere;
    wire tick_serial;

    always @(posedge clock or posedge reset) begin
        if (reset) begin
            estado        <= AGUARDA;
            indice        <= 0;
            angulo_reg    <= 0;
            distancia_reg <= 0;
        end else begin
            estado <= estado;

            case (estado)
                AGUARDA: begin
                    if (partida) begin
                        angulo_reg    <= angulo_ascii;
                        distancia_reg <= distancia_bcd;
                        indice        <= 0;
                        estado        <= DISPARA;
                    end
                end

                DISPARA:
                    estado <= ESPERA_TX;

                ESPERA_TX: begin
                    if (pronto_caractere) begin
                        if (indice == 3'd7)
                            estado <= FINALIZA;
                        else begin
                            indice <= indice + 1'b1;
                            estado <= DISPARA;
                        end
                    end
                end

                FINALIZA:
                    estado <= ESPERA_BAIXA;

                ESPERA_BAIXA: begin
                    if (!partida)
                        estado <= AGUARDA;
                end

                default:
                    estado <= AGUARDA;
            endcase
        end
    end

    always @(*) begin
        partida_caractere = 1'b0;
        dados_ascii = 7'h30;
        fim_tx = 1'b0;
        db_estado = estado;

        case (indice)
            3'd0: dados_ascii = angulo_reg[23:16];
            3'd1: dados_ascii = angulo_reg[15:8];
            3'd2: dados_ascii = angulo_reg[7:0];
            3'd3: dados_ascii = 7'h2c;
            3'd4: dados_ascii = 7'd48 + distancia_reg[11:8];
            3'd5: dados_ascii = 7'd48 + distancia_reg[7:4];
            3'd6: dados_ascii = 7'd48 + distancia_reg[3:0];
            3'd7: dados_ascii = 7'h23;
            default: dados_ascii = 7'h30;
        endcase

        if (estado == DISPARA)
            partida_caractere = 1'b1;
        if (estado == FINALIZA)
            fim_tx = 1'b1;
    end

    assign db_indice = indice;
    assign db_dados_ascii = dados_ascii;
    assign db_estado_caractere = estado_caractere;

    tx_serial_7E1_core U_TX_SERIAL (
        .clock       (clock),
        .reset       (reset),
        .partida     (partida_caractere),
        .dados_ascii (dados_ascii),
        .saida_serial(saida_serial),
        .pronto      (pronto_caractere),
        .db_tick     (tick_serial),
        .db_estado   (estado_caractere)
    );

endmodule