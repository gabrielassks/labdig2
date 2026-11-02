#!/usr/bin/env python3
"""
monitor_serial.py - Monitor Serial da Semana 1 (Projeto LiteralMente 2.0)
PCS3645 - Laboratorio de Projeto de Sistemas Digitais II (Bancada A3 - Turma 6)

Funcionalidades:
1. Conecta na porta serial (ex: /dev/ttyUSB0 ou COM3) a 115200 bauds (compativel com 7N2 e 8N1)
2. Ou roda em modo de simulacao interativa (--sim / --mock) caso o hardware nao esteja conectado
3. Interpreta e exibe todos os eventos do Cenário de Teste 3 da Semana 1:
   - 'S'    -> Jogo iniciado
   - '1'    -> Resposta correta
   - '0'    -> Resposta incorreta
   - 'P'    -> Proxima rodada
   - 'F'    -> Fim de jogo
   - 'R'    -> Reset / Tela inicial
   - 'Dxxx' -> Distancia medida pelo sensor HC-SR04 em centimetros (ex: D015 -> 15 cm)
"""

import os
import pty
import sys
import time
import threading
import serial


def interpretar_fluxo_serial(leitor_byte_fn):
    """
    Maquina de estados receptora para separar comandos de 1 byte ('S', '1', '0', 'P', 'F', 'R')
    dos pacotes de distancia 'Dxxx\\n' (ou 'xxx#'), evitando que os digitos '0' e '1'
    da distancia sejam interpretados como Erro ou Acerto.
    """
    lendo_distancia = False
    buffer_dist = ""
    rodada_atual = 1

    print("=================================================================")
    print(" 📡 MONITOR SERIAL LITERALMENTE 2.0 - SEMANA 1 (HC-SR04 + UART) ")
    print("=================================================================")
    print(" Aguardando pacotes da FPGA (S, 1, 0, Dxxx, P, F, R)...\n")

    while True:
        raw = leitor_byte_fn()
        if not raw:
            time.sleep(0.005)
            continue

        # Mascara 0x7F garante compatibilidade tanto com 7N2 quanto com 8N1
        char = chr(raw[0] & 0x7F)

        if lendo_distancia:
            if char in ("\n", "\r", "#") or len(buffer_dist) >= 3:
                if char.isdigit() and len(buffer_dist) < 3:
                    buffer_dist += char
                if len(buffer_dist) == 3:
                    if buffer_dist == "999" or "?" in buffer_dist:
                        print(f"   📏 [HC-SR04] Pacote D{buffer_dist} -> Sem eco / Fora de alcance (timeout)")
                    else:
                        dist_cm = int(buffer_dist)
                        confianca = (
                            "ALTA (Muito proximo/engajado)"
                            if dist_cm <= 25
                            else ("MEDIA" if dist_cm <= 50 else "BAIXA (Distante/hesitante)")
                        )
                        print(f"   📏 [HC-SR04] Recebido D{buffer_dist} -> Distância: {dist_cm} cm | Confiança: {confianca}")
                lendo_distancia = False
                buffer_dist = ""
            else:
                buffer_dist += char
                if len(buffer_dist) == 3:
                    if buffer_dist == "999" or "?" in buffer_dist:
                        print(f"   📏 [HC-SR04] Pacote D{buffer_dist} -> Sem eco / Fora de alcance (timeout)")
                    else:
                        dist_cm = int(buffer_dist)
                        confianca = (
                            "ALTA (Muito proximo/engajado)"
                            if dist_cm <= 25
                            else ("MEDIA" if dist_cm <= 50 else "BAIXA (Distante/hesitante)")
                        )
                        print(f"   📏 [HC-SR04] Recebido D{buffer_dist} -> Distância: {dist_cm} cm | Confiança: {confianca}")
                    lendo_distancia = False
                    buffer_dist = ""
            continue

        # Fora do pacote de distancia, avalia os comandos de 1 caractere
        if char == "D":
            lendo_distancia = True
            buffer_dist = ""
        elif char == "S":
            rodada_atual = 1
            print(f"🟢 [Evento 'S'] Jogo iniciado! (Rodada {rodada_atual}/7)")
        elif char == "1":
            print(f"✅ [Evento '1'] Resposta CORRETA na Rodada {rodada_atual}!")
        elif char == "0":
            print(f"❌ [Evento '0'] Resposta INCORRETA na Rodada {rodada_atual}!")
        elif char == "P":
            rodada_atual += 1
            print(f"➡️  [Evento 'P'] Próxima rodada -> Avançou para a Rodada {rodada_atual}/7")
        elif char == "F":
            print("🏁 [Evento 'F'] Fim de jogo! Todas as 7 rodadas foram concluídas.")
        elif char == "R":
            rodada_atual = 1
            print("🔄 [Evento 'R'] Reset acionado -> Retornando ao estado INICIAL.")


