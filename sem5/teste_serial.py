#!/usr/bin/env python3
"""Monitor independente da UART do projeto SEM2 (115200 baud, 8N1)."""

import argparse
import sys
import time

try:
    import serial
except ImportError:
    serial = None


EVENTOS = {
    "S": "jogo iniciado",
    "1": "resposta correta",
    "0": "resposta incorreta",
    "P": "proxima rodada",
    "F": "fim de jogo",
    "R": "reset (tela escura: insira o cartucho)",
    "I": "tela titulo (cartucho inserido ou reset de partida pelo botao de sistema)",
}


class DecodificadorSerial:
    """Interpreta eventos de um caractere e pacotes Dxxx terminados em LF."""

    def __init__(self):
        self.lendo_distancia = False
        self.digitos = ""

    def alimentar(self, dados):
        for byte in dados:
            caractere = chr(byte)
            if self.lendo_distancia:
                self._ler_distancia(caractere, byte)
            else:
                self._ler_evento(caractere, byte)

    def _ler_evento(self, caractere, byte):
        if caractere in "\r\n \t":
            return
        if caractere == "D":
            self.lendo_distancia = True
            self.digitos = ""
        elif caractere in EVENTOS:
            print(f"[EVENTO] {caractere}: {EVENTOS[caractere]}")
        else:
            print(f"[BYTE DESCONHECIDO] 0x{byte:02X} ({caractere!r})")

    def _ler_distancia(self, caractere, byte):
        if "0" <= caractere <= "9" and len(self.digitos) < 3:
            self.digitos += caractere
            if len(self.digitos) == 3:
                self._emitir_distancia()
            return

        if caractere in "\r\n":
            print(f"[PACOTE INVALIDO] D{self.digitos}: distancia incompleta")
            self.lendo_distancia = False
            self.digitos = ""
            return

        if caractere == "D":
            print("[PACOTE INVALIDO] distancia anterior sem tres digitos; reiniciando")
            self.digitos = ""
            return

        if caractere in EVENTOS:
            print(f"[PACOTE INVALIDO] D{self.digitos}: distancia incompleta")
            self.lendo_distancia = False
            self.digitos = ""
            self._ler_evento(caractere, byte)
            return

        print(f"[PACOTE INVALIDO] byte 0x{byte:02X} dentro do pacote de distancia")
        self.lendo_distancia = False
        self.digitos = ""

    def _emitir_distancia(self):
        codigo = f"D{self.digitos}"
        if self.digitos == "999":
            print(f"[DISTANCIA] {codigo}: sem eco ou timeout")
        else:
            print(f"[DISTANCIA] {codigo}: {int(self.digitos)} cm")
        self.lendo_distancia = False
        self.digitos = ""


def executar_demo():
    """Mostra a decodificacao de uma sequencia de exemplo sem abrir uma COM."""
    decodificador = DecodificadorSerial()
    for pacote in (b"R", b"S", b"1D015\n", b"P", b"0D999\n", b"F"):
        print(f"[RX DEMO] {pacote!r}  HEX: {pacote.hex(' ')}")
        decodificador.alimentar(pacote)


def monitorar(porta):
    if serial is None:
        print("pyserial nao esta instalado. Instale com: python -m pip install pyserial")
        return 2

    try:
        with serial.Serial(
            port=porta,
            baudrate=115200,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=0.2,
        ) as conexao:
            conexao.reset_input_buffer()
            print("=" * 68)
            print(f" TESTE SERIAL SEM2 | {porta} | 115200 baud | 8N1")
            print(" Aguardando dados da FPGA. Pressione Ctrl+C para encerrar.")
            print("=" * 68)
            decodificador = DecodificadorSerial()
            while True:
                dados = conexao.read(64)
                if dados:
                    hora = time.strftime("%H:%M:%S")
                    print(f"[{hora} RX] {dados!r}  HEX: {dados.hex(' ')}")
                    decodificador.alimentar(dados)
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")
        return 0
    except Exception as erro:
        print(f"Nao foi possivel abrir/ler {porta}: {erro}")
        return 1


def main():
    parser = argparse.ArgumentParser(
        description="Monitora somente a UART de saida do projeto SEM2 (115200, 8N1)."
    )
    parser.add_argument("porta", nargs="?", help="porta serial, por exemplo COM3")
    parser.add_argument(
        "--demo", action="store_true", help="demonstra a decodificacao sem hardware"
    )
    args = parser.parse_args()

    if args.demo:
        executar_demo()
        return 0

    porta = args.porta or input("Porta serial da FPGA (ex.: COM3): ").strip()
    if not porta:
        print("Informe a porta serial, por exemplo COM3.")
        return 2
    return monitorar(porta)


if __name__ == "__main__":
    sys.exit(main())
