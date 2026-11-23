# Cenários de Teste – Sensor de Distância (`literalmente_circuito.v`)

**Premissas:** `clock` de 50 MHz; 1 cm ≈ 2941 clocks (≈ 58,8 µs de eco), com tolerância de ±1 cm. O reset é ativo em nível baixo (`reset = 0` por ≥ 25 ms, por causa do debouncer). O valor `999` indica leitura indisponível (timeout). Estados da FSM do sensor em `sensor_db_estado`: 0 = INICIAL, 1 = PREPARAÇÃO, 2 = ENVIA_TRIGGER, 3 = ESPERA_ECHO, 4 = MEDIDA, 5 = ARMAZENAMENTO, 6 = FINAL_MEDIDA, E = TIMEOUT.

---

## Cenário de Teste 1 – Reset e medição periódica válida

Verifica o estado após o reset (FSM em 0, trigger em 0, leitura em `999`) e o disparo automático da primeira medição cerca de 100 ms depois. O pulso de `sensor_trigger` deve durar 10 µs (500 clocks).

Em seguida, aplica ecos de 25 cm, 150 cm e 10 cm em medições consecutivas, sem reset. A FSM deve percorrer 3 → 4 → 5 → 6 e levantar `sensor_pronto`. A leitura anterior deve ser mantida enquanto a nova medição está em andamento.

**Tabela 1 – Descrição e Resultados Simulados do Cenário de Teste 1**

| Entradas | Saídas Esperadas | Resultado Simulado OK? | Análise de Não Conformidades |
|---|---|---|---|
| `reset = 0` por ≥ 25 ms, depois `reset = 1`; `sensor_echo = 0` | `sensor_trigger = 0`; `sensor_pronto = 0`; FSM em 0; leitura armazenada = `999` | | |
| Aguardar ≈ 100 ms | FSM 0 → 1 → 2; `sensor_trigger = 1` por 500 clocks; depois FSM em 3 | | |
| Echo de 1,5 ms (25 cm) | FSM 3 → 4 → 5 → 6; `sensor_pronto = 1`; leitura = `025` | | |
| Nova medição com echo de 8,85 ms (150 cm) | `sensor_pronto = 0` durante a medição, com leitura `025` mantida; ao final, `sensor_pronto = 1` e leitura = `150` | | |
| Nova medição com echo de 600 µs (10 cm) | Leitura = `010` (carry correto entre dígitos BCD) | | |

---

## Cenário de Teste 2 – Timeout do sensor

Verifica o comportamento quando o eco não chega (sensor desconectado) ou quando fica travado em nível alto. Após 1 s (50.000.000 clocks) a FSM deve ir para TIMEOUT e registrar `999`, sem ficar presa e sem guardar valor parcial.

O teste também confirma que o sensor se recupera: uma medição válida seguinte, sem reset, deve atualizar a leitura normalmente.

**Tabela 2 – Descrição e Resultados Simulados do Cenário de Teste 2**

| Entradas | Saídas Esperadas | Resultado Simulado OK? | Análise de Não Conformidades |
|---|---|---|---|
| Trigger enviado; `sensor_echo = 0` por 1 s | FSM em 3 → E (`0000110`) → 6; `sensor_pronto = 1`; leitura = `999` | | |
| Trigger enviado; `sensor_echo = 1` e nunca desce (1 s) | FSM em 4 → E → 6; leitura = `999` (valor parcial descartado) | | |
| Echo válido de 1,5 ms na medição seguinte | Leitura = `025`; FSM volta ao fluxo normal | | |

---

## Cenário de Teste 3 – Distância na jogada e envio pela UART

Verifica a integração do sensor com o jogo. Ao pressionar o botão (estado REGISTRA), a distância da última leitura concluída é capturada. Depois da validação, a UART envia `1` (acerto) ou `0` (erro), seguido de `D`, três dígitos e `LF`.

Verifica também dois casos de borda: jogada no meio de uma medição, que usa a leitura anterior e nunca um valor parcial, e jogada sem leitura válida (logo após o reset ou após timeout), que envia `D999`.

**Tabela 3 – Descrição e Resultados Simulados do Cenário de Teste 3**

| Entradas | Saídas Esperadas | Resultado Simulado OK? | Análise de Não Conformidades |
|---|---|---|---|
| Leitura de 25 cm; botão correto pressionado | `UART_TX` envia `1`, `D`, `0`, `2`, `5`, `LF` (7N2); `leds_rgb = 010` | | |
| Leitura de 150 cm; botão errado pressionado | `UART_TX` envia `0`, `D`, `1`, `5`, `0`, `LF`; `leds_rgb = 100` | | |
| Botão pressionado com medição em andamento (leitura anterior = 25 cm; nova = 150 cm) | Quadro enviado com `D025`; a nova leitura não altera o quadro | | |
| Botão pressionado antes da 1ª medição ou após timeout | Quadro com `D999` | | |
| Eventos `S`, `P`, `F`, `R` do jogo | Enviados sozinhos, sem `D` nem dígitos; `uart_perda_evento = 0` | | |
