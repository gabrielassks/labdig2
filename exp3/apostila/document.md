EPUSP — PCS3645 — Laboratório de Projeto de Sistemas Digitais II
Interface com Sensor Ultrassônico de
Distância (Desafio)
Versão 2026
1. Especificação da Atividade 5 (Desafio)
O objetivo do desafio é criar um sistema de sensoriamento do espaço físico em que o sensor de distância
ultrassônico HC-SR04 está ao eixo de um servomotor.
Para essa finalidade, já se dispõe, no Laboratório Digital, de uma montagem como a da Figura 1, em que
o sensor de distância HC-SR04 está fixado ao eixo de um servomotor 9G SG90.
Figura 1 – Montagem com Servomotor 9g SG90 e Sensor de Distância HC-SR04
No desafio, deve-se desenvolver um circuito programável encabeçado pelo módulo topo exp3_desafio.v.
Esse módulo deve possuir as interfaces mínimas mostradas na Figura 2 e funciona da seguinte forma:
I. Inicialmente, o usuário controla, pela entrada posicao, a posição do servomotor na qual o objeto
a ser medido se encontra. O servomotor deve se movimentar para a posicao escolhida, gerando
um sinal PWM (Pulse-Width Modulation) na saída controle_servo.
II. A medida da distância é efetuada pelo acionamento da entrada medir.
module exp3_desafio (
input wire clock,
input wire reset,
input wire medir,
input wire echo,
input wire [1:0] posicao,
output wire trigger,
output wire [6:0] hex0, // digito da unidade da medida
output wire [6:0] hex1, // digito da dezena da medida
output wire [6:0] hex2, // digito da centena da medida
output wire pronto,
output wire controle_servo,
output wire db_medir, // depuracao do sinal medir
output wire db_echo, // depuracao do sinal echo
output wire db_trigger, // depuracao do sinal trigger
output wire db_controle,// depuracao do sinal controle_servo
output wire [1:0] db_posicao, // depuração do sinal posicao (servo)
output wire [6:0] db_estado // depuracao: estado da UC
);
Figura 2 – Interface do módulo Verilog ‘exp3_desafio’.
Siga o roteiro a seguir para projetar o circuito do desafio:
Transmissão Serial Assíncrona - Desafio (2026) 1

EPUSP  —  PCS3645 —  Laboratório  de Projeto de Sistemas Digitais II
a)  Projete o circuito exp3_desafio e faça a pinagem dos sinais de acordo com a designação de pinos
da Tabela 1.
DICA: Aproveite o módulo ‘controle_servo’ da Experiência 1 e curto-circuite os sinais de clock e
reset entre ‘controle_servo’ e ‘exp3_sensor’.
Tabela 1 – Designação de Pinos para as Interfaces Mínimas do Módulo ‘exp3_desafio’
| sinal           | pino                  |                                          | Analog Discovery  |
| --------------- | --------------------- | ---------------------------------------- | ----------------- |
| clock           | CLK_50                |                                          | -                 |
| reset           | chave SW0             |                                          | -                 |
| medir           | chave SW1             |                                          | -                 |
| echo            | GPIO_1_D3             |                                          | -                 |
| trigger         | GPIO_1_D1             |                                          | -                 |
| controle_servo  | GPIO_1_D5             |                                          | -                 |
| posicao[1]      | chave SW2             |                                          | -                 |
| posicao[0]      | chave SW3             |                                          | -                 |
| hex0 a hex2     | displays HEX0 a HEX2  |                                          | -                 |
| pronto          | LED LEDR[0]           |                                          | -                 |
| db_medir        | LED LEDR[1]           |                                          | -                 |
| db_trigger      | GPIO_1_D33            | CH1+ (Scope) – alternar com db_controle  |                   |
| db_echo         | GPIO_1_D35            |                                          | CH2+ (Scope)      |
| db_controle     | GPIO_1_D31            | CH1+ (Scope) – alternar com db_trigger   |                   |
| db_posicao[1]   | LED LEDR[3]           |                                          | -                 |
| db_posicao[0]   | LED LEDR[2]           |                                          | -                 |
| db_estado       | display HEX5          |                                          | -                 |

b)  Crie um Plano de Testes para o desafio (ex.: um objeto por posição do servomotor com distâncias
diferentes para o sensor de distância).
c)  Verifique o funcionamento do circuito (por exemplo, simulando-o e/ou utilizando os equipamentos
da bancada para monitorar os sinais db_controle, db_posicao, db_trigger e db_echo).
d)  Realize a montagem física das conexões da placa FPGA com o Analog Discovery, com o servomotor
e com o sensor de distância.
DICA: Não se esqueça de iniciar as conexões pelos terminais GND e garanta que sensor de
distância, servomotor, fonte externa de 5V do servomotor, Analog Discovery e placa
FPGA possuem GND comum.
e)  Execute o Plano de Testes na montagem experimental.
f)  Documente os resultados experimentais observados no Relato da Experiência.
g)  Submeta o arquivo QAR do desafio, denominado exp3_desafio_ TxByy.qar, junto com o relato
da experiência.
h)  Submeta  o  arquivo  ZIP  de  eventual  simulação  do  desafio,  denominado
exp3_desafio_ModelSim_TxByy.zip, junto com o relato da experiência.
Histórico de Revisões
E.T.M. & A.V.S.N / 2026 (versão inicial)
 Transmissão Serial Assíncrona - Desafio (2026)  2
