#!/usr/bin/env python3
"""
monitor_serial_original_sem1.py - Monitor Serial em Terminal (Semana 1 e Semana 2)
PCS3645 - Laboratorio de Projeto de Sistemas Digitais II (Bancada A3 - Turma 6)

Funcionalidades:
1. Compativel com Windows, Linux e macOS (sem dependencia de pty do Linux!).
2. Conecta na porta serial (ex: COM3 ou /dev/ttyUSB0) a 115200 bauds (7N2 / 8N1).
3. Ou roda em modo de simulacao interativa (--sim / --mock) caso o hardware nao esteja conectado.
4. Interpreta e exibe todos os eventos da FPGA + Sensor HC-SR04 e calcula a Pontuacao Ponderada (RF2):
   - 'S'    -> Jogo iniciado
   - '1'    -> Resposta correta
   - '0'    -> Resposta incorreta
   - 'P'    -> Proxima rodada
   - 'F'    -> Fim de jogo
   - 'R'    -> Reset / Tela inicial
   - 'Dxxx' -> Distancia medida pelo sensor HC-SR04 em centimetros (ex: D025 -> 25 cm, D999 -> Timeout)
"""

import queue
import sys
import time
import threading

try:
    import serial
except ImportError:
    serial = None


def calcular_peso_confianca(distancia_filtrada):
    """
    Classifica a distancia em niveis de confianca (RF2 - Figura 10 da Semana 2):
    - < 30 cm  -> 2.0 (Alta confianca)
    - < 60 cm  -> 1.5 (Media confianca)
    - >= 60 cm -> 1.0 (Baixa confianca)
    """
    if distancia_filtrada is None or distancia_filtrada >= 999:
        return 1.0, "BAIXA (Timeout / Sem eco)"
    if distancia_filtrada < 30:
        return 2.0, "ALTA (< 30 cm · Muito próximo/engajado)"
    elif distancia_filtrada < 60:
        return 1.5, "MÉDIA (30-59 cm)"
    else:
        return 1.0, "BAIXA (>= 60 cm · Distante/hesitante)"


def interpretar_fluxo_serial(leitor_byte_fn):
    """
    Maquina de estados receptora para separar comandos de 1 byte ('S', '1', '0', 'P', 'F', 'R')
    dos pacotes de distancia 'Dxxx\\n', evitando que os digitos '0' e '1'
    da distancia sejam interpretados como Erro ou Acerto.
    """
    lendo_distancia = False
    buffer_dist = ""
    rodada_atual = 1
    ultimo_veredito = None
    pontuacao_total = 0

    print("==========================================================================")
    print(" 📡 MONITOR SERIAL LITERALMENTE 2.0 - SEMANA 2 (HC-SR04 + PONTUAÇÃO RF2) ")
    print("==========================================================================")
    print(" Aguardando pacotes da FPGA (S, 1Dxxx, 0Dxxx, P, F, R)...\n")

    def processar_distancia_completa(codigo_3dig):
        nonlocal ultimo_veredito, pontuacao_total
        if codigo_3dig == "999" or not codigo_3dig.isdigit():
            dist_cm = None
            dist_str = "Timeout / Sem eco (999)"
        else:
            dist_cm = int(codigo_3dig)
            dist_str = f"{dist_cm} cm"

        peso, confianca = calcular_peso_confianca(dist_cm)
        if ultimo_veredito in ("1", "0"):
            acertou = ultimo_veredito == "1"
            pontos = int(10 * peso) if acertou else 0
            pontuacao_total += pontos
            print(
                f"   📏 [HC-SR04 + RF2] Recebido D{codigo_3dig} -> Distância: {dist_str} | "
                f"Confiança: {confianca} (peso {peso:.1f}x) | "
                f"Pontos na rodada: +{pontos} pts (Total: {pontuacao_total} pts)"
            )
            ultimo_veredito = None
        else:
            print(
                f"   📏 [HC-SR04] Recebido D{codigo_3dig} -> Distância: {dist_str} | "
                f"Confiança: {confianca} (peso {peso:.1f}x)"
            )

    while True:
        raw = leitor_byte_fn()
        if not raw:
            time.sleep(0.005)
            continue

        # Mascara 0x7F garante compatibilidade tanto com 7N2 quanto com 8N1
        char = chr(raw[0] & 0x7F)

        if lendo_distancia:
            if char in ("\n", "\r", "#"):
                if len(buffer_dist) > 0:
                    processar_distancia_completa(buffer_dist.zfill(3))
                lendo_distancia = False
                buffer_dist = ""
            else:
                buffer_dist += char
                if len(buffer_dist) == 3:
                    processar_distancia_completa(buffer_dist)
                    lendo_distancia = False
                    buffer_dist = ""
            continue

        # Fora do pacote de distancia, avalia os comandos de 1 caractere
        if char == "D":
            lendo_distancia = True
            buffer_dist = ""
        elif char == "S":
            rodada_atual = 1
            pontuacao_total = 0
            ultimo_veredito = None
            print(f"🟢 [Evento 'S'] Jogo iniciado! (Rodada {rodada_atual}/7 | Pontos: {pontuacao_total})")
        elif char == "1":
            ultimo_veredito = "1"
            print(f"✅ [Evento '1'] Resposta CORRETA na Rodada {rodada_atual}!")
        elif char == "0":
            ultimo_veredito = "0"
            print(f"❌ [Evento '0'] Resposta INCORRETA na Rodada {rodada_atual}!")
        elif char == "P":
            rodada_atual += 1
            print(f"➡️  [Evento 'P'] Próxima rodada -> Avançou para a Rodada {rodada_atual}/7")
        elif char == "F":
            print(f"🏁 [Evento 'F'] Fim de jogo! Pontuação Ponderada Final: {pontuacao_total} pts.")
        elif char == "R":
            rodada_atual = 1
            pontuacao_total = 0
            ultimo_veredito = None
            print("🔄 [Evento 'R'] Reset acionado -> Retornando ao estado INICIAL.")


