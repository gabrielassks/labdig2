#!/usr/bin/env python3
"""
servidor.py - Servidor HTTP + WebSocket (Stdlib Puro, Zero Dependencias Externas)
Projeto LiteralMente 2.0 - Semana 2 (Sensor HC-SR04 + Pontuacao Ponderada por Confianca)

Recursos:
1. Servidor HTTP integrado na porta 8000 (serve a interface web/ e os videos em assets/)
   -> Acesse: http://localhost:8000/web/index.html
2. Servidor WebSocket RFC 6455 integrado na porta 8765 (sem precisar de pip install websockets!)
3. Leitura Serial Inteligente (115200 baud, 8N1):
   - Separa eventos de 1 caractere ('S', '1', '0', 'P', 'F', 'R') do pacote 'Dxxx\\n' do sensor HC-SR04.
   - Evita que os digitos '0' e '1' dentro de 'D015' sejam interpretados como Erro ou Acerto!
   - Calcula o peso de confianca (RF2 - Figura 10: <30cm -> 2.0x, <60cm -> 1.5x, >=60cm -> 1.0x)
     e a pontuacao ponderada da rodada (10 * peso no acerto, 0 no erro).
4. Modo Mock/Simulador automatico caso a porta serial fisica nao esteja disponivel (ou passando --mock),
   e aceita comandos vindos do painel de simulacao do navegador via WebSocket!
"""

import asyncio
import base64
import hashlib
import json
import os
import posixpath
import struct
import sys
import urllib.parse

try:
    import serial
except ImportError:
    serial = None

PORTA_HTTP = 8000
PORTA_WS = 8765
BAUD_RATE = 115200

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..") if os.path.basename(os.path.dirname(os.path.abspath(__file__))) == "python" else os.path.dirname(os.path.abspath(__file__)))

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".mp4": "video/mp4",
    ".ico": "image/x-icon",
}

clientes_ws = set()
fpga_global = None


# =====================================================================
# Implementacao WebSocket RFC 6455 (Zero Dependencias Externas)
# =====================================================================
def criar_frame_ws_texto(texto: str) -> bytes:
    payload = texto.encode("utf-8")
    tamanho = len(payload)
    header = bytearray([0x81])  # FIN=1, Opcode=1 (Text)
    if tamanho < 126:
        header.append(tamanho)
    elif tamanho < 65536:
        header.append(126)
        header.extend(struct.pack("!H", tamanho))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", tamanho))
    return bytes(header) + payload


async def ler_frame_ws(reader: asyncio.StreamReader):
    try:
        cabecalho = await reader.readexactly(2)
    except (asyncio.IncompleteReadError, ConnectionError):
        return None
    opcode = cabecalho[0] & 0x0F
    mascarado = (cabecalho[1] & 0x80) != 0
    tamanho = cabecalho[1] & 0x7F

    if tamanho == 126:
        ext = await reader.readexactly(2)
        tamanho = struct.unpack("!H", ext)[0]
    elif tamanho == 127:
        ext = await reader.readexactly(8)
        tamanho = struct.unpack("!Q", ext)[0]

    mascara = await reader.readexactly(4) if mascarado else b""
    dados = bytearray(await reader.readexactly(tamanho))

    if opcode == 0x8:  # Close frame
        return None
    if mascarado:
        for i in range(tamanho):
            dados[i] ^= mascara[i % 4]
    if opcode == 0x1:  # Text frame
        return dados.decode("utf-8", errors="ignore")
    return ""


async def broadcast_ws(mensagem: str):
    if not clientes_ws:
        return
    frame = criar_frame_ws_texto(mensagem)
    desconectados = []
    for writer in list(clientes_ws):
        try:
            writer.write(frame)
            await writer.drain()
        except Exception:
            desconectados.append(writer)
    for w in desconectados:
        clientes_ws.discard(w)