def executar_cenario_teste_3_simulado():
    """
    Cria um par de portas seriais virtuais (PTY) e simula a FPGA enviando exatamente
    a sequencia do Cenario de Teste 3 da Semana 1 (Tabela 14 / Tabela 18 do Planejamento).
    """
    master_fd, slave_fd = pty.openpty()
    nome_porta = os.ttyname(slave_fd)
    print(f"🧪 Modo Simulação Ativo! Porta virtual criada em: {nome_porta}\n")

    ser = serial.Serial(nome_porta, 115200, timeout=0.05)

    def thread_fpga_mock():
        sequencia_teste = [
            (0.6, b"R", "--- [FPGA] Boot / Reset inicial (KEY/SW0) ---"),
            (0.8, b"S", "--- [FPGA] INICIO = 1 (KEY pressionado na tela inicial) ---"),
            (1.0, b"1D015\n", "--- [FPGA] Rodada 1: Alternativa CORRETA com objeto a 15 cm ---"),
            (1.0, b"P", "--- [FPGA] Confirmando avanço para a próxima rodada ---"),
            (1.0, b"0D030\n", "--- [FPGA] Rodada 2: Alternativa INCORRETA com objeto a 30 cm ---"),
            (1.0, b"P", "--- [FPGA] Confirmando avanço para a próxima rodada ---"),
            (1.0, b"1D012\n", "--- [FPGA] Rodada 3: Alternativa CORRETA com objeto a 12 cm ---"),
            (1.0, b"F", "--- [FPGA] Concluindo a última rodada do jogo (Fim de Jogo) ---"),
        ]
        for delay, pacote, descricao in sequencia_teste:
            time.sleep(delay)
            print(f"\n{descricao}")
            os.write(master_fd, pacote)
        time.sleep(0.8)
        print("\n✅ Simulação do Cenário de Teste 3 finalizada com sucesso!")
        os._exit(0)

    t = threading.Thread(target=thread_fpga_mock, daemon=True)
    t.start()

    interpretar_fluxo_serial(lambda: ser.read(1))


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--sim", "--mock", "-s"):
        executar_cenario_teste_3_simulado()
        return

    porta = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB0"
    baud = 115200

    try:
        fpga = serial.Serial(
            port=porta,
            baudrate=baud,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=0.05,
        )
        print(f"✅ Conectado à FPGA na porta {porta} ({baud} baud)")
    except Exception as e:
        print(f"⚠️  Não foi possível abrir a porta física '{porta}': {e}")
        print("👉 Dica: Passe a porta correta (ex: python3 monitor_serial.py /dev/ttyUSB0)")
        print("👉 Ou rode em modo simulação: python3 monitor_serial.py --sim\n")
        sys.exit(1)

    try:
        interpretar_fluxo_serial(lambda: fpga.read(1))
    except KeyboardInterrupt:
        print("\n🛑 Monitor serial encerrado pelo usuário.")


if __name__ == "__main__":
    main()

