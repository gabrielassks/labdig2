# LiteralMente 2.0 — Semana 5: como rodar

O software é um único programa Python (`servidor.py`). Ele serve o jogo e o dashboard no navegador e, quando há placa, lê a FPGA pela serial. Não precisa de internet.

| Endereço | O que é |
|---|---|
| http://localhost:8000/web/index.html | Jogo |
| http://localhost:8000/web/dashboard.html | Diário de Aventura (dashboard das partidas) |

Há dois jeitos de rodar:

- **Simulação** (`--mock`): sem placa. Você joga pelo teclado ou mouse. Bom para testar em casa.
- **FPGA**: com a DE0-CV ligada pelo conversor CP2102. É o modo da bancada.

E três opções de controle, escolhidas no **`INICIAR_FPGA_WINDOWS.bat`** (detalhes em [Controle USB](#controle-usb-plano-b-do-controle-impresso)):

| Opção | Controle | Placa | Quem decide o jogo |
|---|---|---|---|
| **1** | Controle impresso (nos GPIO da FPGA) | Sim | FPGA |
| **2** | Joystick USB no PC | Sim (+ fio TXD → PIN_T15) | FPGA |
| **3** | Joystick USB no PC | Não | PC (simulação) |

---

## Requisitos

- **Python 3.10 ou mais novo** (`python3 --version` no WSL, `py -3 --version` no Windows).
- **pyserial**, só para o modo FPGA. Sem ele, o servidor abre direto em simulação.
- Um navegador (Chrome, Edge ou Firefox).

---

## Windows (recomendado na bancada)

### 1. Instalar a dependência (uma vez)

Abra o terminal (PowerShell ou Prompt) dentro da pasta `sem5` e rode:

```bat
py -3 -m pip install -r requirements.txt
```

### 2a. Rodar em simulação (sem placa)

Dê dois cliques em **`INICIAR_SIMULACAO_WINDOWS.bat`**. Ele sobe o servidor e abre o jogo no navegador.

Ou, pelo terminal:

```bat
py -3 servidor.py --mock
```

### 2b. Rodar com a FPGA

1. Programe a placa no Quartus e ligue o CP2102: RXD do CP2102 no `UART_TX` (PIN_T18) e GND com GND.
2. Descubra a porta COM: **Gerenciador de Dispositivos → Portas (COM e LPT) → "Silicon Labs CP210x … (COM3)"**.
3. Dê dois cliques em **`INICIAR_FPGA_WINDOWS.bat`**. Ele pergunta:
   - **qual controle**: `1` impresso, `2` USB via FPGA ou `3` USB só no PC (veja [Controle USB](#controle-usb-plano-b-do-controle-impresso));
   - **a porta COM** (ex.: `COM3`). Na opção 3 ele não pede porta, porque não usa a placa.

Ou, pelo terminal:

```bat
py -3 servidor.py COM3                     :: opção 1 (controle impresso)
py -3 servidor.py COM3 --controle usb      :: opção 2 (joystick USB, FPGA decide)
py -3 servidor.py --mock --controle usb    :: opção 3 (joystick USB, sem placa)
```

Se a porta não abrir, o servidor avisa e entra sozinho em simulação. Confira a porta e se nenhum outro programa (Tera Term, monitor serial) está usando ela.

### 3. Dashboard

Dê dois cliques em **`ABRIR_DASHBOARD_WINDOWS.bat`**. Se o servidor já estiver rodando, ele só abre a página; se não, sobe o servidor em simulação antes.

---

## WSL (Ubuntu)

### 1. Instalar a dependência (uma vez)

```bash
cd ~/labdig2/sem5
python3 -m pip install -r requirements.txt
```

### 2a. Rodar em simulação (sem placa)

```bash
cd ~/labdig2/sem5
python3 servidor.py --mock
```

O navegador do **Windows** acessa o servidor do WSL normalmente pelo `localhost`. Abra http://localhost:8000/web/index.html ou, de outro terminal do WSL:

```bash
explorer.exe "http://localhost:8000/web/index.html"
explorer.exe "http://localhost:8000/web/dashboard.html"
```

Para encerrar o servidor: `Ctrl+C` no terminal onde ele está rodando.

### 2b. Rodar com a FPGA no WSL (opcional)

O WSL não enxerga USB sozinho. Para a bancada, **é mais simples usar o Windows** (seção acima). Se quiser mesmo pelo WSL:

1. No **PowerShell como administrador** (uma vez): `winget install usbipd`
2. Ainda no PowerShell, liste e encaminhe o CP2102 para o WSL:
   ```powershell
   usbipd list                          # anote o BUSID do "CP210x" (ex.: 2-3)
   usbipd bind --busid 2-3              # só na primeira vez
   usbipd attach --wsl --busid 2-3      # repetir sempre que replugar o cabo
   ```
3. No WSL:
   ```bash
   ls /dev/ttyUSB*                      # deve aparecer /dev/ttyUSB0
   sudo usermod -aG dialout $USER       # uma vez; depois feche e reabra o WSL
   python3 servidor.py /dev/ttyUSB0
   ```

> Rode o servidor em **um lugar só** (WSL ou Windows). Os dois usam as portas 8000 e 8765 e entram em conflito.

---

## Como jogar no modo simulação

| Tela | Teclas |
|---|---|
| Insira o cartucho (tela inicial escura) | `I`, `Enter`, espaço ou clique (simula o botão iniciar) |
| Título | `1`–`4`, `M`, `S`, `Enter`, espaço ou clique |
| Seleção de cartucho | `M`, `V` ou setas trocam o modo; `1`–`4`, `S`, `Enter`, espaço (ou clique no selecionado) começam |
| Pergunta | `1`–`4` responde (ou clique na alternativa); `M` interrompe a partida e volta ao título |
| Resultado da fase | `P`, `1`–`4`, `Enter`, espaço ou clique avançam; `M` interrompe e volta ao título |
| Fim de jogo | `1`–`4`, `M`, `S`, `Enter`, espaço ou clique voltam à seleção de modo |

Outras teclas:

- `R`: reinicia (como o reset da placa).
- `D`: abre ou fecha o **painel de debug**, onde você escolhe a distância simulada do sensor (15, 45 ou 90 cm, ou timeout).
- `F`: liga o **medidor de FPS** (funciona também com a FPGA). Ele mostra "RF3 OK" se o mínimo ficar ≥ 30 FPS.

Com a FPGA conectada, o teclado não controla o jogo; só os botões da placa. O painel de debug some.

---

## Controle USB (plano B do controle impresso)

Se o controle impresso falhar, dá para jogar com um joystick USB estilo SNES (ex.: Super N-SNES) ligado no **PC**. O navegador lê o controle (Gamepad API), então não precisa de driver nem de `usbipd`: plugue o joystick no **Windows** e use o Chrome ou o Edge.

Ao abrir **`INICIAR_FPGA_WINDOWS.bat`**, ele pergunta qual controle vai ser usado:

| Opção | O que acontece | Comando equivalente |
|---|---|---|
| **1** Controle impresso | Como sempre: os botões estão nos GPIO da FPGA. O joystick é ignorado. | `py -3 servidor.py COM3 --controle impresso` |
| **2** USB via FPGA | Cada botão do joystick vira 1 byte que o servidor manda para o `UART_RX` da placa. A FPGA trata o byte como um aperto do botão físico, então continua decidindo tudo (gabarito, sensor e FSM). | `py -3 servidor.py COM3 --controle usb` |
| **3** USB só no PC | Sem placa: o jogo roda em simulação e o joystick faz o papel do teclado. | `py -3 servidor.py --mock --controle usb` |

Na opção 2, se a porta COM não abrir, o servidor cai sozinho em simulação e o joystick continua funcionando, como na opção 3.

### Qual opção usar?

- **Opção 2 (USB via FPGA)**: a escolha para a apresentação se o controle impresso falhar. O caminho é `joystick → PC → CP2102 → UART_RX → FPGA`. A FPGA continua sendo o cérebro, e o sensor HC-SR04 mede a distância de verdade. Exige a placa regravada com a versão desta branch e o fio TXD → PIN_T15.
- **Opção 3 (USB só no PC)**: último recurso, se a placa ou a serial também der problema. O jogo roda inteiro no PC (`joystick → navegador → simulação`). A distância do sensor vem do painel de debug (tecla `D`), não do HC-SR04.

### Fiação extra da opção 2

Além do RXD→`UART_TX` (PIN_T18) e do GND, ligue o **TXD do CP2102 no `UART_RX` (PIN_T15)**. É o mesmo CP2102 e a mesma porta COM. O pino tem pull-up interno, então sem o fio o controle impresso funciona normalmente. Os dois podem até ser usados juntos.

Antes, compile no Quartus e grave a placa de novo (módulos `rx_serial_8N1.v` e `controle_serial.v`).

### Botões

| Joystick | Botão da placa | Byte serial |
|---|---|---|
| Y / X / B / A | alternativas 1 / 2 / 3 / 4 (`botoes[0..3]`) | `1` `2` `3` `4` |
| Select | botão de sistema (avança no logo, troca o modo, interrompe a partida) | `S` |
| Start | botão iniciar (insere o cartucho) | `I` |
| L + R juntos | reset (KEY0) | `R` |
| D-pad ← → | troca o modo na tela de cartuchos (o mesmo que Select) | `S` |

Na FPGA, cada byte segura a linha do botão em nível baixo por cerca de 60 ms (mais que os 20 ms do debouncer), então a placa vê um aperto normal.

### Calibração (tecla `G`)

Controles genéricos nem sempre numeram os botões na mesma ordem. Com o jogo aberto, aperte **`G`**:

- o painel mostra o nome do controle e o índice de cada botão apertado;
- **`C`** pede, em ordem, cada botão (alternativas 1–4, Select, Start, L, R) e salva o mapa neste navegador;
- **`X`** volta ao mapa padrão e **`G`** fecha o painel.

O Chrome só detecta o controle **depois do primeiro botão apertado** com a aba em foco. Até isso acontecer, aparece o aviso "Aperte qualquer botão do controle USB".

---

## Partidas e dashboard

- Cada partida vira um arquivo em `dados/partidas/AAAA-MM-DD_HH-MM-SS.json`, salvo ao fim do jogo (`F`) ou quando ela é interrompida (`R`, ou troca de modo no meio). Essa pasta não vai para o git.
- O dashboard lista as partidas, mostra gráficos da partida escolhida e a evolução por sessão, e exporta CSV (abre direto no Excel em português).
- Se ainda não houver partidas, ele mostra as 3 de exemplo de `dados/exemplo/`.
- No fim da partida, a tela mostra um QR Code. No celular (mesma rede Wi-Fi) ele abre o dashboard só com a última partida; o botão **Compartilhar PDF** gera o PDF e abre a lista de apps/contatos (WhatsApp etc.). Não há número de WhatsApp fixo: quem compartilha escolhe o contato.
  - O compartilhamento de arquivo exige HTTPS. O servidor gera um certificado autoassinado em `certs/` (porta 8443, precisa de `pip install cryptography`); na 1ª vez o celular mostra um aviso de segurança, é só aceitar.
  - No WSL2 o IP detectado costuma ser interno: passe o IP do Windows com `--host-relatorio 192.168.x.x`.
- Para gerar partidas falsas e ver o dashboard sem jogar:
  ```bash
  python3 simular_partidas.py --n 5        # WSL
  py -3 simular_partidas.py --n 5          # Windows
  ```
- Para salvar em outra pasta: `servidor.py --mock --dados minha_pasta`.

---

## Capturas de tela para o relatório

Abra o jogo direto numa tela, sem precisar jogar:

```
http://localhost:8000/web/index.html?demo=titulo
http://localhost:8000/web/index.html?demo=modo
http://localhost:8000/web/index.html?demo=video
http://localhost:8000/web/index.html?demo=pergunta
http://localhost:8000/web/index.html?demo=acerto
http://localhost:8000/web/index.html?demo=erro
http://localhost:8000/web/index.html?demo=fim
http://localhost:8000/web/dashboard.html?aba=progresso
```

---

## Testes

Da raiz do repositório (`labdig2`):

```bash
python3 -m unittest discover -s sem5/testes -v
```

---

## Problemas comuns

| Sintoma | O que fazer |
|---|---|
| Página não abre | O servidor está rodando? O terminal deve mostrar "SERVIDOR LITERALMENTE 2.0 ONLINE". |
| `Address already in use` / porta ocupada | Já existe um servidor aberto (talvez no outro sistema, WSL ou Windows). Feche-o. |
| Selo "OFFLINE · LOCAL" no jogo | A página foi aberta como arquivo, sem servidor. Abra pelo endereço `localhost:8000`. |
| Vídeo do Detetive Vocal sem som | O navegador bloqueia som automático até o primeiro clique ou tecla na página. |
| FPGA não responde | Confira a porta COM, o GND em comum e se o Tera Term está fechado. Veja também `TESTE_SERIAL.md`. |
| Botão iniciar (ou sistema) do controle impresso não faz nada | Olhe o **LEDR5** (iniciar) e o **LEDR4** (sistema): eles acendem enquanto o botão está apertado. Se **nunca acendem**, o fio não está no pino que o projeto espera: use o [localizador de pinos](#localizador-de-pinos-diagnostico_gpio). Se acendem e o jogo não reage, lembre que o iniciar só funciona na **tela escura** ("insira o cartucho"), logo depois do reset. |
| Mudanças no código não aparecem | Recarregue com `Ctrl+F5`. |

### Localizador de pinos (`diagnostico_gpio`)

Projeto separado que mostra nos displays **em qual pino do header** cada botão está ligado. Abra `quartus/diagnostico_gpio.qpf` no Quartus, compile, grave e aperte um botão por vez:

| Display | Mostra |
|---|---|
| HEX1 HEX0 | sinal `GPIO_1_Dnn` em 0 (ex.: `25`) |
| HEX5 HEX4 | **pino físico** do JP2 (1 a 40) |
| HEX3 HEX2 | sinal `GPIO_0_Dnn` em 0 (fio no header errado) |

Se vários pinos estiverem em 0, aparece o de maior número e o LEDR1 (ou o LEDR3) acende. O echo do HC-SR04 deixa o `03` aparecendo quando nada está apertado.

O que o `literalmente_circuito` espera:

| Botão | Sinal | Pino do JP2 | Pino da FPGA |
|---|---|---|---|
| iniciar | GPIO_1_D5 | 6 | PIN_B13 |
| sistema | GPIO_1_D7 | 8 | PIN_D13 |
| alternativas 1–4 | GPIO_1_D29 / D31 / D33 / D35 | 34 / 36 / 38 / 40 | PIN_F12 / G15 / G12 / K16 |

> ⚠️ Os pinos **PIN_E16** (GPIO_1_D25, pino 28) e **PIN_F15** (GPIO_1_D27, pino 32) estão **queimados** nesta DE0-CV. Por isso o iniciar e o sistema foram movidos para o PIN_B13 e o PIN_D13. Não use o 28 e o 32 para nada.

Se o display mostrar outro número para o iniciar ou o sistema, mude o fio ou troque o `PIN_` correspondente no `literalmente_circuito.qsf` (tabela de pinos em `DE0-CV-pintable.pdf`, na raiz do repositório). Atenção: `GPIO_1_D5` **não** é o pino 5 do conector.
