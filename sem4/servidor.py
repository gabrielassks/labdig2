#!/usr/bin/env python3
"""
servidor.py - Servidor HTTP + WebSocket (Stdlib Puro, Zero Dependencias Externas)
Projeto LiteralMente 2.0 - Semana 3 (Selecao de Modos + Registro de Partidas + Dashboard)

Recursos:
1. Servidor HTTP integrado na porta 8000 (serve a interface web/ e os videos em assets/)
   -> Jogo:      http://localhost:8000/web/index.html
   -> Dashboard: http://localhost:8000/web/dashboard.html
2. Servidor WebSocket RFC 6455 integrado na porta 8765 (sem precisar de pip install websockets!)
3. Leitura Serial Inteligente (115200 baud, 8N1):
   - Separa eventos de 1 caractere ('R', 'I', 'M', 'V', 'S', '1', '0', 'P', 'F') do pacote 'Dxxx\\r\\n'
     do sensor HC-SR04.
   - Evita que os digitos '0' e '1' dentro de 'D015' sejam interpretados como Erro ou Acerto!
   - Calcula o peso de confianca (RF2 - Figura 10: <30cm -> 2.0x, <60cm -> 1.5x, >=60cm -> 1.0x)
     e a pontuacao ponderada da rodada (10 * peso no acerto, 0 no erro).
4. Modo Mock/Simulador automatico caso a porta serial fisica nao esteja disponivel (ou passando --mock),
   e aceita comandos vindos do painel de simulacao do navegador via WebSocket!
5. Registro de partidas (RegistroPartidas): cada partida vira um JSON em dados/partidas/
   (ou na pasta passada em --dados <pasta>), lido pelo dashboard via /api/partidas.
6. Relatorio no celular (Semana 4): ao 'F', publica o relatorio por MQTT (Mosquitto, retain) em
   literalmente/relatorios/<id>; o QR da tela final abre web/relatorio.html, que le o topico via
   MQTT/WebSocket (ou /api/partidas/<id> como fallback) e permite salvar em PDF.
   Opcional (desligado por padrao, use --wpp): envio ao WhatsApp do Tutor:
   - Ao receber o caractere de finalizacao ('F') da FPGA, formata um relatorio analitico e amigavel
     das 7 rodadas (acertos, erros, nivel de confianca do sensor HC-SR04 e pontuacao total) usando
     negrito e emojis do WhatsApp.
   - Executa a requisicao HTTP via biblioteca nativa (urllib.request) em thread separada
     (run_in_executor / asyncio.to_thread) com timeout estrito e tratamento robusto de excecoes,
     garantindo que o loop do asyncio, a interface WebSocket e a leitura UART jamais congelem.

Uso:
   python servidor.py COM3              (FPGA real no Windows)
   python servidor.py /dev/ttyUSB0      (FPGA real no Linux)
   python servidor.py --mock            (simulacao, sem placa)
   python servidor.py --mock --dados minha_pasta
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import posixpath
import re
import socket
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

try:
    import serial
except ImportError:
    serial = None

try:
    import paho.mqtt.client as mqtt
except ImportError:
    mqtt = None

PORTA_HTTP = 8000
PORTA_WS = 8765
BAUD_RATE = 115200

# Configuracoes do Relatorio WhatsApp + QR Code (zero Docker / zero chave obrigatoria por padrao)
WPP_HABILITADO = os.environ.get("WPP_HABILITADO", "0").strip().lower() not in ("0", "false", "no")
WPP_API_URL = os.environ.get("WPP_API_URL", "https://api.qrserver.com/v1/create-qr-code/")
WPP_TUTOR_PHONE = os.environ.get("WPP_TUTOR_PHONE", "5511981664304")  # Ex.: 5511981664304 (55=BR, 11=DDD, 981664304=numero)
WPP_API_KEY = os.environ.get("WPP_API_KEY", "")
WPP_TIMEOUT_S = float(os.environ.get("WPP_TIMEOUT_S", "5.0"))
tarefas_wpp_pendentes = set()

# Relatorio no celular via QR Code + MQTT (Mosquitto). O QR abre web/relatorio.html no celular,
# que assina o topico do relatorio por MQTT sobre WebSocket (porta 9001 do broker).
MQTT_HABILITADO = os.environ.get("MQTT_HABILITADO", "1").strip().lower() not in ("0", "false", "no")
MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORTA = int(os.environ.get("MQTT_PORTA", "1883"))
MQTT_PORTA_WS = int(os.environ.get("MQTT_PORTA_WS", "9001"))
MQTT_TOPICO_BASE = os.environ.get("MQTT_TOPICO_BASE", "literalmente/relatorios")
MQTT_TIMEOUT_S = float(os.environ.get("MQTT_TIMEOUT_S", "5.0"))
RELATORIO_HOST = os.environ.get("RELATORIO_HOST", "")  # IP/host que vai no QR; vazio = detecta o IP da LAN
tarefas_mqtt_pendentes = set()
ultima_tarefa_mqtt = None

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
    ".json": "application/json; charset=utf-8",
    ".ttf": "font/ttf",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
}

clientes_ws = set()
fpga_global = None

PASTA_DADOS = os.path.join(ROOT_DIR, "dados", "partidas")
PASTA_EXEMPLO = os.path.join(ROOT_DIR, "dados", "exemplo")
registro = None  # RegistroPartidas, criado em main() (ou pelos testes)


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
ultima_tarefa_wpp = None


def reiniciar_decodificador():
    """Volta a maquina de decodificacao ao estado inicial (usado nos testes)."""
    global estado_dist, buffer_dist, ultimo_veredito, pontuacao_total, rodada_atual, ultima_tarefa_wpp
    estado_dist, buffer_dist, ultimo_veredito = False, "", None
    pontuacao_total, rodada_atual = 0, 1
    ultima_tarefa_wpp = None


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


# Niveis da Barra de Pontuacao (mesmos limiares das marcas da barra no front-end: 35/70/105 de 140 XP)
PONTUACAO_MAXIMA = 140  # 7 fases * 20 XP (peso 2.0x)
NIVEIS = [
    (105, 4, "Mestre da Prosódia"),
    (70, 3, "Comunicador Confiante"),
    (35, 2, "Observador Atento"),
    (0, 1, "Explorador Iniciante"),
]


def obter_nivel(pontos: int) -> tuple[int, str]:
    for limiar, nivel, titulo in NIVEIS:
        if pontos >= limiar:
            return nivel, titulo
    return 1, "Explorador Iniciante"


# =====================================================================
# Registro de Partidas (persistencia em JSON para o dashboard)
# =====================================================================
# O tempo de resposta e medido do 'S'/'P' ate o '1'/'0'. A interface leva
# ATRASO_TRANSICAO_MS para trocar de tela; esse valor e descontado.
ATRASO_TRANSICAO_MS = 300
ID_PARTIDA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(-\d+)?$")


class RegistroPartidas:
    """
    Recebe os mesmos eventos que a FPGA envia (M, V, S, 1, 0, Dxxx, P, F, R) e monta o
    historico da partida. Ao receber 'F' grava a partida como 'completa'; ao receber 'R'
    (ou M/V/S no meio de uma partida) grava como 'interrompida', se houver ao menos 1 rodada.
    """

    def __init__(self, pasta: str, origem: str = "fpga", relogio=time.monotonic, agora=None):
        self.pasta = pasta
        self.origem = origem
        self.relogio = relogio
        self.agora = agora or (lambda: datetime.now().astimezone())
        self.modo = "FOTO"
        self.partida = None
        self._t0 = 0.0
        self._t_fase = 0.0
        self._aguardando_dist = False
        self.ultimo_arquivo = None

    # ---------------- utilitarios ----------------
    def _ms(self) -> int:
        return int(round((self.relogio() - self._t0) * 1000))

    def _log(self, ev: str):
        if self.partida is not None:
            self.partida["eventos"].append({"t_ms": self._ms(), "ev": ev})

    def _fase_atual(self) -> int:
        return self.partida["_fase"] if self.partida else 0

    def _fechar_rodada_pendente(self):
        """Rodada sem pacote Dxxx (nao deveria ocorrer): tratada como timeout (peso 1.0)."""
        if self._aguardando_dist and self.partida and self.partida["rodadas"]:
            r = self.partida["rodadas"][-1]
            r.update({"distancia_cm": None, "timeout": True, "peso": 1.0,
                      "pontos": 10 if r["acertou"] else 0})
        self._aguardando_dist = False

    # ---------------- eventos ----------------
    def evento(self, ch: str):
        """Processa um evento de 1 caractere. Retorna o caminho do JSON salvo (ou None)."""
        salvo = None
        if ch in ("M", "V"):
            if self.partida is not None:
                salvo = self._salvar("interrompida")
            self.modo = "VIDEO" if ch == "V" else "FOTO"
        elif ch == "S":
            if self.partida is not None:
                salvo = self._salvar("interrompida")
            self._t0 = self.relogio()
            self._t_fase = self._t0
            self._aguardando_dist = False
            self.partida = {
                "id": None,
                "origem": self.origem,
                "modo": self.modo,
                "status": "em_andamento",
                "inicio": self.agora().isoformat(timespec="seconds"),
                "fim": None,
                "apelido": "",
                "notas": "",
                "rodadas": [],
                "eventos": [],
                "_fase": 1,
            }
            self._log("S")
        elif self.partida is None:
            return None
        elif ch in ("1", "0"):
            self._fechar_rodada_pendente()
            self._log(ch)
            bruto = int(round((self.relogio() - self._t_fase) * 1000))
            rodada = {
                "fase": self._fase_atual(),
                "acertou": ch == "1",
                "distancia_cm": None,
                "timeout": None,
                "peso": None,
                "pontos": None,
                "tempo_resposta_ms": max(0, bruto - ATRASO_TRANSICAO_MS),
            }
            rodadas = self.partida["rodadas"]
            if rodadas and rodadas[-1]["fase"] == rodada["fase"]:
                rodadas[-1] = rodada
            else:
                rodadas.append(rodada)
            self._aguardando_dist = True
        elif ch == "P":
            self._fechar_rodada_pendente()
            self._log("P")
            self.partida["_fase"] = min(self.partida["_fase"] + 1, 7)
            self._t_fase = self.relogio()
        elif ch == "F":
            self._fechar_rodada_pendente()
            self._log("F")
            salvo = self._salvar("completa")
        elif ch in ("R", "I"):
            self._log(ch)
            salvo = self._salvar("interrompida")
            self.modo = "FOTO"
        return salvo

    def distancia(self, codigo_3dig: str):
        """Pacote Dxxx. So e associado a rodada quando chega logo apos o veredito."""
        if self.partida is None:
            return
        self._log("D" + codigo_3dig)
        if not self._aguardando_dist or not self.partida["rodadas"]:
            return
        valido = codigo_3dig.isdigit() and codigo_3dig != "999"
        dist = int(codigo_3dig) if valido else None
        peso, _ = calcular_peso_confianca(dist)
        r = self.partida["rodadas"][-1]
        r.update({
            "distancia_cm": dist,
            "timeout": dist is None,
            "peso": peso,
            "pontos": int(10 * peso) if r["acertou"] else 0,
        })
        self._aguardando_dist = False

    # ---------------- estado / persistencia ----------------
    def estado(self) -> dict:
        if self.partida is None:
            return {"ativa": False, "modo": self.modo, "origem": self.origem}
        rodadas = self.partida["rodadas"]
        return {
            "ativa": True,
            "modo": self.partida["modo"],
            "origem": self.origem,
            "fase": self._fase_atual(),
            "pontos": sum(r["pontos"] or 0 for r in rodadas),
            "acertos": sum(1 for r in rodadas if r["acertou"]),
            "inicio": self.partida["inicio"],
        }

    @staticmethod
    def calcular_resumo(rodadas: list) -> dict:
        pontos = sum(r.get("pontos") or 0 for r in rodadas)
        nivel, titulo = obter_nivel(pontos)
        dists = [r["distancia_cm"] for r in rodadas if r.get("distancia_cm") is not None]
        tempos = [r["tempo_resposta_ms"] for r in rodadas if r.get("tempo_resposta_ms") is not None]
        return {
            "pontos": pontos,
            "maximo": PONTUACAO_MAXIMA,
            "acertos": sum(1 for r in rodadas if r.get("acertou")),
            "fases": len(rodadas),
            "nivel": nivel,
            "titulo": titulo,
            "distancia_media_cm": round(sum(dists) / len(dists), 1) if dists else None,
            "tempo_medio_ms": int(round(sum(tempos) / len(tempos))) if tempos else None,
        }

    def _salvar(self, status: str):
        p = self.partida
        self.partida = None
        self._aguardando_dist = False
        if p is None or not p["rodadas"]:
            return None  # nada para registrar (ex.: 'R' logo apos 'S')
        p.pop("_fase", None)
        p["status"] = status
        p["fim"] = self.agora().isoformat(timespec="seconds")
        p["resumo"] = self.calcular_resumo(p["rodadas"])

        os.makedirs(self.pasta, exist_ok=True)
        base = datetime.fromisoformat(p["inicio"]).strftime("%Y-%m-%d_%H-%M-%S")
        pid, n = base, 1
        while os.path.exists(os.path.join(self.pasta, pid + ".json")):
            n += 1
            pid = f"{base}-{n}"
        p["id"] = pid
        # Ordem de campos legivel no arquivo
        ordem = ["id", "origem", "modo", "status", "inicio", "fim", "apelido", "notas",
                 "rodadas", "resumo", "eventos"]
        dados = {k: p[k] for k in ordem if k in p}
        caminho = os.path.join(self.pasta, pid + ".json")
        salvar_json(caminho, dados)
        self.ultimo_arquivo = caminho
        print(f"💾 [Registro] Partida {pid} ({status}) salva: {dados['resumo']['pontos']} XP, "
              f"{dados['resumo']['acertos']}/{dados['resumo']['fases']} acertos")
        return caminho


def salvar_json(caminho: str, dados: dict):
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


# =====================================================================
# Envio Assincrono de Relatorio de Desempenho para o WhatsApp do Tutor
# =====================================================================
def analise_para_tutor(taxa_acerto: int, qtd_alta: int, qtd_baixa: int) -> str:
    """Texto de analise para o tutor, compartilhado pelo relatorio WhatsApp e pelo MQTT."""
    if taxa_acerto >= 70 and qtd_alta >= qtd_baixa:
        return (
            "Excelente engajamento! O jogador manteve proximidade e segurança ao responder, "
            "demonstrando ótima compreensão das expressões figuradas e prosódia."
        )
    if taxa_acerto >= 50:
        return (
            "Bom desempenho! O jogador compreendeu boa parte das situações sociais. "
            "Vale revisar juntos as rodadas com erro ou menor confiança espacial."
        )
    return (
        "Partida importante para aprendizado! Recomendamos conversar de forma acolhedora "
        "sobre as pistas visuais/vocais das rodadas para reforçar a segurança na próxima sessão."
    )


def formatar_relatorio_whatsapp(origem_dados: str | dict | list, compacto: bool = False) -> str:
    """
    Formata os dados estruturados do JSON da partida (acertos, erros, nivel de confianca
    baseado no sensor de distancia HC-SR04 e pontuacao total) em uma mensagem analitica
    e amigavel utilizando recursos visuais do WhatsApp (*negrito*, _italico_ e emojis).

    Se compacto=True, gera a versao enxuta otimizada para baixa densidade no QR Code.
    Aceita o caminho (str) de um arquivo .json, o dict carregado ou uma lista de rodadas.
    """
    if isinstance(origem_dados, str):
        with open(origem_dados, encoding="utf-8") as f:
            dados_partida = json.load(f)
    else:
        dados_partida = origem_dados

    if isinstance(dados_partida, dict):
        rodadas = list(dados_partida.get("rodadas") or [])
        modo_cod = dados_partida.get("modo", "FOTO")
        resumo = dados_partida.get("resumo") or RegistroPartidas.calcular_resumo(rodadas)
    else:
        rodadas = list(dados_partida or [])
        modo_cod = "FOTO"
        resumo = RegistroPartidas.calcular_resumo(rodadas)

    pontos = resumo.get("pontos", 0)
    maximo = resumo.get("maximo", PONTUACAO_MAXIMA)
    nivel = resumo.get("nivel")
    titulo = resumo.get("titulo")
    if nivel is None or not titulo:
        nivel, titulo = obter_nivel(pontos)

    acertos = resumo.get("acertos", sum(1 for r in rodadas if r.get("acertou")))
    total_rodadas = resumo.get("fases", len(rodadas))
    erros = total_rodadas - acertos
    dist_media = resumo.get("distancia_media_cm")

    if compacto:
        dist_str = f"{dist_media}cm" if dist_media is not None else "S/eco"
        linhas = [
            f"🎮 *LiteralMente 2.0* 🏆 *{pontos}/{maximo} XP*",
            f"🎖️ *Nv.{nivel}:* {titulo}",
            f"✅ *Acertos:* {acertos} | ❌ *Erros:* {erros} | 📏 *Med:* {dist_str}",
            "*Rodadas (Conf. Sensor):*",
        ]
        for idx, r in enumerate(rodadas, start=1):
            fase = r.get("fase", idx)
            acertou = bool(r.get("acertou"))
            dist_cm = r.get("distancia_cm")
            peso = float(r["peso"]) if r.get("peso") is not None else calcular_peso_confianca(dist_cm)[0]
            pts = r.get("pontos") if r.get("pontos") is not None else (int(10 * peso) if acertou else 0)
            ic = "✅" if acertou else "❌"
            conf = "Alta" if peso >= 2.0 else ("Media" if peso >= 1.5 else "Baixa")
            d_txt = f"{dist_cm}cm" if dist_cm is not None else "S/eco"
            linhas.append(f"*R{fase}:* {ic} {conf} ({d_txt}) +{pts}")
        return "\n".join(linhas)

    taxa_acerto = int(round((acertos / total_rodadas) * 100)) if total_rodadas else 0
    nome_modo = (
        "Detetive Vocal (Vídeos)"
        if str(modo_cod).upper() == "VIDEO"
        else "Decifrador de Indiretas (Fotos)"
    )
    dist_media_str = f"{dist_media} cm" if dist_media is not None else "Sem eco (Timeout)"
    tempo_medio_ms = resumo.get("tempo_medio_ms")
    tempo_medio_str = f"{tempo_medio_ms / 1000:.1f}s" if tempo_medio_ms is not None else "N/D"

    qtd_alta = sum(1 for r in rodadas if (r.get("peso") or 1.0) >= 2.0)
    qtd_media = sum(1 for r in rodadas if (r.get("peso") or 1.0) == 1.5)
    qtd_baixa = len(rodadas) - qtd_alta - qtd_media

    linhas = [
        "🎮 *LiteralMente 2.0 — Relatório da Partida* 🧠✨",
        f"🕹️ *Modo Jogado:* _{nome_modo}_",
        "",
        "📊 *Resumo Geral de Desempenho:*",
        f"🏆 *Pontuação Total:* *{pontos} / {maximo} XP*",
        f"🎖️ *Classificação:* *Nível {nivel} — {titulo}*",
        f"✅ *Acertos:* *{acertos}* | ❌ *Erros:* *{erros}* _(Aproveitamento: {taxa_acerto}%)_",
        f"📏 *Distância Média (Sensor):* *{dist_media_str}*",
        f"⏱️ *Tempo Médio de Resposta:* *{tempo_medio_str}*",
        f"🎯 *Perfil de Confiança:* {qtd_alta} Alta · {qtd_media} Média · {qtd_baixa} Baixa",
        "",
        f"📋 *Detalhamento das {len(rodadas)} Rodadas:*",
    ]

    for idx, r in enumerate(rodadas, start=1):
        fase = r.get("fase", idx)
        acertou = bool(r.get("acertou"))
        dist_cm = r.get("distancia_cm")
        peso = float(r["peso"]) if r.get("peso") is not None else calcular_peso_confianca(dist_cm)[0]
        pts = r.get("pontos") if r.get("pontos") is not None else (int(10 * peso) if acertou else 0)

        icone_res = "✅ *Acerto*" if acertou else "❌ *Erro*"
        dist_info = f"{dist_cm} cm" if dist_cm is not None else "Sem eco"
        if peso >= 2.0:
            icone_conf = "🟢 *Alta confiança*"
        elif peso >= 1.5:
            icone_conf = "🟡 *Média confiança*"
        else:
            icone_conf = "🟠 *Baixa confiança*"

        linhas.append(
            f"• *Rodada {fase}:* {icone_res} | {icone_conf} _({dist_info}, {peso:.1f}x)_ ➡️ *+{pts} XP*"
        )

    if not rodadas:
        linhas.append("• _Nenhuma rodada registrada na partida._")

    analise_tutor = analise_para_tutor(taxa_acerto, qtd_alta, qtd_baixa)

    linhas.extend([
        "",
        "💡 *Análise para o Tutor:*",
        f"_{analise_tutor}_",
    ])
    return "\n".join(linhas)


def formatar_relatorio_whatsapp_qr(origem_dados: str | dict | list) -> str:
    """Atalho para a versao compacta do relatorio otimizada para QR Code."""
    return formatar_relatorio_whatsapp(origem_dados, compacto=True)


def gerar_link_whatsapp(mensagem: str, telefone: str | None = None) -> str:
    """Gera o link oficial wa.me com o numero do tutor e o relatorio formatado."""
    fone = re.sub(r"\D", "", (telefone if telefone is not None else WPP_TUTOR_PHONE))
    texto_codificado = urllib.parse.quote(mensagem, safe="*:()+-/|,")
    return f"https://wa.me/{fone}?text={texto_codificado}"


def gerar_url_qr_whatsapp(wa_url: str, tamanho: int = 360) -> str:
    """Gera a URL HTTP da imagem vetorial (SVG) do QR Code (ECC=L para leitura imediata)."""
    dados_codificados = urllib.parse.quote(wa_url, safe="")
    return f"https://api.qrserver.com/v1/create-qr-code/?format=svg&size={tamanho}x{tamanho}&ecc=L&margin=2&data={dados_codificados}"


def montar_dados_qr_whatsapp(origem_dados: str | dict | list, telefone: str | None = None) -> dict:
    """Monta os textos (completo e compacto) e as URLs wa.me e QR Code sem duplicacao."""
    fone = (telefone if telefone is not None else WPP_TUTOR_PHONE).strip()
    msg_completa = formatar_relatorio_whatsapp(origem_dados, compacto=False)
    msg_qr = formatar_relatorio_whatsapp(origem_dados, compacto=True)
    wa_url = gerar_link_whatsapp(msg_completa, telefone=fone)
    wa_url_qr = gerar_link_whatsapp(msg_qr, telefone=fone)
    return {
        "telefone": fone,
        "texto": msg_completa,
        "texto_qr": msg_qr,
        "wa_url": wa_url,
        "qr_url": gerar_url_qr_whatsapp(wa_url_qr),
    }


def _enviar_http_whatsapp_sync(
    mensagem: str,
    api_url: str | None = None,
    telefone: str | None = None,
    api_key: str | None = None,
    timeout_s: float | None = None,
) -> tuple[int, str]:
    """
    Executa a requisicao HTTP sincrona usando apenas bibliotecas nativas (urllib.request).
    Deve ser invocada dentro de uma thread separada via run_in_executor / asyncio.to_thread
    para nunca bloquear o event loop do asyncio.
    """
    url = (api_url if api_url is not None else WPP_API_URL).strip()
    fone = (telefone if telefone is not None else WPP_TUTOR_PHONE).strip()
    chave = (api_key if api_key is not None else WPP_API_KEY).strip()
    limite = float(timeout_s if timeout_s is not None else WPP_TIMEOUT_S)

    if not url:
        raise ValueError("URL da API do WhatsApp não configurada (WPP_API_URL vazia).")

    url_lower = url.lower()
    if "qrserver.com" in url_lower or "create-qr-code" in url_lower:
        wa_url = gerar_link_whatsapp(mensagem, telefone=fone)
        req = urllib.request.Request(
            gerar_url_qr_whatsapp(wa_url),
            headers={"User-Agent": "LiteralMente-2.0-Backend/1.0"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=limite) as resp:
            status = getattr(resp, "status", None) or resp.getcode() or 200
            raw_bytes = resp.read()
            b64_img = base64.b64encode(raw_bytes).decode("ascii")
            mime = "image/svg+xml" if raw_bytes.lstrip().startswith(b"<") else "image/png"
            return int(status), f"data:{mime};base64,{b64_img}"

    if "callmebot.com" in url_lower:
        params = urllib.parse.urlencode({"phone": fone, "text": mensagem, "apikey": chave})
        separador = "&" if "?" in url else "?"
        req = urllib.request.Request(
            f"{url}{separador}{params}",
            headers={"User-Agent": "LiteralMente-2.0-Backend/1.0"},
            method="GET",
        )
    else:
        if "graph.facebook.com" in url_lower:
            payload_dict = {
                "messaging_product": "whatsapp",
                "to": fone,
                "type": "text",
                "text": {"preview_url": False, "body": mensagem},
            }
        else:
            payload_dict = {
                "number": fone,
                "phone": fone,
                "to": fone,
                "text": mensagem,
                "message": mensagem,
                "textMessage": {"text": mensagem},
            }
        corpo_json = json.dumps(payload_dict, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "LiteralMente-2.0-Backend/1.0",
        }
        if chave:
            headers["Authorization"] = f"Bearer {chave}"
            headers["apikey"] = chave
        req = urllib.request.Request(url, data=corpo_json, headers=headers, method="POST")

    with urllib.request.urlopen(req, timeout=limite) as resp:
        status = getattr(resp, "status", None) or resp.getcode() or 200
        corpo_resp = resp.read().decode("utf-8", errors="ignore")
        return int(status), corpo_resp


async def enviar_relatorio_whatsapp_async(
    origem_dados: str | dict | list,
    api_url: str | None = None,
    telefone: str | None = None,
    api_key: str | None = None,
    timeout_s: float | None = None,
) -> bool:
    """
    Corrotina estritamente assincrona que le o JSON da partida, formata o relatorio
    das 7 rodadas, transmite o link/QR Code para a interface WebSocket e dispara a
    requisicao HTTP em uma thread separada (run_in_executor), com timeout e tratamento
    robusto de excecoes.
    """
    limite = float(timeout_s if timeout_s is not None else WPP_TIMEOUT_S)
    url_alvo = (api_url if api_url is not None else WPP_API_URL).strip().lower()
    eh_modo_qr = "qrserver.com" in url_alvo or "create-qr-code" in url_alvo
    try:
        dados_qr = montar_dados_qr_whatsapp(origem_dados, telefone=telefone)
        fone = dados_qr["telefone"]
        wa_url = dados_qr["wa_url"]
        print("📱 [WhatsApp] Preparando relatório e QR Code assíncrono para o tutor...")

        await broadcast_ws(
            "WPP_QR:" + json.dumps({"telefone": fone, "wa_url": wa_url, "qr_url": dados_qr["qr_url"]}, ensure_ascii=False)
        )

        loop = asyncio.get_running_loop()
        futuro = loop.run_in_executor(
            None,
            _enviar_http_whatsapp_sync,
            dados_qr["texto_qr"] if eh_modo_qr else dados_qr["texto"],
            api_url,
            fone,
            api_key,
            limite,
        )
        status, corpo_ou_img = await asyncio.wait_for(futuro, timeout=limite + 0.5)

        if 200 <= status < 300:
            if isinstance(corpo_ou_img, str) and corpo_ou_img.startswith("data:image/"):
                await broadcast_ws(
                    "WPP_QR:"
                    + json.dumps(
                        {"telefone": fone, "wa_url": wa_url, "qr_url": corpo_ou_img},
                        ensure_ascii=False,
                    )
                )
            print(f"✅ [WhatsApp] Relatório/QR Code processado com sucesso (HTTP {status})!")
            return True

        print(
            f"⚠️ [WhatsApp] Serviço retornou status inesperado (HTTP {status}). "
            "O jogo continuará rodando normalmente."
        )
        return False

    except (asyncio.TimeoutError, socket.timeout, TimeoutError):
        print(
            f"⚠️ [WhatsApp] Limite de tempo excedido ({limite:.1f}s) ao contatar o serviço HTTP. "
            "O jogo continuará rodando normalmente."
        )
    except urllib.error.HTTPError as e:
        print(
            f"⚠️ [WhatsApp] Instabilidade ou erro no serviço HTTP (HTTP {e.code}: {e.reason}). "
            "O jogo continuará rodando normalmente."
        )
    except urllib.error.URLError as e:
        print(
            f"⚠️ [WhatsApp] Queda de conexão ou serviço indisponível ({e.reason}). "
            "O jogo continuará rodando normalmente."
        )
    except Exception as e:
        print(
            f"⚠️ [WhatsApp] Erro inesperado ao processar relatório ({type(e).__name__}: {e}). "
            "O jogo continuará rodando normalmente."
        )
    return False


def obter_json_partida_para_envio(
    caminho_salvo: str | None = None,
    pasta_dados: str | None = None,
    pasta_exemplo: str | None = None,
) -> str | None:
    """
    Define a ordem de prioridade para selecao do arquivo JSON da partida a ser enviado:
    1. O arquivo JSON recem-gravado ao finalizar a partida atual (caminho_salvo em dados/partidas/).
    2. O arquivo JSON mais recente disponivel em dados/partidas/ (PASTA_DADOS).
    3. Fallback para o arquivo JSON mais recente em dados/exemplo/ (PASTA_EXEMPLO),
       caso ainda nao exista nenhuma partida em dados/partidas/.
    """
    if caminho_salvo and os.path.isfile(caminho_salvo):
        return caminho_salvo

    pasta_dados = ( registro.pasta if (pasta_dados is None and registro is not None) else (PASTA_DADOS if pasta_dados is None else pasta_dados) )
    pasta_exemplo = PASTA_EXEMPLO if pasta_exemplo is None else pasta_exemplo

    for pasta in (pasta_dados, pasta_exemplo):
        if pasta and os.path.isdir(pasta):
            arquivos = sorted(
                (f for f in os.listdir(pasta) if f.endswith(".json")),
                reverse=True,
            )
            if arquivos:
                return os.path.join(pasta, arquivos[0])
    return None


def disparar_relatorio_whatsapp(origem_dados: str | dict | list | None = None):
    """
    Agenda o envio assincrono do relatorio em background (fire-and-forget seguro)
    a partir do arquivo JSON da partida salvo em disco (ou dicionario estruturado),
    sem bloquear a recepcao serial nem o broadcast WebSocket.
    """
    global ultima_tarefa_wpp
    if not WPP_HABILITADO:
        return None
    if origem_dados is None:
        origem_dados = obter_json_partida_para_envio()
    if not origem_dados:
        return None
    try:
        loop = asyncio.get_running_loop()
        tarefa = loop.create_task(enviar_relatorio_whatsapp_async(origem_dados))
        tarefas_wpp_pendentes.add(tarefa)
        tarefa.add_done_callback(tarefas_wpp_pendentes.discard)
        ultima_tarefa_wpp = tarefa
        return tarefa
    except RuntimeError:
        return None


# =====================================================================
# Relatorio no celular: QR Code -> pagina web -> MQTT (Mosquitto) sobre WebSocket
# =====================================================================
def descobrir_ip_lan() -> str:
    """IP da maquina na rede local (o celular precisa estar no mesmo Wi-Fi). Nao envia pacotes."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def topico_relatorio(pid: str) -> str:
    return f"{MQTT_TOPICO_BASE}/{pid}"


