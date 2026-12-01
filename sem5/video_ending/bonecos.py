"""Bonecos chibi pixel art da equipe (24x36), na paleta do LiteralMente 2.0.

Desenhados com primitivas pixel a pixel (sem anti-aliasing) e contorno ink automatico,
no mesmo estilo dos sprites de web/js/sprites.js.
Saida: bonecos/p1.png, p2.png, p3.png e bonecos/preview.png
"""
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).parent
W, H = 24, 36

PAL = {
    'k': '#2B2140', 'K': '#4A3F6B', 'p': '#FFF6E5', 'P': '#F3E0C2',
    'l': '#C9B8E8', 'L': '#A595D1', 's': '#A8D8EA', 'm': '#B5E2C4',
    'M': '#6FB98F', 'y': '#FFE08A', 'o': '#FFC9A3', 'r': '#F6B5C6',
    'R': '#F08A8A', 'g': '#8FD19E', 'Y': '#F7D774', 'b': '#8FB8F0',
    'a': '#E9A982',  # sombra de pele (unico tom extra)
}


def c(x):
    h = PAL[x]
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


class Tela:
    def __init__(self):
        self.im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def r(self, x0, y0, x1, y1, cor):
        self.d.rectangle([x0, y0, x1, y1], fill=c(cor))

    def e(self, x0, y0, x1, y1, cor):
        self.d.ellipse([x0, y0, x1, y1], fill=c(cor))

    def p(self, pts, cor):
        for x, y in pts:
            self.im.putpixel((x, y), c(cor))

    def contorno(self):
        a = self.im.getchannel('A').load()
        px = self.im.load()
        borda = []
        for y in range(H):
            for x in range(W):
                if a[x, y]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < W and 0 <= yy < H and a[xx, yy]:
                        borda.append((x, y))
                        break
        for xy in borda:
            px[xy] = c('k')
        return self.im


def oculos(t, cor, reflexo=True):
    for x0 in (7, 13):
        t.p([(x0 + 1, 10), (x0 + 2, 10), (x0, 11), (x0 + 3, 11), (x0, 12), (x0 + 3, 12),
             (x0, 13), (x0 + 3, 13), (x0 + 1, 14), (x0 + 2, 14)], cor)
        if reflexo:
            t.p([(x0 + 1, 11)], 'p')
    t.p([(11, 11), (12, 11)], cor)


def corpo(t, camisa, calca, sapato='K', braco_dir=True):
    # pernas e sapatos
    t.r(8, 29, 11, 32, calca)
    t.r(12, 29, 15, 32, calca)
    t.r(7, 33, 11, 34, sapato)
    t.r(12, 33, 16, 34, sapato)
    t.p([(11, 30), (11, 31), (11, 32)], 'k')  # vao entre as pernas
    # tronco
    t.r(7, 19, 16, 28, camisa)
    # bracos (manga curta + pele)
    t.r(5, 20, 6, 22, camisa)
    t.r(5, 23, 6, 26, 'o')
    if braco_dir:
        t.r(17, 20, 18, 22, camisa)
        t.r(17, 23, 18, 26, 'o')


def rosto(t, sorriso=False, delineado=False):
    t.e(5, 5, 18, 19, 'o')
    t.p([(17, 12), (17, 13), (17, 14), (16, 16), (17, 15)], 'a')  # sombra lateral
    # olhos
    t.p([(9, 12), (9, 13), (14, 12), (14, 13)], 'k')
    if delineado:
        t.p([(8, 11), (15, 11)], 'k')
    # bochechas
    t.p([(7, 15), (16, 15)], 'r')
    if sorriso:
        t.p([(10, 16), (11, 17), (12, 17), (13, 16)], 'k')
        t.p([(11, 16), (12, 16)], 'p')
    else:
        t.p([(11, 16), (12, 16)], 'k')


def daniel():
    t = Tela()
    corpo(t, 'K', 'L')
    # cabelo curto
    t.e(4, 2, 19, 16, 'K')
    rosto(t)
    t.r(5, 4, 18, 7, 'K')               # franja
    t.p([(7, 8), (6, 8), (12, 8), (16, 8), (17, 8), (17, 9)], 'K')
    t.p([(8, 4), (9, 4), (10, 3)], 'L')  # brilho
    t.p([(4, 12), (4, 13), (19, 12), (19, 13)], 'o')  # orelhas
    oculos(t, 'k')
    t.p([(10, 15), (11, 15), (12, 15), (13, 15)], 'K')  # bigode
    t.p([(11, 16), (12, 16)], 'o')
    t.p([(11, 18), (12, 18)], 'K')                      # cavanhaque
    # controle do projeto na mao (botoes nas cores dos 4 botoes fisicos)
    t.r(7, 24, 16, 27, 'P')
    t.r(8, 24, 15, 26, 'p')
    t.p([(9, 25), (8, 25), (10, 25), (9, 24), (9, 26)], 'K')  # direcional
    t.p([(13, 24), (14, 25), (12, 25), (13, 26)], 'k')
    t.p([(13, 24)], 'Y'); t.p([(14, 25)], 'g'); t.p([(12, 25)], 'R'); t.p([(13, 26)], 'b')
    t.r(5, 25, 6, 27, 'o'); t.r(17, 25, 18, 27, 'o')
    return t.contorno()


