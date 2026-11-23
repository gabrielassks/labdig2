#!/usr/bin/env python3
"""
simular_partidas.py - Gera partidas de exemplo para ver o dashboard sem a FPGA.

Usa o mesmo RegistroPartidas do servidor.py e alimenta a decodificacao com o mesmo
fluxo de caracteres que a FPGA envia pela UART ('M'/'V', 'S', '1D022\\r\\n', 'P', ..., 'F').
As partidas ficam com origem "simulacao" e sao espalhadas pelos ultimos dias, com
desempenho melhorando aos poucos (para o grafico de progresso ter o que mostrar).

Uso:
    python simular_partidas.py                    (5 partidas em dados/partidas/)
    python simular_partidas.py --n 10 --seed 3
    python simular_partidas.py --n 3 --pasta dados/exemplo
"""
import argparse
import asyncio
import contextlib
import io
import os
import random
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import servidor  # noqa: E402

# Gabaritos e "dificuldade" (chance base de acerto) de cada fase, por modo
DIFICULDADE = {
    "FOTO": [0.85, 0.6, 0.45, 0.7, 0.8, 0.5, 0.65],
    "VIDEO": [0.6, 0.75, 0.4, 0.55, 0.7, 0.5, 0.8],
}


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def simular(n: int, pasta: str, seed: int, silencioso: bool = True) -> list[str]:
    rng = random.Random(seed)
    relogio = Relogio()
    salvos = []
    inicio_base = datetime.now().astimezone().replace(hour=14, minute=0, second=0, microsecond=0) - timedelta(days=n)
    wpp_original = getattr(servidor, "WPP_HABILITADO", False)
    servidor.WPP_HABILITADO = False

    try:
        for i in range(n):
            modo = "FOTO" if i % 2 == 0 else "VIDEO"
            progresso = i / max(1, n - 1)  # 0 -> 1 ao longo das sessoes
            momento = inicio_base + timedelta(days=i, hours=rng.randint(0, 3), minutes=rng.randint(0, 50))
            reg = servidor.RegistroPartidas(pasta, origem="simulacao", relogio=relogio,
                                            agora=lambda m=momento: m + timedelta(seconds=relogio.t))
            servidor.registro = reg
            servidor.reiniciar_decodificador()

            fluxo = ["R", "I", "M"] + (["V"] if modo == "VIDEO" else []) + ["S"]
            passos = []  # (atraso_s, texto)
            for fase in range(7):
                chance = min(0.97, DIFICULDADE[modo][fase] + 0.25 * progresso)
                acertou = rng.random() < chance
                if rng.random() < 0.06:
                    codigo = "999"  # timeout do sensor
                else:
                    perto = acertou and rng.random() < 0.55 + 0.3 * progresso
                    dist = rng.randint(12, 29) if perto else rng.randint(30, 95)
                    codigo = f"{dist:03d}"
                tempo = rng.uniform(3.0, 9.0) - 2.0 * progresso + (0 if acertou else rng.uniform(1, 4))
                passos.append((max(1.2, tempo), f"{'1' if acertou else '0'}D{codigo}\r\n"))
                passos.append((rng.uniform(1.0, 2.5), "P" if fase < 6 else "F"))

            saida = io.StringIO() if silencioso else sys.stdout
            with contextlib.redirect_stdout(saida):
                for ch in fluxo:
                    asyncio.run(servidor.processar_fluxo_caracteres(ch))
                for atraso, texto in passos:
                    relogio.t += atraso
                    asyncio.run(servidor.processar_fluxo_caracteres(texto))
            if reg.ultimo_arquivo:
                salvos.append(reg.ultimo_arquivo)
    finally:
        servidor.WPP_HABILITADO = wpp_original
        servidor.registro = None
    return salvos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=5, help="quantidade de partidas (padrao 5)")
    ap.add_argument("--pasta", default=servidor.PASTA_DADOS, help="pasta de saida")
    ap.add_argument("--seed", type=int, default=None, help="semente aleatoria (reprodutivel)")
    ap.add_argument("-v", "--verbose", action="store_true", help="mostra o log do decodificador")
    args = ap.parse_args()
    seed = args.seed if args.seed is not None else random.randrange(1 << 30)
    pasta = os.path.abspath(args.pasta)
    salvos = simular(args.n, pasta, seed, silencioso=not args.verbose)
    for c in salvos:
        print("💾", os.path.relpath(c))
    print(f"✅ {len(salvos)} partidas simuladas em {pasta} (seed {seed})")


if __name__ == "__main__":
    main()