def url_relatorio_celular(pid: str) -> str:
    host = RELATORIO_HOST or descobrir_ip_lan()
    return f"http://{host}:{PORTA_HTTP}/web/relatorio.html?id={urllib.parse.quote(pid)}&ws={MQTT_PORTA_WS}"


def gerar_url_qr(dados: str, tamanho: int = 360) -> str:
    """URL da imagem SVG do QR Code (alias generico de gerar_url_qr_whatsapp)."""
    return gerar_url_qr_whatsapp(dados, tamanho)


def montar_relatorio_mqtt(origem_dados: str | dict) -> dict:
    """Monta o payload JSON do relatorio publicado no topico MQTT da partida."""
    if isinstance(origem_dados, str):
        with open(origem_dados, encoding="utf-8") as f:
            dados = json.load(f)
    else:
        dados = origem_dados
    rodadas = list(dados.get("rodadas") or [])
    resumo = dict(dados.get("resumo") or RegistroPartidas.calcular_resumo(rodadas))
    if resumo.get("nivel") is None or not resumo.get("titulo"):
        resumo["nivel"], resumo["titulo"] = obter_nivel(resumo.get("pontos", 0))
    total = resumo.get("fases", len(rodadas))
    acertos = resumo.get("acertos", sum(1 for r in rodadas if r.get("acertou")))
    taxa = int(round(acertos / total * 100)) if total else 0
    qtd_alta = sum(1 for r in rodadas if (r.get("peso") or 1.0) >= 2.0)
    qtd_media = sum(1 for r in rodadas if (r.get("peso") or 1.0) == 1.5)
    qtd_baixa = len(rodadas) - qtd_alta - qtd_media
    return {
        "id": dados.get("id"),
        "modo": dados.get("modo", "FOTO"),
        "inicio": dados.get("inicio"),
        "fim": dados.get("fim"),
        "resumo": resumo,
        "rodadas": rodadas,
        "analise": analise_para_tutor(taxa, qtd_alta, qtd_baixa),
        "texto": formatar_relatorio_whatsapp(dados, compacto=False),
    }


