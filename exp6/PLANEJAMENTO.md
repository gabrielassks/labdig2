# Experiência 6 — Sistema de Sonar Modificado

## Arquitetura

```text
entrada_serial -> rx_serial_7E1 -> dados/pronto/paridade -> exp6_sonar_uc
                                                        | medir
                                                        | iniciar_tx
                                                        | avanca_posicao
                                                        v
exp6_sonar_fd: sensor HC-SR04, servo/posicao, transmissor 7E1, temporizador
       ^                         |
       +------ fim_medida/fim_tx/fim_2seg/db_posicao

exp6_sonar -> FD + UC -> trigger, echo, pwm, saida_serial, fim_posicao, db_modo
```

O contador de posição é avançado apenas pela UC no modo de localização. Como o PWM do servo depende da posição armazenada, manter o contador parado mantém o conjunto servo/sensor na posição atual. A UC possui sequências distintas de localização e atenção; a seleção do modo não mascara diretamente o PWM no fluxo de dados.

## Sequências previstas

```mermaid
stateDiagram-v2
    [*] --> INICIAL
    INICIAL --> L_DISPARA_MEDIDA
    L_DISPARA_MEDIDA --> L_ESPERA_MEDIDA
    L_ESPERA_MEDIDA --> L_DISPARA_TX: fim_medida
    L_DISPARA_TX --> L_ESPERA_TX
    L_ESPERA_TX --> L_AVANCA: fim_tx / modo=localizacao
    L_ESPERA_TX --> A_FINAL_CICLO: fim_tx / modo=atencao
    L_AVANCA --> L_FINAL_CICLO: sem comando a
    L_AVANCA --> A_FINAL_CICLO: modo atencao ou comando a
    L_FINAL_CICLO --> L_ESPERA_INTERVALO: modo=localizacao
    L_FINAL_CICLO --> A_ESPERA_INTERVALO: modo=atencao
    L_ESPERA_INTERVALO --> L_DISPARA_MEDIDA: fim_2seg / modo=localizacao
    L_ESPERA_INTERVALO --> A_DISPARA_MEDIDA: fim_2seg / modo=atencao

    A_DISPARA_MEDIDA --> A_ESPERA_MEDIDA: modo=atencao
    A_DISPARA_MEDIDA --> L_DISPARA_MEDIDA: recebeu v
    A_ESPERA_MEDIDA --> A_DISPARA_TX: fim_medida / modo=atencao
    A_ESPERA_MEDIDA --> L_ESPERA_MEDIDA: recebeu v
    A_DISPARA_TX --> A_ESPERA_TX: modo=atencao
    A_DISPARA_TX --> L_DISPARA_TX: recebeu v
    A_ESPERA_TX --> A_FINAL_CICLO: fim_tx / modo=atencao
    A_ESPERA_TX --> L_ESPERA_TX: recebeu v
    A_FINAL_CICLO --> A_ESPERA_INTERVALO: modo=atencao
    A_FINAL_CICLO --> L_DISPARA_MEDIDA: recebeu v
    A_ESPERA_INTERVALO --> A_DISPARA_MEDIDA: fim_2seg / modo=atencao
    A_ESPERA_INTERVALO --> L_DISPARA_MEDIDA: recebeu v
```

Os caracteres `a` e `v` só alteram o modo quando recebidos em 7E1 com paridade correta. A posição só é incrementada no estado `L_AVANCA`; assim, `a` recebido durante essa etapa suprime o avanço, enquanto `v` retoma a sequência na posição corrente.

## Plano de testes

| Grupo | Estímulo | Verificações |
|---|---|---|
| Receptor isolado | Quadros 7E1 válidos e inválidos | `dados_ascii`, `pronto`, bit de paridade e estado de recepção |
| Inicialização | Reset e `ligar` | Começa no modo 0 e realiza o fluxo normal de medição/transmissão |
| Comandos inválidos | `A`, `V`, outro caractere e `a` com paridade errada | `db_modo` não muda |
| Entrada em atenção | `a` minúsculo com paridade correta | `db_modo` passa a 1; contador de posição fica estável |
| Operação em atenção | Aguardar pelo menos dois ciclos de medida | Trigger e transmissão continuam; posição do servo não avança |
| Retorno | `v` minúsculo com paridade correta | `db_modo` passa a 0; posição preservada e varredura retoma |
| Regressão | Casos de timeout, transmissão 7E1, temporização e desligamento da Exp5 | Comportamento existente continua funcional |

O `exp6_rx_tb.v` valida o receptor 7E1 isoladamente; `exp6_modes_tb.v` valida os comandos e os dois modos; `exp6_sonar_tb.v` preserva a regressão do sistema da Exp5. Os testbenches usam parâmetros menores para o intervalo e para o timeout do eco, preservando a taxa serial real de 115200 baud (434 ciclos de clock de 50 MHz por bit). O `rx_serial_tb.v` do professor permanece como referência para ModelSim; ele não compila no Icarus disponível porque esse simulador não suporta o array de structs usado nele.

## Plano de execução na bancada

1. Revisar a compilação e a pinagem do projeto antes de programar a placa.
2. Verificar alimentação e GND comum; ligar servo e HC-SR04 conforme a montagem da Exp5 e manter os sinais compatíveis com a FPGA.
3. Ligar o TX do adaptador serial à entrada `GPIO_0_D3` (`entrada_serial`) e configurar o terminal para 115200 baud, 7 bits, paridade par e 1 stop bit (7E1).
4. Testar primeiro localização; enviar `a` e observar `db_modo`, posição do servo, trigger e atividade serial.
5. Enviar `v`, confirmar que a varredura continua do ângulo preservado e repetir comandos inválidos para confirmar que são ignorados.
6. Capturar formas de onda dos sinais de depuração e registrar o resultado dos testes e eventuais ocorrências para o relatório.

## Pinos usados

| Sinal | Recurso DE0-CV | Pino FPGA |
|---|---|---|
| `clock` | CLOCK_50 | M9 |
| `reset` | SW0 | U13 |
| `ligar` | SW1 | V13 |
| `entrada_serial` | GPIO_0_D3 | C16 |
| `trigger` | GPIO_1_D1 | A12 |
| `echo` | GPIO_1_D3 | B12 |
| `pwm` | GPIO_0_D35 | T15 |
| `saida_serial` | GPIO_0_D1 | B16 |
| `fim_posicao` | GPIO_1_D35 | K16 |
| `db_modo` | LEDR0 | AA2 |

## Escopo não incluído

A multiplexação de sinais adicionais nos seis displays e nos LEDs é um desafio opcional na apostila. Nesta primeira execução, os displays atuais da Exp5 permanecem para depuração básica; `db_modo` é mostrado em LEDR0.
