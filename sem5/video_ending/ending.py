"""Ending de 15 s em pixel art no visual do LiteralMente 2.0.

Tudo e desenhado num palco logico de 960x540 (igual ao #stage do jogo, unidade 3 px)
e ampliado 2x sem suavizacao para 1920x1080. Sprites e paleta sao lidos direto de
web/js/sprites.js, entao o video acompanha a arte do jogo.

Uso:  py ending.py            -> ending_literalmente.mp4
      py ending.py --quadros  -> tambem salva alguns quadros-chave em quadros/
"""
import math
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
WEB = AQUI.parent / 'web'

# ---- Ajuste aqui -----------------------------------------------------------
NOMES = ['DANIEL', 'GABRIELA', 'ANA']
FALAS = ['Obrigado por assistir!', 'Essa foi a equipe do LiteralMente!']
DESPEDIDA = 'OBRIGADO!'
# ----------------------------------------------------------------------------

LW, LH = 960, 540
ESCALA_SAIDA = 2
FPS = 30
DURACAO = 15.0
PX = 3

# ---------------------------------------------------------------- paleta/sprites
js = (WEB / 'js' / 'sprites.js').read_text(encoding='utf8')
PAL = {k: v for k, v in re.findall(r"(\w): '(#[0-9A-Fa-f]{6})'", js.split('const SPRITES')[0])}
SPRITES = {}
for nome, corpo in re.findall(r"(\w+): \[\s*((?:'[^']*',\s*)+)\]", js):
    SPRITES[nome] = re.findall(r"'([^']*)'", corpo)


def rgb(c):
    h = PAL.get(c, c)
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


INK, INK2, PAPER, PAPER2 = rgb('k'), rgb('K'), rgb('p'), rgb('P')
LILAC, LILAC2, ROSE, PEACH = rgb('l'), rgb('L'), rgb('r'), rgb('o')
MINT2, BUTTER = rgb('M'), rgb('y')
CORES_JOGADOR = [rgb('R'), rgb('g'), rgb('b')]  # botoes fisicos 1-3

_cache = {}


def sprite(nome, esc=3, troca=None):
    chave = (nome, esc, troca)
    if chave not in _cache:
        m = SPRITES[nome]
        w = max(len(l) for l in m)
        im = Image.new('RGBA', (w, len(m)), (0, 0, 0, 0))
        mp = dict(p.split(':') for p in troca.split(',')) if troca else {}
        for y, linha in enumerate(m):
            for x, c in enumerate(linha):
                if c in '. ':
                    continue
                im.putpixel((x, y), rgb(mp.get(c, c)) + (255,))
        _cache[chave] = im.resize((w * esc, len(m) * esc), Image.NEAREST)
    return _cache[chave]


def retrato(i, esc):
    chave = ('ret', i, esc)
    if chave not in _cache:
        im = Image.open(AQUI / 'bonecos' / f'p{i + 1}.png').convert('RGBA')
        _cache[chave] = im.resize((im.width * esc, im.height * esc), Image.NEAREST)
    return _cache[chave]


# ---------------------------------------------------------------- fontes
FONTES = WEB / 'fonts'


def fonte(arq, tam):
    chave = ('f', arq, tam)
    if chave not in _cache:
        _cache[chave] = ImageFont.truetype(str(FONTES / arq), tam)
    return _cache[chave]


ROTULO = lambda t: fonte('Silkscreen-Regular.ttf', t)
ROTULO_B = lambda t: fonte('Silkscreen-Bold.ttf', t)
TEXTO = lambda t: fonte('PixelifySans.ttf', t)


def texto(d, xy, s, f, cor, sombra=None, ancora='la'):
    d.fontmode = '1'  # sem anti-aliasing: pixels duros
    x, y = xy
    if sombra:
        d.text((x + PX, y + PX), s, font=f, fill=sombra, anchor=ancora)
    d.text((x, y), s, font=f, fill=cor, anchor=ancora)