def _publicar_mqtt_sync(topico: str, payload: str, timeout_s: float | None = None) -> None:
    """Publica (QoS 1, retain) no Mosquitto. Bloqueante: rodar em thread (run_in_executor)."""
    if mqtt is None:
        raise RuntimeError("paho-mqtt não instalado (pip install paho-mqtt)")
    limite = float(timeout_s if timeout_s is not None else MQTT_TIMEOUT_S)
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.connect(MQTT_HOST, MQTT_PORTA, keepalive=30)
    cliente.loop_start()
    try:
        info = cliente.publish(topico, payload.encode("utf-8"), qos=1, retain=True)
        info.wait_for_publish(timeout=limite)
        if not info.is_published():
            raise TimeoutError("broker MQTT não confirmou a publicação")
    finally:
        cliente.disconnect()
        cliente.loop_stop()


async def publicar_relatorio_mqtt_async(origem_dados: str | dict) -> bool:
    """Publica o relatorio no MQTT e avisa a interface (WebSocket) com a URL/QR. Nunca derruba o jogo."""
    limite = MQTT_TIMEOUT_S
    try:
        relatorio = montar_relatorio_mqtt(origem_dados)
        pid = relatorio["id"]
        if not pid:
            raise ValueError("partida sem id")
        url = url_relatorio_celular(pid)
        print(f"📲 [MQTT] Publicando relatório em '{topico_relatorio(pid)}'...")
        await broadcast_ws("RELATORIO_QR:" + json.dumps(
            {"id": pid, "url": url, "qr_url": gerar_url_qr(url)}, ensure_ascii=False))
        loop = asyncio.get_running_loop()
        futuro = loop.run_in_executor(
            None, _publicar_mqtt_sync, topico_relatorio(pid),
            json.dumps(relatorio, ensure_ascii=False), limite)
        await asyncio.wait_for(futuro, timeout=limite + 0.5)
        print(f"✅ [MQTT] Relatório publicado. Celular: {url}")
        return True
    except (asyncio.TimeoutError, socket.timeout, TimeoutError):
        print(f"⚠️ [MQTT] Limite de tempo excedido ({limite:.1f}s). O jogo continuará rodando normalmente.")
    except (OSError, RuntimeError) as e:
        print(f"⚠️ [MQTT] Broker indisponível ({e}). O celular usará o fallback HTTP. O jogo continua.")
    except Exception as e:
        print(f"⚠️ [MQTT] Erro inesperado ({type(e).__name__}: {e}). O jogo continuará rodando normalmente.")
    return False