def executar_cenario_teste_simulado():
    """
    Simula a FPGA enviando pela UART a sequencia de pacotes da Semana 2 (Tabela 21 / Figura 10),
    usando fila em memoria (100% compativel com Windows, Linux e macOS).
    """
    fila_bytes = queue.Queue()
    print("🧪 Modo Simulação Ativo (Compatível com Windows/Linux)!\n")

    def thread_fpga_mock():
        sequencia_teste = [
            (0.4, b"R", "--- [FPGA] Boot / Reset inicial (KEY/SW0) ---"),
            (0.5, b"S", "--- [FPGA] INICIO = 1 (Botão pressionado na tela inicial) ---"),
            (0.6, b"1D025\n", "--- [FPGA] Rodada 1: Alternativa CORRETA com objeto a 25 cm (Alta confiança: 2.0x -> +20 pts) ---"),
            (0.5, b"P", "--- [FPGA] Confirmando avanço para a próxima rodada ---"),
            (0.6, b"0D150\n", "--- [FPGA] Rodada 2: Alternativa INCORRETA com objeto a 150 cm (Erro -> +0 pts) ---"),
            (0.5, b"P", "--- [FPGA] Confirmando avanço para a próxima rodada ---"),
            (0.6, b"1D045\n", "--- [FPGA] Rodada 3: Alternativa CORRETA com objeto a 45 cm (Média confiança: 1.5x -> +15 pts) ---"),
            (0.5, b"P", "--- [FPGA] Confirmando avanço para a próxima rodada ---"),
            (0.6, b"1D999\n", "--- [FPGA] Rodada 4: Alternativa CORRETA após Timeout D999 (Baixa confiança: 1.0x -> +10 pts) ---"),
            (0.5, b"F", "--- [FPGA] Concluindo a partida (Fim de Jogo) ---"),
        ]
        for delay, pacote, descricao in sequencia_teste:
            time.sleep(delay)
            print(f"\n{descricao}")
            for b in pacote:
                fila_bytes.put(bytes([b]))
        time.sleep(0.5)
        print("\n✅ Simulação do Monitor Serial (Semana 2) finalizada com sucesso!")
        sys.exit(0)

    t = threading.Thread(target=thread_fpga_mock, daemon=True)
    t.start()

    def ler_byte_mock():
        try:
            return fila_bytes.get(timeout=0.05)
        except queue.Empty:
            if not t.is_alive():
                sys.exit(0)
            return b""

    interpretar_fluxo_serial(ler_byte_mock)


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--sim", "--mock", "-s"):
        executar_cenario_teste_simulado()
        return

    porta = sys.argv[1] if len(sys.argv) > 1 else "COM3"
    baud = 115200

    if serial is None:
        print("⚠️  Biblioteca 'pyserial' não instalada. Instale com: pip install pyserial")
        print("👉 Ou rode em modo simulação: python monitor_serial_original_sem1.py --sim\n")
        sys.exit(1)

    try:
        fpga = serial.Serial(
            port=porta,
            baudrate=baud,
            bytesize=serial.SEVENBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_TWO,
            timeout=0.05,
        )
        print(f"✅ Conectado à FPGA na porta {porta} ({baud} baud, 7N2)")
    except Exception as e:
        print(f"⚠️  Não foi possível abrir a porta física '{porta}': {e}")
        print("👉 Dica: Passe a porta correta (ex: python monitor_serial_original_sem1.py COM3)")
        print("👉 Ou rode em modo simulação: python monitor_serial_original_sem1.py --sim\n")
        sys.exit(1)

    try:
        interpretar_fluxo_serial(lambda: fpga.read(1))
    except KeyboardInterrupt:
        print("\n🛑 Monitor serial encerrado pelo usuário.")


if __name__ == "__main__":
    main()
