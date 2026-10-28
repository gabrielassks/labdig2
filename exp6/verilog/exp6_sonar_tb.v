// PCS3645 - P1 Q2 - Atividade 2: Verificacao logica no ModelSim
// Cenario Q2: reset; 8 ciclos (20 a 160 graus) no modo 0;
//             comando serial 'a'; 1 ciclo no modo 1; desligamento.
// Este arquivo substitui exp6_sonar_tb.v (modulo preservado).
`timescale 1ns/1ns

module exp6_sonar_tb;
    localparam integer CLOCK_PERIOD = 20;    // 50 MHz
    localparam integer BIT_TIME = 8680;      // UART 115200 7E1
    localparam integer PERIODO_TESTE = 100000; // intervalo reduzido so na simulacao
    localparam integer ECO_NS = 294000;      // ~5 cm

    reg clock = 0;
    reg reset = 0;
    reg ligar = 0;
    reg [1:0] sel_mux = 2'b00;
    reg entrada_serial = 1'b1;
    reg echo = 1'b0;

    wire trigger, pwm, saida_serial, fim_posicao;
    wire [9:0] LEDR;
    wire [6:0] HEX5, HEX4, HEX3, HEX2, HEX1, HEX0;

    // Marcadores exclusivos do testbench, para facilitar a apresentacao.
    // 0=reset, 1=localizacao, 2=envio 'a', 3=atencao, 4=desligado, 5=fim.
    integer etapa = 0;
    integer ciclo = 0;       // quantidade de ciclos completos (1 a 9)
    integer posicao_inicio = 0; // posicao no inicio da medida (0..7)
    integer posicao_apos_8 = -1;
    integer erros = 0;
    reg comando_a_recebido = 0;

    always #(CLOCK_PERIOD/2) clock = ~clock;

    exp6_sonar #(
        .PERIODO_2S(PERIODO_TESTE),
        .TIMEOUT_ECHO_CICLOS(PERIODO_TESTE/2)
    ) dut (
        .clock(clock), .reset(reset), .ligar(ligar), .sel_mux(sel_mux),
        .entrada_serial(entrada_serial), .echo(echo),
        .trigger(trigger), .pwm(pwm), .saida_serial(saida_serial),
        .fim_posicao(fim_posicao), .LEDR(LEDR),
        .HEX5(HEX5), .HEX4(HEX4), .HEX3(HEX3),
        .HEX2(HEX2), .HEX1(HEX1), .HEX0(HEX0)
    );

    task executar_um_ciclo;
        input integer numero;
        input integer posicao_esperada;
        input integer modo_esperado;
        begin
            // Momento em que o sensor comeca sua medida.
            @(posedge trigger);
            posicao_inicio = dut.db_posicao;
            if (posicao_inicio !== posicao_esperada) begin
                $display("ERRO: ciclo %0d posicao inicial %0d, esperado %0d",
                         numero, posicao_inicio, posicao_esperada);
                erros = erros + 1;
            end
            if (dut.db_modo !== modo_esperado) begin
                $display("ERRO: ciclo %0d db_modo=%b, esperado %0d",
                         numero, dut.db_modo, modo_esperado);
                erros = erros + 1;
            end

            // Gera eco normal igual ao testbench do grupo.
            #(400000);
            echo = 1'b1;
            #(ECO_NS);
            echo = 1'b0;

            // fim_posicao marca o fim da transmissao e do ciclo.
            @(posedge fim_posicao);
            ciclo = numero;
            #1; // permite atualizar os registradores depois da borda de clock
            $display("Ciclo %0d: modo=%b, posicao inicio=%0d, posicao depois=%0d, t=%0t ns",
                     numero, dut.db_modo, posicao_inicio, dut.db_posicao, $time);
            if (modo_esperado == 1 && dut.db_posicao !== posicao_inicio) begin
                $display("ERRO: servo avancou no modo de atencao!");
                erros = erros + 1;
            end
        end
    endtask

    task enviar_a_7e1;
        reg paridade;
        integer b;
        reg [6:0] ascii_a;
        begin
            ascii_a = 7'h61; // 'a' minusculo
            paridade = ^ascii_a; // paridade PAR
            @(negedge clock);
            entrada_serial = 0; #(BIT_TIME); // start
            for (b=0; b<7; b=b+1) begin
                entrada_serial = ascii_a[b];
                #(BIT_TIME);
            end
            entrada_serial = paridade; #(BIT_TIME);
            entrada_serial = 1; #(BIT_TIME); // stop
        end
    endtask

    initial begin
        // Protecao contra deadlock do testbench em caso de falha no DUT.
        #100000000;
        $display("TIMEOUT: simulacao nao concluiu em 100 ms");
        $finish;
    end

    initial begin
        $display("==== P1 Q2 - INICIO ====");
        etapa = 0;
        reset = 1; ligar = 0;
        #1000;
        reset = 0;
        #1000;
        ligar = 1;
        etapa = 1;

        // 8 ciclos no modo de localizacao: posicoes 0..7 = 20..160 graus.
        executar_um_ciclo(1,0,0);
        executar_um_ciclo(2,1,0);
        executar_um_ciclo(3,2,0);
        executar_um_ciclo(4,3,0);
        executar_um_ciclo(5,4,0);
        executar_um_ciclo(6,5,0);
        executar_um_ciclo(7,6,0);
        executar_um_ciclo(8,7,0);
        posicao_apos_8 = dut.db_posicao;

        // Envia 'a' durante ESPERA_INTERVALO, antes do proximo disparo.
        etapa = 2;
        $display("Enviando 'a' em 7E1: t=%0t ns", $time);
        enviar_a_7e1();
        #100;
        comando_a_recebido = (dut.db_modo === 1'b1);
        if (!comando_a_recebido) begin
            $display("ERRO: apos comando 'a', db_modo nao ficou 1");
            erros = erros + 1;
        end
        $display("Recepcao de 'a': rx_dados=%h, modo=%b, t=%0t ns",
                 dut.U_FD.rx_dados, dut.db_modo, $time);

        // Apenas 1 ciclo no modo de atencao: deve manter a posicao.
        etapa = 3;
        executar_um_ciclo(9,posicao_apos_8,1);

        // Desliga imediatamente apos o ciclo de atencao.
        etapa = 4;
        ligar = 0;
        # (CLOCK_PERIOD*5);
        if (dut.db_modo !== 0 || dut.U_UC.estado !== 0) begin
            $display("ERRO: apos desligar, UC nao voltou ao repouso");
            erros = erros + 1;
        end
        $display("Desligamento: ligar=%b, estado=%0d, modo=%b, t=%0t ns",
                 ligar, dut.U_UC.estado, dut.db_modo, $time);
        etapa = 5;
        if (erros == 0)
            $display("==== Q2 CONCLUIDO: verificacoes automaticas OK ====");
        else
            $display("==== Q2 CONCLUIDO: %0d ERRO(S) ====" , erros);
        #1000;
        $finish;
    end
endmodule
