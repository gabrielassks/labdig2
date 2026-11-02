/* --------------------------------------------------------------------------
 *  Arquivo   : interface_hcsr04.v
 * --------------------------------------------------------------------------
 *  Descricao : circuito de interface com sensor ultrassonico de distancia
 *              
 * --------------------------------------------------------------------------
 *  Revisoes  :
 *      Data        Versao  Autor             Descricao
 *      07/09/2024  1.0     Edson Midorikawa  versao em Verilog
 * --------------------------------------------------------------------------
 */
 
module interface_hcsr04 #(
    parameter integer TIMEOUT_ECHO_CICLOS = 50000000
) (
    input wire         clock,
    input wire         reset,
    input wire         medir,
    input wire         echo,
    output wire        trigger,
    output wire [11:0] medida,
    output wire        pronto,
    output wire [3:0]  db_estado
);

    // Sinais internos
    wire        s_zera;
    wire        s_gera;
    wire        s_registra;
    wire        s_fim_medida;
    wire [11:0] s_medida;
    wire        s_zera_fd;
    wire        s_fim_trigger;
    wire        s_fim_timeout;
    wire        s_zera_timeout;
    wire        s_conta_timeout;
    wire        s_medida_invalida;

    // O reset geral tambem deve zerar o fluxo de dados para garantir MEDIDA=000.
    assign s_zera_fd = reset | s_zera;

    // Unidade de controle
    interface_hcsr04_uc U1 (
        .clock     (clock       ),
        .reset     (reset       ),
        .medir     (medir       ),
        .echo      (echo        ),
        .fim_medida(s_fim_medida),
        .fim_trigger(s_fim_trigger),
        .fim_timeout(s_fim_timeout),
        .zera      (s_zera      ),
        .gera      (s_gera      ),
        .registra  (s_registra  ),
        .pronto    (pronto      ),
        .medida_invalida(s_medida_invalida),
        .zera_timeout(s_zera_timeout),
        .conta_timeout(s_conta_timeout),
        .db_estado (db_estado   )
    );

    // Fluxo de dados
    interface_hcsr04_fd #(
        .TIMEOUT_ECHO_CICLOS(TIMEOUT_ECHO_CICLOS)
    ) U2 (
        .clock         (clock),
        .pulso         (echo),
        .zera          (s_zera_fd),
        .gera          (s_gera),
        .registra      (s_registra),
        .medida_invalida(s_medida_invalida),
        .zera_timeout  (s_zera_timeout),
        .conta_timeout (s_conta_timeout),
        .fim_trigger   (s_fim_trigger),
        .fim_timeout   (s_fim_timeout),
        .fim_medida    (s_fim_medida),
        .trigger       (trigger),
        .distancia     (s_medida)
    );

    // Saída
    assign medida = s_medida; 

endmodule