def disparar_relatorio_mqtt(origem_dados: str | dict | None = None):
    """Agenda a publicacao MQTT em background (fire-and-forget seguro)."""
    global ultima_tarefa_mqtt
    if not MQTT_HABILITADO:
        return None
    if origem_dados is None:
        origem_dados = obter_json_partida_para_envio()
    if not origem_dados:
        return None
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None
    tarefa = loop.create_task(publicar_relatorio_mqtt_async(origem_dados))
    tarefas_mqtt_pendentes.add(tarefa)
    tarefa.add_done_callback(tarefas_mqtt_pendentes.discard)
    ultima_tarefa_mqtt = tarefa
    return tarefa


# =====================================================================
# API JSON do dashboard (funcao pura, testavel sem rede)
# =====================================================================
def _carregar_partidas(pasta: str) -> list:
    if not pasta or not os.path.isdir(pasta):
        return []
    itens = []
    for nome in os.listdir(pasta):
        if not nome.endswith(".json"):
            continue
        try:
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                itens.append(json.load(f))
        except (OSError, ValueError):
            continue
    return itens


def _localizar_partida(pid: str, pasta_dados: str, pasta_exemplo: str):
    for pasta, eh_exemplo in ((pasta_dados, False), (pasta_exemplo, True)):
        if pasta:
            caminho = os.path.join(pasta, pid + ".json")
            if os.path.isfile(caminho):
                return caminho, eh_exemplo
    return None, False