# ---------------------------------------------------------------- molduras (pixel-base.css)
def px_box(d, x, y, w, h, fundo=PAPER):
    """Moldura simples: contorno ink de 3 px com cantos chanfrados."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=fundo)
    d.rectangle([x, y - PX, x + w - 1, y - 1], fill=INK)
    d.rectangle([x, y + h, x + w - 1, y + h + PX - 1], fill=INK)
    d.rectangle([x - PX, y, x - 1, y + h - 1], fill=INK)
    d.rectangle([x + w, y, x + w + PX - 1, y + h - 1], fill=INK)


def px_win(d, x, y, w, h):
    """Janela de RPG: contorno ink, filete paper, contorno interno ink-2, sombra paper-2."""
    px_box(d, x, y, w, h, PAPER)
    d.rectangle([x, y + h - 3 * PX, x + w - 1, y + h - 1], fill=PAPER2)
    d.rectangle([x + PX, y + PX, x + w - PX - 1, y + h - PX - 1], outline=INK2, width=PX)


# ---------------------------------------------------------------- cenario do titulo
def gerar_montanhas(base, amplitude, cor, cor_topo, semente, largura=480, altura=160):
    im = Image.new('RGBA', (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    colunas = largura // PX
    f1, f2, f3 = 1 + semente % 2, 3 + semente % 3, 7
    for c in range(colunas):
        t = c / colunas * math.pi * 2
        h = base + amplitude * (0.55 * math.sin(t * f1 + semente) + 0.3 * math.sin(t * f2 + semente * 2)
                                + 0.15 * math.sin(t * f3))
        hb = max(PX, round(h / PX) * PX)
        d.rectangle([c * PX, altura - hb, c * PX + PX - 1, altura - 1], fill=cor)
        d.rectangle([c * PX, altura - hb, c * PX + PX - 1, altura - hb + PX - 1], fill=cor_topo)
    return im


MONTANHAS = [  # (imagem, bottom, velocidade px/s)  -- mesmo config de pixel-ui.js
    (gerar_montanhas(70, 50, LILAC2, LILAC, 2), 66, 6),
    (gerar_montanhas(45, 40, INK2, LILAC2, 5), 24, 12),
    (gerar_montanhas(24, 18, INK, INK2, 9), 0, 21),
]
BRILHOS = [(60, 40), (180, 90), (300, 30), (420, 70), (560, 45), (700, 100), (820, 35),
           (900, 80), (120, 150), (640, 140), (760, 170), (240, 180)]
NUVENS = [(70, 4, 620, 14), (150, 3, 180, 10), (230, 5, 860, 18)]  # top, escala, x0, vel


def passo(t, fps=12):
    """Tempo quantizado: animacoes andam quadro a quadro, como steps() no CSS."""
    return math.floor(t * fps) / fps


def q(v):
    return int(round(v / PX) * PX)


def cenario(t):
    im = Image.new('RGBA', (LW, LH), LILAC2 + (255,))
    d = ImageDraw.Draw(im)
    # ceu em faixas solidas (style.css .ceu)
    for a, b, cor in [(0.34, 0.52, LILAC), (0.52, 0.64, ROSE), (0.64, 1.0, PEACH)]:
        d.rectangle([0, q(LH * a), LW, LH], fill=cor)
    ts = passo(t, 2)
    for i, (x, y) in enumerate(BRILHOS):
        fase = ((ts + i * 0.7) % 4) < 2  # cintilar 4s steps(2): 2 s aceso, 2 s fraco
        b = sprite('brilho', 3)
        if fase:
            im.alpha_composite(b, (x, y))
        else:
            fraco = b.copy()
            fraco.putalpha(b.getchannel('A').point(lambda a: a // 4))
            im.alpha_composite(fraco, (x, y))
    tq = passo(t, 10)
    for top, esc, x0, vel in NUVENS:
        n = sprite('nuvem', esc)
        x = q(x0 - vel * tq)
        while x < -n.width:
            x += LW + n.width
        im.alpha_composite(n, (x, top))
    for mont, bottom, vel in MONTANHAS:
        off = q(vel * tq) % mont.width
        y = LH - bottom - mont.height
        for x in range(-off, LW, mont.width):
            im.alpha_composite(mont, (x, y))
    return im


# ---------------------------------------------------------------- utilitarios de tempo
def entre(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def sai(p):  # ease-out com leve quique
    if p >= 1:
        return 1.0
    return 1 - (1 - p) ** 3 + 0.08 * math.sin(p * math.pi) * (1 - p)


def explosao(im, cx, cy, t0, t, n=8, raio=90):
    p = entre(passo(t), t0, t0 + 0.7)
    if p <= 0 or p >= 1:
        return
    for k in range(n):
        ang = k / n * 2 * math.pi + 0.3
        r = raio * (1 - (1 - p) ** 2)
        s = sprite('estrela', 2 if p < 0.6 else 1)
        im.alpha_composite(s, (q(cx + r * math.cos(ang) - s.width / 2),
                               q(cy + r * math.sin(ang) - s.height / 2)))


# ---------------------------------------------------------------- elementos
CW, CH = 198, 294
GAP = 45
CX0 = (LW - (3 * CW + 2 * GAP)) // 2
CY = 93
CARTA_T = [0.9, 1.5, 2.1]
SAIDA_T = 10.0


def carta(im, d, i, t):
    t_in = CARTA_T[i]
    if t < t_in:
        return
    x = CX0 + i * (CW + GAP)
    y = q(LH + 30 - (LH + 30 - CY) * sai(entre(passo(t), t_in, t_in + 0.5)))
    if t >= SAIDA_T:
        y += q((LH - CY + 30) * entre(passo(t), SAIDA_T + 0.12 * i, SAIDA_T + 0.12 * i + 0.45) ** 2)
    if y >= LH:
        return
    px_win(d, x, y, CW, CH)
    # janela do retrato
    rx, ry = x + 15, y + 15
    rw, rh = 168, 192
    d.rectangle([rx - PX, ry - PX, rx + rw + PX - 1, ry + rh + PX - 1], fill=INK)
    d.rectangle([rx, ry, rx + rw - 1, ry + rh - 1], fill=CORES_JOGADOR[i])
    # listras diagonais suaves no fundo do retrato (como o tile do fundo)
    clara = tuple(min(255, c + 22) for c in CORES_JOGADOR[i])
    for k in range(-rh, rw, 24):
        for j in range(0, rh, PX):
            xx = rx + k + j
            if rx <= xx < rx + rw - PX:
                d.rectangle([xx, ry + j, xx + PX - 1, ry + j + PX - 1], fill=clara)
    b = retrato(i, 5)
    pulo = PX if (int(t * 2) + i) % 2 else 0  # respira 3 px a cada 0,5 s
    im.alpha_composite(b, (rx + (rw - b.width) // 2, ry + rh - b.height - 3 - pulo))
    # rotulo P1/P2/P3
    tag = f'P{i + 1}'
    px_box(d, rx + 6, ry + 6, 42, 24, INK)
    texto(d, (rx + 27, ry + 18), tag, ROTULO_B(16), PAPER, ancora='mm')
    # nome
    texto(d, (x + CW // 2, ry + rh + 21), NOMES[i], ROTULO_B(24 if len(NOMES[i]) <= 8 else 16),
          INK, sombra=PEACH, ancora='mm')
    # barra de XP (estilo MedidorEnergia): 10 blocos
    by = ry + rh + 42
    texto(d, (x + 15, by + 9), 'XP', ROTULO_B(16), INK2, ancora='lm')
    bx, bw = x + 51, 10
    cheios = int(10 * entre(passo(t, 15), 3.0 + 0.25 * i, 4.6 + 0.25 * i))
    for k in range(10):
        cor = (BUTTER if k == 9 else MINT2) if k < cheios else PAPER2
        d.rectangle([bx + k * (bw + PX), by + 3, bx + k * (bw + PX) + bw - 1, by + 15], fill=cor)
        d.rectangle([bx + k * (bw + PX), by + 3, bx + k * (bw + PX) + bw - 1, by + 15], outline=INK, width=PX)
    # NV. MAX quando enche
    if cheios >= 10:
        tm = 4.6 + 0.25 * i
        if passo(t) >= tm + 0.1:
            fs = ROTULO_B(16)
            sw = int(d.textlength('NV.MAX', font=fs)) + 12
            sx = rx + rw - 6 - sw
            px_box(d, sx, ry + 6, sw, 24, BUTTER)
            texto(d, (sx + sw // 2, ry + 18), 'NV.MAX', fs, INK, ancora='mm')
        explosao(im, rx + rw - 40, ry + 18, tm, t, n=6, raio=45)
    # coracoes no canto inferior do retrato
    for k in range(3):
        if t >= t_in + 0.6 + 0.15 * k:
            im.alpha_composite(sprite('coracao', 3), (rx + 15, ry + 42 + k * 24))
    explosao(im, x + CW // 2, y + 100, t_in + 0.45, t)


def faixa_topo(im, d, t, s, t0, t1):
    if t < t0 or t >= t1 + 0.6:
        return
    f = ROTULO_B(24)
    w = int(d.textlength(s, font=f)) + 36
    y = q(-60 + 81 * sai(entre(passo(t), t0, t0 + 0.4)))
    if t >= t1:
        y -= q(90 * entre(passo(t), t1, t1 + 0.4))
    x = (LW - w) // 2
    px_box(d, x, y, w, 39, PAPER)
    texto(d, (LW // 2, y + 20), s, f, INK, ancora='mm')
    # cursores apontando para a faixa (pulam 3 px a cada 0,5 s)
    pul = PX if int(t * 2) % 2 else 0
    c = sprite('cursor', 3)
    im.alpha_composite(c, (x - 30 + pul, y + 9))
    im.alpha_composite(c.transpose(Image.FLIP_LEFT_RIGHT), (x + w + 15 - pul, y + 9))


def lumi(im, x, y, t, esc):
    piscar = (t % 2.6) < 0.15
    bob = PX if int(t * 2) % 2 else 0
    im.alpha_composite(sprite('lumi_pisca' if piscar else 'lumi', esc), (x, y - bob))


def dialogo(im, d, t):
    t0, t1 = 5.1, SAIDA_T
    if t < t0 or t > t1 + 0.6:
        return
    w, h = 690, 108
    x = (LW - w) // 2
    y = q(LH + 10 - (LH + 10 - 417) * sai(entre(passo(t), t0, t0 + 0.4)))
    if t >= t1:
        y += q(160 * entre(passo(t), t1 + 0.3, t1 + 0.7) ** 2)
    px_win(d, x, y, w, h)
    lumi(im, x + 18, y + 22, t, 4)
    texto(d, (x + 96, y + 21), 'LUMI', ROTULO_B(16), INK2)
    # fala atual com efeito de digitacao (<= 0,8 s por fala, como digitarTexto)
    fala, ti = (FALAS[0], 5.5) if t < 7.6 else (FALAS[1], 7.6)
    n = int(len(fala) * entre(passo(t, 30), ti, ti + 0.8))
    texto(d, (x + 96, y + 45), fala[:n], TEXTO(32), INK)
    if n == len(fala) and int(t) % 2 == 0:  # seta de "continua" a 0,5 Hz
        sx, sy = x + w - 33, y + h - 27
        d.polygon([(sx, sy), (sx + 12, sy), (sx + 6, sy + 6)], fill=INK2)


# placa do titulo (Lumi + LITERALMENTE + subtitulo), como na tela inicial do jogo
def placa(im, d, t):
    t0 = 10.7
    if t < t0:
        return
    f_logo, f_sub = ROTULO_B(48), TEXTO(24)
    tw = int(max(d.textlength('LITERALMENTE', font=f_logo), d.textlength('Treinamento de Compreensão', font=f_sub)))
    w = 21 + 80 + 21 + tw + 27
    h = 117
    x = (LW - w) // 2
    y = q(-h - 10 + (h + 10 + 51) * sai(entre(passo(t), t0, t0 + 0.5)))
    px_win(d, x, y, w, h)
    lumi(im, x + 21, y + 18, t, 5)
    texto(d, (x + 122, y + 18), 'LITERALMENTE', f_logo, INK, sombra=PEACH)
    texto(d, (x + 122, y + 72), 'Treinamento de Compreensão', f_sub, INK2)
    explosao(im, x + 60, y + 58, t0 + 0.45, t, n=10, raio=110)


def time_final(im, d, t):
    """Os tres bonecos em pe lado a lado, cada um solta um coracao."""
    gap = 75
    esc = 5
    bw = 24 * esc
    x0 = (LW - (3 * bw + 2 * gap)) // 2
    for i in range(3):
        ti = 11.4 + 0.3 * i
        if t < ti:
            continue
        b = retrato(i, esc)
        x = x0 + i * (bw + gap)
        chao = 477
        y = q(chao - b.height - (LH * (1 - sai(entre(passo(t), ti, ti + 0.4)))))
        pulo = PX if (int(t * 2) + i) % 2 else 0
        # sombra no chao
        d.rectangle([x + 12, chao - 3, x + bw - 13, chao + 2], fill=INK2)
        im.alpha_composite(b, (x, y - pulo))
        p = entre(passo(t), ti + 0.5, ti + 1.6)
        hx = x + bw // 2 - 10
        if 0 < p < 1:
            im.alpha_composite(sprite('coracao', 3), (hx, q(y - 6 - 30 * p)))
        elif p >= 1:
            im.alpha_composite(sprite('coracao', 3), (hx, y - 36 - pulo))


def despedida(im, d, t):
    t0 = 12.6
    if t < t0:
        return
    f = ROTULO_B(24)
    w = int(d.textlength(DESPEDIDA, font=f))
    y = 228
    px_box(d, LW // 2 - w // 2 - 18, y - 20, w + 36, 39, PAPER)
    texto(d, (LW // 2, y), DESPEDIDA, f, INK, ancora='mm')
    # setinhas alternam a cada 1 s (nada pisca mais rapido que 1 Hz)
    if int(t - t0) % 2 == 1:
        return
    c = sprite('cursor', 3)
    im.alpha_composite(c, (LW // 2 - w // 2 - 48, y - 11))
    im.alpha_composite(c.transpose(Image.FLIP_LEFT_RIGHT), (LW // 2 + w // 2 + 33, y - 11))


def quadro(t):
    im = cenario(t)
    d = ImageDraw.Draw(im)
    faixa_topo(im, d, t, 'NOSSA EQUIPE', 0.3, SAIDA_T)
    for i in range(3):
        carta(im, d, i, t)
    dialogo(im, d, t)
    placa(im, d, t)
    time_final(im, d, t)
    despedida(im, d, t)
    return im.convert('RGB')


def main():
    saida = AQUI / 'ending_literalmente.mp4'
    W, H = LW * ESCALA_SAIDA, LH * ESCALA_SAIDA
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-tune', 'animation',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(saida)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    chave = {int(s * FPS) for s in (0.5, 2.8, 5.0, 6.5, 8.6, 10.4, 12.0, 14.9)}
    if '--quadros' in sys.argv:
        (AQUI / 'quadros').mkdir(exist_ok=True)
    for n in range(int(DURACAO * FPS)):
        fr = quadro(n / FPS).resize((W, H), Image.NEAREST)
        if '--quadros' in sys.argv and n in chave:
            fr.save(AQUI / 'quadros' / f'q_{n / FPS:05.2f}.png')
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()
    print('ok ->', saida)


if __name__ == '__main__':
    main()