def gabriela():
    t = Tela()
    t.r(4, 6, 19, 26, 'K')               # cabelo comprido atras
    corpo(t, 'K', 'P')
    t.r(7, 19, 16, 20, 'k')              # gola
    t.r(9, 19, 14, 21, 'o')              # pescoco/colo
    t.p([(9, 21), (10, 22), (13, 22), (14, 21)], 'Y')  # colar
    t.p([(11, 23), (12, 23), (11, 22), (12, 22), (11, 24), (12, 24)], 'Y')  # pingente
    t.r(4, 18, 6, 22, 'K')               # cabelo por cima dos ombros
    t.r(17, 18, 19, 22, 'K')
    t.r(5, 23, 6, 26, 'o'); t.r(17, 23, 18, 26, 'o')
    t.e(4, 3, 19, 18, 'K')
    rosto(t, delineado=True)
    t.e(4, 3, 19, 10, 'K')               # topo
    t.r(5, 7, 6, 17, 'K')                # mechas laterais na frente
    t.r(17, 7, 18, 17, 'K')
    t.p([(11, 5), (11, 6), (12, 6), (11, 7), (12, 8), (11, 8), (12, 7)], 'o')  # risca no meio
    t.p([(10, 8), (13, 8), (10, 9), (13, 9), (9, 9), (14, 9)], 'o')
    t.p([(8, 5), (9, 4), (15, 5)], 'L')  # brilho
    t.p([(12, 2), (12, 1), (13, 0), (11, 2)], 'K')  # fio em pe
    t.p([(11, 16), (12, 16)], 'R')       # labios
    return t.contorno()


def ana():
    t = Tela()
    t.r(4, 6, 19, 27, 'K')               # cabelo comprido atras
    # mochila colorida aparecendo atras
    t.r(2, 20, 4, 28, 'g')
    t.p([(3, 22), (2, 25), (3, 27)], 'R')
    t.p([(4, 24)], 'Y')
    corpo(t, 'K', 'b', braco_dir=False)
    t.r(9, 19, 14, 21, 'k')              # blusa por baixo do casaco
    t.r(10, 19, 13, 19, 'o')
    t.r(8, 28, 15, 28, 'k')              # cinto
    t.p([(11, 28), (12, 28)], 'p')       # fivela
    t.r(8, 20, 8, 27, 'R')               # alca da mochila
    t.r(4, 18, 6, 21, 'K')               # cabelo nos ombros
    t.r(17, 18, 18, 22, 'K')
    t.e(4, 3, 19, 18, 'K')
    rosto(t, sorriso=True)
    t.e(4, 3, 19, 9, 'K')
    t.r(5, 7, 6, 17, 'K')
    t.r(17, 7, 18, 17, 'K')
    t.p([(10, 7), (11, 7), (12, 8), (13, 8), (9, 8)], 'K')  # franja lateral
    t.p([(8, 5), (9, 4)], 'L')
    oculos(t, 'Y', reflexo=False)
    # braco direito levantado com "paz e amor"
    t.r(19, 18, 20, 21, 'K')
    t.r(20, 13, 21, 17, 'K')
    t.r(20, 10, 22, 12, 'o')
    t.p([(20, 8), (20, 9), (22, 8), (22, 9)], 'o')  # dois dedos
    return t.contorno()


def main():
    (AQUI / 'bonecos').mkdir(exist_ok=True)
    prev = Image.new('RGBA', (W * 3 + 16, H + 4), c('l'))
    for i, f in enumerate((daniel, gabriela, ana)):
        im = f()
        im.save(AQUI / 'bonecos' / f'p{i + 1}.png')
        prev.alpha_composite(im, (4 + i * (W + 4), 2))
    prev.resize((prev.width * 10, prev.height * 10), Image.NEAREST).save(AQUI / 'bonecos' / 'preview.png')


if __name__ == '__main__':
    main()