def rotear_api(metodo: str, caminho: str, corpo: bytes = b"",
               pasta_dados: str | None = None, pasta_exemplo: str | None = None,
               reg: "RegistroPartidas | None" = None) -> tuple[int, dict]:
    """
    GET  /api/partidas                 -> lista (sem 'eventos'); usa os exemplos se nao houver partidas
    GET  /api/partidas/<id>            -> partida completa
    GET  /api/estado                   -> partida em andamento
    POST /api/partidas/<id>/anotacao   -> {"apelido": "...", "notas": "..."}
    """
    pasta_dados = PASTA_DADOS if pasta_dados is None else pasta_dados
    pasta_exemplo = PASTA_EXEMPLO if pasta_exemplo is None else pasta_exemplo
    reg = registro if reg is None else reg
    caminho = caminho.split("?", 1)[0].rstrip("/")
    partes = caminho.split("/")[2:]  # remove '', 'api'

    if metodo == "GET" and partes == ["estado"]:
        return 200, (reg.estado() if reg else {"ativa": False})

    if metodo == "GET" and partes == ["relatorio-qr"]:
        arq_json = obter_json_partida_para_envio(pasta_dados=pasta_dados, pasta_exemplo=pasta_exemplo)
        if not arq_json:
            return 404, {"erro": "nenhuma partida disponível para gerar o QR Code"}
        pid = os.path.splitext(os.path.basename(arq_json))[0]
        url = url_relatorio_celular(pid)
        return 200, {"ok": True, "id": pid, "url": url, "qr_url": gerar_url_qr(url)}

    if metodo == "GET" and partes == ["whatsapp-qr"]:
        arq_json = obter_json_partida_para_envio(pasta_dados=pasta_dados, pasta_exemplo=pasta_exemplo)
        if not arq_json:
            return 404, {"erro": "nenhuma partida disponível para gerar o QR Code"}
        dados_qr = montar_dados_qr_whatsapp(arq_json)
        return 200, {
            "ok": True,
            "telefone": dados_qr["telefone"],
            "texto": dados_qr["texto"],
            "wa_url": dados_qr["wa_url"],
            "qr_url": dados_qr["qr_url"],
        }

    if metodo == "GET" and partes == ["partidas"]:
        partidas = _carregar_partidas(pasta_dados)
        exemplos = False
        if not partidas:
            partidas = _carregar_partidas(pasta_exemplo)
            exemplos = bool(partidas)
            for p in partidas:
                p["exemplo"] = True
        for p in partidas:
            p.pop("eventos", None)
        partidas.sort(key=lambda p: p.get("inicio") or "", reverse=True)
        return 200, {"partidas": partidas, "exemplos": exemplos}

    if len(partes) >= 2 and partes[0] == "partidas":
        pid = partes[1]
        if not ID_PARTIDA_RE.match(pid):
            return 400, {"erro": "id inválido"}
        arquivo, eh_exemplo = _localizar_partida(pid, pasta_dados, pasta_exemplo)
        if arquivo is None:
            return 404, {"erro": "partida não encontrada"}

        if metodo == "GET" and len(partes) == 2:
            with open(arquivo, encoding="utf-8") as f:
                dados = json.load(f)
            dados["exemplo"] = eh_exemplo
            return 200, dados

        if metodo == "POST" and partes[2:] == ["anotacao"]:
            if eh_exemplo:
                return 403, {"erro": "partidas de exemplo não podem ser editadas"}
            try:
                novo = json.loads(corpo.decode("utf-8") or "{}")
                if not isinstance(novo, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return 400, {"erro": "JSON inválido"}
            with open(arquivo, encoding="utf-8") as f:
                dados = json.load(f)
            if "apelido" in novo:
                dados["apelido"] = str(novo["apelido"])[:60]
            if "notas" in novo:
                dados["notas"] = str(novo["notas"])[:1000]
            salvar_json(arquivo, dados)
            return 200, {"ok": True, "apelido": dados["apelido"], "notas": dados.get("notas", "")}

    return 404, {"erro": "rota não encontrada"}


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
    if registro is not None:
        registro.distancia(codigo_3dig)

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
    Processa os caracteres vindos da FPGA (ex: 'R', 'I', 'S', '1D025\\n', '0D015\\n', 'P', 'F').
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
        elif ch in ("M", "V", "S", "1", "0", "P", "F", "R", "I"):
            if ch in ("M", "V", "S", "R", "I"):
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
                "R": "RESET GLOBAL (tela escura: insira o cartucho)",
                "I": "TELA TÍTULO (cartucho inserido ou reset de partida pelo botão de sistema)",
            }
            print(f"🎮 [Evento Jogo] FPGA enviou: '{ch}' -> {nomes.get(ch, ch)}")
            caminho_salvo = None
            if registro is not None:
                caminho_salvo = registro.evento(ch)
            await broadcast_ws(ch)

            if ch == "F":
                caminho_json_envio = obter_json_partida_para_envio(caminho_salvo)
                if caminho_json_envio is not None:
                    disparar_relatorio_mqtt(caminho_json_envio)
                    disparar_relatorio_whatsapp(caminho_json_envio)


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

        if parsed_path.startswith("/api/"):
            corpo = b""
            tamanho = int(headers.get("content-length", "0") or 0)
            if 0 < tamanho <= 16384:
                corpo = await reader.readexactly(tamanho)
            status, resposta = rotear_api(metodo, parsed_path, corpo)
            dados = json.dumps(resposta, ensure_ascii=False).encode("utf-8")
            motivo = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found"}.get(status, "OK")
            writer.write((
                f"HTTP/1.1 {status} {motivo}\r\n"
                "Content-Type: application/json; charset=utf-8\r\n"
                f"Content-Length: {len(dados)}\r\n"
                "Cache-Control: no-store\r\n\r\n"
            ).encode("utf-8") + dados)
            await writer.drain()
            return

        if parsed_path in ("/", "/index.html"):
            parsed_path = "/web/index.html"
        elif parsed_path in ("/dashboard", "/dashboard.html"):
            parsed_path = "/web/dashboard.html"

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
    global PASTA_DADOS, registro, WPP_HABILITADO, WPP_API_URL, WPP_TUTOR_PHONE, WPP_API_KEY, WPP_TIMEOUT_S
    global MQTT_HABILITADO, MQTT_HOST, RELATORIO_HOST
    argv = sys.argv[1:]
    if "--dados" in argv:
        i = argv.index("--dados")
        if i + 1 < len(argv):
            PASTA_DADOS = os.path.abspath(argv[i + 1])
            del argv[i:i + 2]
    if "--wpp-url" in argv:
        i = argv.index("--wpp-url")
        if i + 1 < len(argv):
            WPP_API_URL = argv[i + 1]
            del argv[i:i + 2]
    if "--wpp-phone" in argv:
        i = argv.index("--wpp-phone")
        if i + 1 < len(argv):
            WPP_TUTOR_PHONE = argv[i + 1]
            del argv[i:i + 2]
    if "--wpp-key" in argv:
        i = argv.index("--wpp-key")
        if i + 1 < len(argv):
            WPP_API_KEY = argv[i + 1]
            del argv[i:i + 2]
    if "--wpp-timeout" in argv:
        i = argv.index("--wpp-timeout")
        if i + 1 < len(argv):
            WPP_TIMEOUT_S = float(argv[i + 1])
            del argv[i:i + 2]
    if "--mqtt-host" in argv:
        i = argv.index("--mqtt-host")
        if i + 1 < len(argv):
            MQTT_HOST = argv[i + 1]
            del argv[i:i + 2]
    if "--ip-publico" in argv:
        i = argv.index("--ip-publico")
        if i + 1 < len(argv):
            RELATORIO_HOST = argv[i + 1]
            del argv[i:i + 2]
    if "--sem-mqtt" in argv:
        MQTT_HABILITADO = False
        argv.remove("--sem-mqtt")
    if "--wpp" in argv:
        WPP_HABILITADO = True
        argv.remove("--wpp")
    if "--sem-wpp" in argv:
        WPP_HABILITADO = False
        argv.remove("--sem-wpp")
    modo_mock = "--mock" in argv or "--sim" in argv
    args_porta = [a for a in argv if not a.startswith("-")]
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
    registro = RegistroPartidas(PASTA_DADOS, origem="fpga" if fpga is not None else "simulacao")
    server_http = await asyncio.start_server(tratar_cliente_http, "0.0.0.0", PORTA_HTTP)
    server_ws = await asyncio.start_server(tratar_cliente_ws, "0.0.0.0", PORTA_WS)

    print("=======================================================================")
    print(" 🚀 SERVIDOR LITERALMENTE 2.0 ONLINE (SEMANA 3 - MODOS + DASHBOARD)   ")
    print("=======================================================================")
    print(f" 🌐 Jogo:      http://localhost:{PORTA_HTTP}/web/index.html")
    print(f" 📊 Dashboard: http://localhost:{PORTA_HTTP}/web/dashboard.html")
    print(f" 💾 Partidas salvas em: {PASTA_DADOS}")
    print(f" 🔌 WebSocket escutando em: ws://localhost:{PORTA_WS}")
    if MQTT_HABILITADO:
        print(f" 📲 Relatório MQTT: broker {MQTT_HOST}:{MQTT_PORTA} (WS {MQTT_PORTA_WS}) | celular -> http://{RELATORIO_HOST or descobrir_ip_lan()}:{PORTA_HTTP}")
        if mqtt is None:
            print(" ⚠️  paho-mqtt não instalado: rode 'pip install paho-mqtt' (celular usará o fallback HTTP).")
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