async def tratar_cliente_ws(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        request_data = await reader.readuntil(b"\r\n\r\n")
    except Exception:
        writer.close()
        return

    headers = {}
    for line in request_data.decode("utf-8", errors="ignore").split("\r\n")[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()

    ws_key = headers.get("sec-websocket-key")
    if not ws_key:
        writer.close()
        return

    magic = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
    accept_key = base64.b64encode(hashlib.sha1((ws_key + magic).encode("utf-8")).digest()).decode("utf-8")

    handshake = (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept_key}\r\n\r\n"
    )
    writer.write(handshake.encode("utf-8"))
    await writer.drain()

    clientes_ws.add(writer)
    # Identifica no navegador se o processo usa um CP2102 real ou o simulador.
    writer.write(criar_frame_ws_texto('MODE:' + ('MOCK' if fpga_global is None else 'REAL')))
    await writer.drain()
    print(f"🌐 Navegador conectado ao WebSocket! (Clientes ativos: {len(clientes_ws)})")

    try:
        while True:
            msg = await ler_frame_ws(reader)
            if msg is None:
                break
            msg = msg.strip()
            if msg and fpga_global is None:
                # Somente em modo MOCK: nunca confundir cliques com a FPGA real.
                print(f"🧪 [Mock/Front -> Servidor] Pacote simulado: {msg}")
                await processar_fluxo_caracteres(msg + "\n")
    except Exception:
        pass
    finally:
        clientes_ws.discard(writer)
        writer.close()
        print("🔌 Navegador desconectado do WebSocket.")


# =====================================================================
# Maquina de Estados para Decodificacao dos Pacotes da FPGA e Calculo RF2
# =====================================================================
estado_dist = False
buffer_dist = ""
ultimo_veredito = None  # '1' (ACERTO) ou '0' (ERRO) aguardando o pacote Dxxx da rodada
pontuacao_total = 0
rodada_atual = 1


def calcular_peso_confianca(distancia_filtrada: int | None) -> tuple[float, str]:
    """
    Classifica a distancia espacial em niveis de confianca conforme Figura 10 (Semana 2 - RF2):
    - distancia < 30 cm  -> peso 2.0 (Alta confianca)
    - distancia < 60 cm  -> peso 1.5 (Media confianca)
    - distancia >= 60 cm -> peso 1.0 (Baixa confianca)
    """
    if distancia_filtrada is None or distancia_filtrada >= 999:
        return 1.0, "Baixa confiança (Timeout/Sem eco)"
    if distancia_filtrada < 30:
        return 2.0, "Alta confiança (< 30 cm)"
    elif distancia_filtrada < 60:
        return 1.5, "Média confiança (30-59 cm)"
    else:
        return 1.0, "Baixa confiança (>= 60 cm)"


async def finalizar_pacote_distancia(codigo_3dig: str):
    """
    Processa o pacote Dxxx completo, calcula o peso de confianca e os pontos ponderados
    se estiver associado a uma jogada ('1' ou '0'), e transmite via WebSocket.
    """
    global ultimo_veredito, pontuacao_total

    pacote_d = f"D{codigo_3dig}"
    eh_valido = codigo_3dig.isdigit() and codigo_3dig != "999"
    dist_cm = int(codigo_3dig) if eh_valido else None
    dist_str = f"{dist_cm} cm" if dist_cm is not None else "Timeout (999)"

    peso, nivel_confianca = calcular_peso_confianca(dist_cm)

    if ultimo_veredito in ("1", "0"):
        acertou = ultimo_veredito == "1"
        pontos_rodada = int(10 * peso) if acertou else 0
        pontuacao_total += pontos_rodada
        res_str = "ACERTO" if acertou else "ERRO"
        print(
            f"📏 [Sensor HC-SR04 + RF2] Rodada {rodada_atual}: {pacote_d} ({dist_str}) | "
            f"{nivel_confianca} (peso {peso:.1f}x) | Resultado: {res_str} -> +{pontos_rodada} pts (Total: {pontuacao_total} pts)"
        )
        ultimo_veredito = None
    else:
        print(
            f"📏 [Sensor HC-SR04] Leitura avulsa: {pacote_d} -> {dist_str} | "
            f"{nivel_confianca} (peso {peso:.1f}x)"
        )

    await broadcast_ws(pacote_d)


async def processar_fluxo_caracteres(texto: str):
    """
    Processa os caracteres vindos da FPGA (ex: 'S', '1D025\\n', '0D015\\n', 'P', 'F', 'R').
    Garante que 'D025' seja agrupado e enviado como um unico comando 'D025' ao navegador,
    sem disparar '0' (Erro) ou '1' (Acerto) por engano!
    """
    global estado_dist, buffer_dist, ultimo_veredito, pontuacao_total, rodada_atual

    for ch in texto:
        if estado_dist:
            if ch in ("\n", "\r", "#"):
                if len(buffer_dist) > 0:
                    await finalizar_pacote_distancia(buffer_dist.zfill(3))
                estado_dist = False
                buffer_dist = ""
            else:
                buffer_dist += ch
                if len(buffer_dist) == 3:
                    await finalizar_pacote_distancia(buffer_dist)
                    estado_dist = False
                    buffer_dist = ""
            continue

        if ch in ("\n", "\r", " ", "\t"):
            continue

        if ch == "D":
            estado_dist = True
            buffer_dist = ""
        elif ch in ("M", "V", "S", "1", "0", "P", "F", "R"):
            if ch in ("M", "V", "S", "R"):
                rodada_atual = 1
                pontuacao_total = 0
                ultimo_veredito = None
            elif ch in ("1", "0"):
                ultimo_veredito = ch
            elif ch == "P":
                rodada_atual = min(rodada_atual + 1, 7)

            nomes = {
                "M": "SELEÇÃO DE MODO (Modo Decifrador de Indiretas selecionado)",
                "V": "SELEÇÃO DE MODO (Modo Detetive Vocal selecionado)",
                "S": "START (Início da Partida)",
                "1": "ACERTO (Resposta Correta)",
                "0": "ERRO (Resposta Incorreta)",
                "P": f"PRÓXIMA RODADA (Rodada {rodada_atual}/7)",
                "F": f"FIM DE JOGO (Pontuação Final: {pontuacao_total} pts)",
                "R": "RESET GLOBAL",
            }
            print(f"🎮 [Evento Jogo] FPGA enviou: '{ch}' -> {nomes.get(ch, ch)}")
            await broadcast_ws(ch)


# =====================================================================
# Leitura da Porta Serial da FPGA
# =====================================================================
async def loop_leitura_serial(fpga):
    if fpga is None:
        print("🧪 Rodando em MODO MOCK/SIMULAÇÃO (Use o painel lateral na página web ou o teclado!)")
        while True:
            await asyncio.sleep(1.0)
        return

    while True:
        try:
            if fpga.in_waiting > 0:
                raw = fpga.read(fpga.in_waiting)
                # UART 8N1; os eventos e digitos usam somente ASCII de 7 bits.
                texto = "".join(chr(b & 0x7F) for b in raw)
                await processar_fluxo_caracteres(texto)
        except Exception as e:
            print(f"⚠️ Erro na leitura serial: {e}")
            await asyncio.sleep(1.0)
        await asyncio.sleep(0.01)


# =====================================================================
# Servidor HTTP Integrado (Suporta Videos MP4 com HTTP Range Requests)
# =====================================================================
async def tratar_cliente_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        req_line = await reader.readline()
        if not req_line:
            writer.close()
            return
        partes = req_line.decode("utf-8", errors="ignore").strip().split()
        if len(partes) < 2:
            writer.close()
            return
        metodo, url_path = partes[0], partes[1]

        headers = {}
        while True:
            h_line = await reader.readline()
            if not h_line or h_line in (b"\r\n", b"\n"):
                break
            h_str = h_line.decode("utf-8", errors="ignore").strip()
            if ":" in h_str:
                k, v = h_str.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        parsed_path = urllib.parse.unquote(url_path.split("?", 1)[0])
        if parsed_path in ("/", "/index.html"):
            parsed_path = "/web/index.html"

        rel_path = posixpath.normpath(parsed_path.lstrip("/"))
        if rel_path.startswith(".."):
            writer.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            await writer.drain()
            writer.close()
            return

        full_path = os.path.join(ROOT_DIR, rel_path)
        if not os.path.isfile(full_path):
            writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\n\r\nNot Found")
            await writer.drain()
            writer.close()
            return

        ext = os.path.splitext(full_path)[1].lower()
        ctype = MIME_TYPES.get(ext, "application/octet-stream")
        file_size = os.path.getsize(full_path)

        range_header = headers.get("range")
        if range_header and range_header.startswith("bytes="):
            r_parts = range_header.replace("bytes=", "").split("-")
            start = int(r_parts[0]) if r_parts[0] else 0
            end = int(r_parts[1]) if len(r_parts) > 1 and r_parts[1] else file_size - 1
            end = min(end, file_size - 1)
            length = end - start + 1

            resp_headers = (
                "HTTP/1.1 206 Partial Content\r\n"
                f"Content-Type: {ctype}\r\n"
                f"Content-Range: bytes {start}-{end}/{file_size}\r\n"
                f"Content-Length: {length}\r\n"
                "Accept-Ranges: bytes\r\n"
                "Cache-Control: no-cache\r\n\r\n"
            )
            writer.write(resp_headers.encode("utf-8"))
            with open(full_path, "rb") as f:
                f.seek(start)
                writer.write(f.read(length))
            await writer.drain()
        else:
            resp_headers = (
                "HTTP/1.1 200 OK\r\n"
                f"Content-Type: {ctype}\r\n"
                f"Content-Length: {file_size}\r\n"
                "Accept-Ranges: bytes\r\n"
                "Cache-Control: no-cache\r\n\r\n"
            )
            writer.write(resp_headers.encode("utf-8"))
            if metodo != "HEAD":
                with open(full_path, "rb") as f:
                    writer.write(f.read())
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def main():
    modo_mock = "--mock" in sys.argv or "--sim" in sys.argv
    args_porta = [a for a in sys.argv[1:] if not a.startswith("-")]
    porta_serial = args_porta[0] if args_porta else "/dev/ttyUSB0"

    global fpga_global
    fpga = None
    if not modo_mock and serial is not None:
        try:
            fpga = serial.Serial(porta_serial, BAUD_RATE, bytesize=serial.EIGHTBITS,
                                 parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                                 timeout=0.05)
            print(f"✅ Conectado à FPGA na porta {porta_serial} ({BAUD_RATE} baud)")
        except Exception as e:
            print(f"⚠️  Porta serial '{porta_serial}' não encontrada ({e}).")
            print("👉 Iniciando automaticamente em MODO MOCK/SIMULAÇÃO para testes no PC!")

    fpga_global = fpga
    server_http = await asyncio.start_server(tratar_cliente_http, "0.0.0.0", PORTA_HTTP)
    server_ws = await asyncio.start_server(tratar_cliente_ws, "0.0.0.0", PORTA_WS)

    print("=======================================================================")
    print(" 🚀 SERVIDOR LITERALMENTE 2.0 ONLINE (SEMANA 2 - HC-SR04 + PONTUAÇÃO) ")
    print("=======================================================================")
    print(f" 🌐 Abra no seu navegador: http://localhost:{PORTA_HTTP}/web/index.html")
    print(f" 🔌 WebSocket escutando em: ws://localhost:{PORTA_WS}")
    print("=======================================================================")

    await asyncio.gather(
        server_http.serve_forever(),
        server_ws.serve_forever(),
        loop_leitura_serial(fpga),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Servidor encerrado.")
