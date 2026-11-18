# LiteralMente 2.0 — Semana 4: como rodar

O software é um único programa Python (`servidor.py`). Ele serve o jogo e o dashboard no navegador e, quando há placa, lê a FPGA pela serial. Não precisa de internet.

| Endereço | O que é |
|---|---|
| http://localhost:8000/web/index.html | Jogo |
| http://localhost:8000/web/dashboard.html | Diário de Aventura (dashboard das partidas) |

Há dois jeitos de rodar:

- **Simulação** (`--mock`): sem placa. Você joga pelo teclado ou mouse. Bom para testar em casa.
- **FPGA**: com a DE0-CV ligada pelo conversor CP2102. É o modo da bancada.

---

## Requisitos

- **Python 3.10 ou mais novo** (`python3 --version` no WSL, `py -3 --version` no Windows).
- **pyserial**, só para o modo FPGA. Sem ele, o servidor abre direto em simulação.
- Um navegador (Chrome, Edge ou Firefox).

---

## Windows (recomendado na bancada)

### 1. Instalar a dependência (uma vez)

Abra o terminal (PowerShell ou Prompt) dentro da pasta `sem4` e rode:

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
3. Dê dois cliques em **`INICIAR_FPGA_WINDOWS.bat`** e digite a porta (ex.: `COM3`).

Ou, pelo terminal:

```bat
py -3 servidor.py COM3
```

Se a porta não abrir, o servidor avisa e entra sozinho em simulação. Confira a porta e se nenhum outro programa (Tera Term, monitor serial) está usando ela.

### 3. Dashboard

Dê dois cliques em **`ABRIR_DASHBOARD_WINDOWS.bat`**. Se o servidor já estiver rodando, ele só abre a página; se não, sobe o servidor em simulação antes.

---

## WSL (Ubuntu)

### 1. Instalar a dependência (uma vez)

```bash
cd ~/labdig2/sem4
python3 -m pip install -r requirements.txt
```

### 2a. Rodar em simulação (sem placa)

```bash
cd ~/labdig2/sem4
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

## Partidas e dashboard

- Cada partida vira um arquivo em `dados/partidas/AAAA-MM-DD_HH-MM-SS.json`, salvo ao fim do jogo (`F`) ou quando ela é interrompida (`R`, ou troca de modo no meio). Essa pasta não vai para o git.
- O dashboard lista as partidas, mostra gráficos da partida escolhida e a evolução por sessão, e exporta CSV (abre direto no Excel em português).
- Se ainda não houver partidas, ele mostra as 3 de exemplo de `dados/exemplo/`.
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

## Relatório no celular (QR Code + MQTT)

Ao fim da partida, a tela final mostra um QR Code. Quem escanear abre o relatório no celular e pode salvá-lo em PDF. O servidor publica o relatório no Mosquitto (tópico `literalmente/relatorios/<id>`, com *retain*) e a página `web/relatorio.html` o lê por MQTT sobre WebSocket; se o broker falhar, ela usa `/api/partidas/<id>`.

1. Instale o Mosquitto (Windows: instalador do mosquitto.org; Linux: `sudo apt install mosquitto`) e `pip install -r requirements.txt`.
2. Suba o broker: `INICIAR_MOSQUITTO_WINDOWS.bat` (ou `mosquitto -c mosquitto/mosquitto.conf -v`).
3. Suba o servidor normalmente. O PC e o celular precisam estar no **mesmo Wi-Fi**; libere as portas 8000 e 9001 no firewall.
4. Se o IP detectado estiver errado (ex.: WSL2), use `python servidor.py --mock --ip-publico <IP do PC>`.

Flags: `--mqtt-host`, `--ip-publico`, `--sem-mqtt`. O envio por WhatsApp segue disponível, mas desligado por padrão (`--wpp`).

---

## Testes

Da raiz do repositório (`labdig2`):

```bash
python3 -m unittest discover -s sem4/testes -v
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
| Mudanças no código não aparecem | Recarregue com `Ctrl+F5`. |
