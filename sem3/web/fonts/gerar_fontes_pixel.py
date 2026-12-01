#!/usr/bin/env python3
"""
gerar_fontes_pixel.py - Gerador de fontes TrueType (.ttf) Pixel Art 16-bit (Zero Dependencias)
Gera duas fontes .ttf reais para uso 100% offline no LiteralMente 2.0:
1. PixelSNES-Regular.ttf - Fonte proporcional de dialogo estilo SNES/EarthBound com acentos PT-BR
2. PixelHUD-Bold.ttf     - Fonte compacta de HUD estilo arcade/Silkscreen para rotulos e numeros
"""

import os
import struct
import time

# =====================================================================
# Matrizes de glifos base (altura 10, largura variavel ate 8)
# '#' = pixel aceso, '.' = transparente
# =====================================================================
BASE_GLYPHS = {
    " ": ["..."] * 10,
    "!": [".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#.", "...", "...", "..."],
    '"': ["#.#", "#.#", "#.#", "...", "...", "...", "...", "...", "...", "..."],
    "#": [".#.#.", "#####", ".#.#.", ".#.#.", "#####", ".#.#.", ".....", ".....", ".....", "....."],
    "$": [".###.", "#.#.#", "#.#..", ".###.", "..#.#", "#.#.#", ".###.", "..#..", ".....", "....."],
    "%": ["##..#", "##.#.", "..#..", ".#...", "#..##", "#..##", ".....", ".....", ".....", "....."],
    "&": [".##..", "#..#.", ".##..", "#..#.", "#..#.", "#..#.", ".##.#", ".....", ".....", "....."],
    "'": [".#.", ".#.", "#..", "...", "...", "...", "...", "...", "...", "..."],
    "(": ["..#.", ".#..", ".#..", ".#..", ".#..", ".#..", "..#.", "....", "....", "...."],
    ")": [".#..", "..#.", "..#.", "..#.", "..#.", "..#.", ".#..", "....", "....", "...."],
    "*": [".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", ".....", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", ".....", ".....", "....."],
    ",": ["...", "...", "...", "...", "...", ".#.", ".#.", "#..", "...", "..."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": ["...", "...", "...", "...", "...", "...", ".#.", "...", "...", "..."],
    "/": ["....#", "...#.", "..#..", "..#..", ".#...", "#....", "#....", ".....", ".....", "....."],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "#.#.#", "##..#", ".###.", ".....", ".....", "....."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###.", ".....", ".....", "....."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####", ".....", ".....", "....."],
    "3": [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###.", ".....", ".....", "....."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#.", ".....", ".....", "....."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###.", ".....", ".....", "....."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", ".#...", ".#...", ".....", ".....", "....."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##..", ".....", ".....", "....."],
    ":": ["...", "...", ".#.", "...", "...", ".#.", "...", "...", "...", "..."],
    ";": ["...", "...", ".#.", "...", "...", ".#.", ".#.", "#..", "...", "..."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#.", ".....", ".....", "....."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", ".....", ".....", ".....", "....."],
    ">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#...", ".....", ".....", "....."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#..", ".....", ".....", "....."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###.", ".....", ".....", "....."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####.", ".....", ".....", "....."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###.", ".....", ".....", "....."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####.", ".....", ".....", "....."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####", ".....", ".....", "....."],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#....", ".....", ".....", "....."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", ".....", ".....", "....."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##..", ".....", ".....", "....."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#", ".....", ".....", "....."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####", ".....", ".....", "....."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#....", ".....", ".....", "....."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#", ".....", ".....", "....."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#", ".....", ".....", "....."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####.", ".....", ".....", "....."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", ".....", ".....", "....."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#..", ".....", ".....", "....."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#", ".....", ".....", "....."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#", ".....", ".....", "....."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", ".....", ".....", "....."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####", ".....", ".....", "....."],
    "[": [".###", ".#..", ".#..", ".#..", ".#..", ".#..", ".###", "....", "....", "...."],
    "\\": ["#....", ".#...", "..#..", "..#..", "...#.", "....#", "....#", ".....", ".....", "....."],
    "]": ["###.", "..#.", "..#.", "..#.", "..#.", "..#.", "###.", "....", "....", "...."],
    "^": ["..#..", ".#.#.", "#...#", ".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####", ".....", ".....", "....."],
    "b": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####.", ".....", ".....", "....."],
    "c": [".....", ".....", ".###.", "#...#", "#....", "#...#", ".###.", ".....", ".....", "....."],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####", ".....", ".....", "....."],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###.", ".....", ".....", "....."],
    "f": ["..##.", ".#...", "####.", ".#...", ".#...", ".#...", ".#...", ".....", ".....", "....."],
    "g": [".....", ".....", ".####", "#...#", "#...#", ".####", "....#", ".###.", ".....", "....."],
    "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###.", ".....", ".....", "....."],
    "j": ["...#.", ".....", "..##.", "...#.", "...#.", "...#.", "#..#.", ".##..", ".....", "....."],
    "k": ["#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#.", ".....", ".....", "....."],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", ".....", ".....", "....."],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#...#", ".....", ".....", "....."],
    "n": [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#", ".....", ".....", "....."],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###.", ".....", ".....", "....."],
    "p": [".....", ".....", "####.", "#...#", "#...#", "####.", "#....", "#....", ".....", "....."],
    "q": [".....", ".....", ".####", "#...#", "#...#", ".####", "....#", "....#", ".....", "....."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#....", ".....", ".....", "....."],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####.", ".....", ".....", "....."],
    "t": [".#...", ".#...", "####.", ".#...", ".#...", ".#..#", "..##.", ".....", ".....", "....."],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#...#", ".####", ".....", ".....", "....."],
    "v": [".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#..", ".....", ".....", "....."],
    "w": [".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#.", ".....", ".....", "....."],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", ".....", ".....", "....."],
    "y": [".....", ".....", "#...#", "#...#", "#...#", ".####", "....#", ".###.", ".....", "....."],
    "z": [".....", ".....", "#####", "...#.", "..#..", ".#...", "#####", ".....", ".....", "....."],
    "{": ["..##", ".#..", ".#..", "#...", ".#..", ".#..", "..##", "....", "....", "...."],
    "|": [".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "...", "...", "..."],
    "}": ["##..", "..#.", "..#.", "...#", "..#.", "..#.", "##..", "....", "....", "...."],
    "~": [".....", ".##.#", "#..##", ".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def add_accent(base_rows, accent_type, is_upper=False):
    """Adiciona acento pixelado sobre o glifo base."""
    w = len(base_rows[0])
    rows = [list(r) for r in base_rows]
    # Para maiusculas, deslocamos o corpo 2 linhas para baixo se necessario ou colocamos no topo
    if is_upper:
        rows = [["." for _ in range(w)] for _ in range(2)] + rows[:8]
    else:
        for y in range(2):
            rows[y] = ["." for _ in range(w)]

    mid = w // 2
    if accent_type == "acute":
        if mid + 1 < w:
            rows[0][mid + 1] = "#"
        rows[1][mid] = "#"
    elif accent_type == "grave":
        if mid - 1 >= 0:
            rows[0][mid - 1] = "#"
        rows[1][mid] = "#"
    elif accent_type == "circumflex":
        rows[0][mid] = "#"
        if mid - 1 >= 0:
            rows[1][mid - 1] = "#"
        if mid + 1 < w:
            rows[1][mid + 1] = "#"
    elif accent_type == "tilde":
        for x, ch in enumerate(".##.#"[:w]):
            if ch == "#":
                rows[0][x] = "#"
        for x, ch in enumerate("#..##"[:w]):
            if ch == "#":
                rows[1][x] = "#"
    elif accent_type == "umlaut":
        if mid - 1 >= 0:
            rows[1][mid - 1] = "#"
        if mid + 1 < w:
            rows[1][mid + 1] = "#"
    elif accent_type == "cedilla":
        rows = [list(r) for r in base_rows]
        rows[7][mid] = "#"
        rows[8][mid - 1 if mid > 0 else 0] = "#"
    return ["".join(r) for r in rows]


def build_charset(uppercase_only=False):
    glyphs = {}
    for ch, grid in BASE_GLYPHS.items():
        if uppercase_only and "a" <= ch <= "z":
            glyphs[ord(ch)] = BASE_GLYPHS[ch.upper()]
        else:
            glyphs[ord(ch)] = grid

    # Acentos PT-BR
    accent_specs = [
        ("á", "a", "acute"), ("à", "a", "grave"), ("â", "a", "circumflex"), ("ã", "a", "tilde"), ("ä", "a", "umlaut"),
        ("é", "e", "acute"), ("è", "e", "grave"), ("ê", "e", "circumflex"), ("ë", "e", "umlaut"),
        ("í", "i", "acute"), ("ì", "i", "grave"), ("î", "i", "circumflex"), ("ï", "i", "umlaut"),
        ("ó", "o", "acute"), ("ò", "o", "grave"), ("ô", "o", "circumflex"), ("õ", "o", "tilde"), ("ö", "o", "umlaut"),
        ("ú", "u", "acute"), ("ù", "u", "grave"), ("û", "u", "circumflex"), ("ü", "u", "umlaut"),
        ("ç", "c", "cedilla"), ("ñ", "n", "tilde"),
        ("Á", "A", "acute"), ("À", "A", "grave"), ("Â", "A", "circumflex"), ("Ã", "A", "tilde"), ("Ä", "A", "umlaut"),
        ("É", "E", "acute"), ("È", "E", "grave"), ("Ê", "E", "circumflex"), ("Ë", "E", "umlaut"),
        ("Í", "I", "acute"), ("Ì", "I", "grave"), ("Î", "I", "circumflex"), ("Ï", "I", "umlaut"),
        ("Ó", "O", "acute"), ("Ò", "O", "grave"), ("Ô", "O", "circumflex"), ("Õ", "O", "tilde"), ("Ö", "O", "umlaut"),
        ("Ú", "U", "acute"), ("Ù", "U", "grave"), ("Û", "U", "circumflex"), ("Ü", "U", "umlaut"),
        ("Ç", "C", "cedilla"), ("Ñ", "N", "tilde"),
    ]
    for ch, base, acc in accent_specs:
        src = base.upper() if uppercase_only else base
        is_up = src.isupper()
        glyphs[ord(ch)] = add_accent(BASE_GLYPHS[src], acc, is_upper=is_up)

    # Simbolos extras usados na UI e no relatorio
    extra = {
        0x00A0: BASE_GLYPHS[" "],
        0x00B0: [".##.", "#..#", "#..#", ".##.", "....", "....", "....", "....", "....", "...."],  # °
        0x00B7: ["...", "...", "...", ".#.", "...", "...", "...", "...", "...", "..."],  # ·
        0x00D7: [".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", ".....", ".....", ".....", "....."],  # ×
        0x2013: [".....", ".....", ".....", "#####", ".....", ".....", ".....", ".....", ".....", "....."],  # –
        0x2014: [".......", ".......", ".......", "#######", ".......", ".......", ".......", ".......", ".......", "......."],  # —
        0x2018: [".#.", "#..", "...", "...", "...", "...", "...", "...", "...", "..."],
        0x2019: [".#.", "..#", "...", "...", "...", "...", "...", "...", "...", "..."],
        0x201C: ["#.#", "#.#", "...", "...", "...", "...", "...", "...", "...", "..."],
        0x201D: ["#.#", "#.#", "...", "...", "...", "...", "...", "...", "...", "..."],
        0x2022: [".....", "..#..", ".###.", "..#..", ".....", ".....", ".....", ".....", ".....", "....."],  # •
        0x2026: [".......", ".......", ".......", ".......", ".......", ".......", "#..#..#", ".......", ".......", "......."],  # …
        0x2190: ["..#..", ".#...", "#####", ".#...", "..#..", ".....", ".....", ".....", ".....", "....."],  # ←
        0x2192: ["..#..", "...#.", "#####", "...#.", "..#..", ".....", ".....", ".....", ".....", "....."],  # →
        0x25B6: ["#....", "##...", "###..", "####.", "###..", "##...", "#....", ".....", ".....", "....."],  # ▶
        0x25C0: ["....#", "...##", "..###", ".####", "..###", "...##", "....#", ".....", ".....", "....."],  # ◀
        0x25B2: ["..#..", ".###.", "#####", "#####", ".....", ".....", ".....", ".....", ".....", "....."],  # ▲
        0x25BC: [".....", ".....", "#####", "#####", ".###.", "..#..", ".....", ".....", ".....", "....."],  # ▼
        0x25A0: ["#####", "#####", "#####", "#####", "#####", "#####", "#####", ".....", ".....", "....."],  # ■
        0x25A1: ["#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####", ".....", ".....", "....."],  # □
        0x25C6: ["..#..", ".###.", "#####", ".###.", "..#..", ".....", ".....", ".....", ".....", "....."],  # ◆
        0x25C7: ["..#..", ".#.#.", "#...#", ".#.#.", "..#..", ".....", ".....", ".....", ".....", "....."],  # ◇
        0x2605: ["..#..", ".###.", "#####", ".###.", ".#.#.", "#...#", ".....", ".....", ".....", "....."],  # ★
        0x2606: ["..#..", ".#.#.", "##.##", ".#.#.", ".#.#.", "#...#", ".....", ".....", ".....", "....."],  # ☆
        0x2665: [".#.#.", "#####", "#####", ".###.", "..#..", ".....", ".....", ".....", ".....", "....."],  # ♥
        0x2713: ["....#", "...#.", "..#..", "#.#..", ".#...", ".....", ".....", ".....", ".....", "....."],  # ✓
        0x2717: ["#...#", ".#.#.", "..#..", ".#.#.", "#...#", ".....", ".....", ".....", ".....", "....."],  # ✗
    }
    glyphs.update(extra)
    return glyphs


# =====================================================================
# Compilador TrueType (.ttf) minimalista a partir de matrizes de pixels
# =====================================================================
PIXEL_SIZE = 100  # 100 unidades por pixel -> EM = 1000
BASELINE_ROW = 6  # Linha 6 da matriz = baseline (y = 0)


def compile_glyph_record(grid):
    """Converte uma matriz de pixels em um registro binario da tabela 'glyf'."""
    contours = []
    for r, row in enumerate(grid):
        y0 = (BASELINE_ROW - r) * PIXEL_SIZE
        y1 = y0 + PIXEL_SIZE
        for c, ch in enumerate(row):
            if ch == "#":
                x0 = c * PIXEL_SIZE
                x1 = x0 + PIXEL_SIZE
                # Contorno horario no TrueType: (x0,y0) -> (x0,y1) -> (x1,y1) -> (x1,y0)
                contours.append([(x0, y0), (x0, y1), (x1, y1), (x1, y0)])

    advance = (len(grid[0]) + 1) * PIXEL_SIZE
    if not contours:
        return b"", advance, 0, (0, 0, 0, 0)

    all_x = [pt[0] for cnt in contours for pt in cnt]
    all_y = [pt[1] for cnt in contours for pt in cnt]
    xmin, xmax = min(all_x), max(all_x)
    ymin, ymax = min(all_y), max(all_y)

    num_contours = len(contours)
    end_pts = [4 * (i + 1) - 1 for i in range(num_contours)]
    total_pts = 4 * num_contours

    # Flags: bit 0 = on-curve (1)
    flags = bytes([0x01] * total_pts)

    xs, ys = [], []
    prev_x, prev_y = 0, 0
    for cnt in contours:
        for x, y in cnt:
            xs.append(x - prev_x)
            ys.append(y - prev_y)
            prev_x, prev_y = x, y

    header = struct.pack(">hhhhh", num_contours, xmin, ymin, xmax, ymax)
    end_pts_bin = struct.pack(f">{num_contours}H", *end_pts)
    instr_len = struct.pack(">H", 0)
    x_bin = struct.pack(f">{total_pts}h", *xs)
    y_bin = struct.pack(f">{total_pts}h", *ys)

    raw = header + end_pts_bin + instr_len + flags + x_bin + y_bin
    if len(raw) % 4 != 0:
        raw += b"\x00" * (4 - (len(raw) % 4))
    return raw, advance, xmin, (xmin, ymin, xmax, ymax)


def calc_checksum(data: bytes) -> int:
    if len(data) % 4 != 0:
        data += b"\x00" * (4 - (len(data) % 4))
    s = 0
    for (val,) in struct.iter_unpack(">I", data):
        s = (s + val) & 0xFFFFFFFF
    return s


def build_cmap_format4(code_to_gid: dict[int, int]) -> bytes:
    codes = sorted(code_to_gid.keys())
    segments = []
    for code in codes:
        gid = code_to_gid[code]
        delta = (gid - code) & 0xFFFF
        if segments and segments[-1][1] + 1 == code and segments[-1][2] == delta:
            segments[-1][1] = code
        else:
            segments.append([code, code, delta])
    segments.append([0xFFFF, 0xFFFF, 1])

    seg_count = len(segments)
    seg_count_x2 = seg_count * 2
    search_range = 2 * (1 << (seg_count.bit_length() - 1))
    entry_selector = (search_range // 2).bit_length() - 1
    range_shift = seg_count_x2 - search_range

    end_codes = struct.pack(f">{seg_count}H", *[s[1] for s in segments])
    start_codes = struct.pack(f">{seg_count}H", *[s[0] for s in segments])
    id_deltas = struct.pack(f">{seg_count}H", *[s[2] for s in segments])
    id_range_offsets = struct.pack(f">{seg_count}H", *([0] * seg_count))

    subtable_body = (
        end_codes
        + struct.pack(">H", 0)
        + start_codes
        + id_deltas
        + id_range_offsets
    )
    length = 14 + len(subtable_body)
    subtable = struct.pack(">HHHHHHH", 4, length, 0, seg_count_x2, search_range, entry_selector, range_shift) + subtable_body

    # cmap header: platform 0 (Unicode) and platform 3 (Windows Unicode BMP)
    cmap_header = struct.pack(
        ">HH HHII HHII",
        0, 2,
        0, 3, 20,
        3, 1, 20,
    )
    return cmap_header + subtable


def build_name_table(family: str, style: str, ps_name: str) -> bytes:
    records_str = [
        (0, "LiteralMente 2.0 - SIL OFL / Autoral"),
        (1, family),
        (2, style),
        (3, f"{ps_name}-1.0"),
        (4, f"{family} {style}"),
        (5, "Version 1.0"),
        (6, ps_name),
    ]
    name_records = []
    string_pool = bytearray()
    for name_id, text in records_str:
        # Platform 3 (Windows), Encoding 1 (UCS-2), Language 0x0409
        encoded = text.encode("utf-16-be")
        offset = len(string_pool)
        string_pool.extend(encoded)
        name_records.append(struct.pack(">HHHHHH", 3, 1, 0x0409, name_id, len(encoded), offset))

    count = len(name_records)
    string_offset = 6 + count * 12
    return struct.pack(">HHH", 0, count, string_offset) + b"".join(name_records) + bytes(string_pool)


def build_ttf(family: str, style: str, ps_name: str, glyphs_map: dict[int, list[str]], weight: int = 400) -> bytes:
    # Glyph 0 = .notdef (retangulo oco)
    notdef_grid = ["#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####", ".....", ".....", "....."]
    ordered_codes = sorted(glyphs_map.keys())

    glyf_chunks = []
    loca_offsets = [0]
    hmtx_entries = []
    bboxes = []
    max_contours = 0
    max_points = 0
    code_to_gid = {}

    all_grids = [(None, notdef_grid)] + [(c, glyphs_map[c]) for c in ordered_codes]
    for gid, (code, grid) in enumerate(all_grids):
        if code is not None:
            code_to_gid[code] = gid
        rec, adv, lsb, bbox = compile_glyph_record(grid)
        glyf_chunks.append(rec)
        loca_offsets.append(loca_offsets[-1] + len(rec))
        hmtx_entries.append((adv, lsb))
        if rec:
            bboxes.append(bbox)
            num_c = struct.unpack(">h", rec[:2])[0]
            max_contours = max(max_contours, num_c)
            max_points = max(max_points, num_c * 4)

    num_glyphs = len(all_grids)
    glyf_table = b"".join(glyf_chunks)
    loca_table = struct.pack(f">{num_glyphs + 1}I", *loca_offsets)
    hmtx_table = b"".join(struct.pack(">Hh", adv, lsb) for adv, lsb in hmtx_entries)

    xmin = min(b[0] for b in bboxes)
    ymin = min(b[1] for b in bboxes)
    xmax = max(b[2] for b in bboxes)
    ymax = max(b[3] for b in bboxes)
    adv_max = max(adv for adv, _ in hmtx_entries)

    ascent = 800
    descent = -200
    line_gap = 100

    head_table = struct.pack(
        ">IIIIHHQQhhhhHHhhh",
        0x00010000,  # version 1.0
        0x00010000,  # fontRevision
        0,           # checkSumAdjustment (preenchido ao final)
        0x5F0F3CF5,  # magicNumber
        0x000B,      # flags
        1000,        # unitsPerEm
        0, 0,        # created, modified
        xmin, ymin, xmax, ymax,
        1 if weight >= 700 else 0,  # macStyle
        8,           # lowestRecPPEM
        2,           # fontDirectionHint
        1,           # indexToLocFormat = 1 (long 32-bit offsets)
        0,           # glyphDataFormat
    )

    hhea_table = struct.pack(
        ">IhhhHhhhhhhHHHHH",
        0x00010000,
        ascent, descent, line_gap,
        adv_max, 0, 0, xmax,
        1, 0, 0, 0, 0, 0, 0,
        num_glyphs,
    )

    maxp_table = struct.pack(
        ">IHHHHHHHHHHHHHH",
        0x00010000,
        num_glyphs,
        max_points,
        max_contours,
        0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0,
    )

    os2_table = struct.pack(
        ">HhHHHhhhhhhhhhhh10sIIII4sHHHhhhHHII",
        1,           # version
        500,         # xAvgCharWidth
        weight,      # usWeightClass
        5,           # usWidthClass
        0,           # fsType (installable)
        600, 600, 0, -100, 600, 600, 0, 300, 50, 250, 0,
        b"\x02\x00\x05\x03\x00\x00\x00\x00\x00\x00",
        0x00000003, 0x00000000, 0x00000000, 0x00000000,
        b"LTRM",
        0x0020 if weight >= 700 else 0x0040,
        min(ordered_codes),
        min(0xFFFF, max(ordered_codes)),
        ascent, descent, line_gap,
        ascent, -descent,
        1, 1,
    )

    post_table = struct.pack(
        ">IIhhI",
        0x00030000,  # format 3.0 (no glyph names needed)
        0, -100, 50, 0,
    ) + struct.pack(">IIII", 0, 0, 0, 0)

    cmap_table = build_cmap_format4(code_to_gid)
    name_table = build_name_table(family, style, ps_name)

    tables = {
        b"OS/2": os2_table,
        b"cmap": cmap_table,
        b"glyf": glyf_table,
        b"head": head_table,
        b"hhea": hhea_table,
        b"hmtx": hmtx_table,
        b"loca": loca_table,
        b"maxp": maxp_table,
        b"name": name_table,
        b"post": post_table,
    }

    num_tables = len(tables)
    search_range = 16 * (1 << (num_tables.bit_length() - 1))
    entry_selector = (search_range // 16).bit_length() - 1
    range_shift = num_tables * 16 - search_range

    sfnt_header = struct.pack(">IHHHH", 0x00010000, num_tables, search_range, entry_selector, range_shift)

    offset = 12 + num_tables * 16
    dir_entries = []
    body_parts = []
    head_offset = 0

    for tag in sorted(tables.keys()):
        raw = tables[tag]
        if tag == b"head":
            head_offset = offset
        csum = calc_checksum(raw)
        length = len(raw)
        padded = raw + (b"\x00" * ((4 - (length % 4)) % 4))
        dir_entries.append(struct.pack(">4sIII", tag, csum, offset, length))
        body_parts.append(padded)
        offset += len(padded)

    font_bytes = bytearray(sfnt_header + b"".join(dir_entries) + b"".join(body_parts))
    total_csum = calc_checksum(bytes(font_bytes))
    adjustment = (0xB1B0AFBA - total_csum) & 0xFFFFFFFF
    struct.pack_into(">I", font_bytes, head_offset + 8, adjustment)
    return bytes(font_bytes)


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    snes_bytes = build_ttf("PixelSNES", "Regular", "PixelSNES-Regular", build_charset(uppercase_only=False), weight=400)
    hud_bytes = build_ttf("PixelHUD", "Bold", "PixelHUD-Bold", build_charset(uppercase_only=True), weight=700)

    p1 = os.path.join(out_dir, "PixelSNES-Regular.ttf")
    p2 = os.path.join(out_dir, "PixelHUD-Bold.ttf")
    with open(p1, "wb") as f:
        f.write(snes_bytes)
    with open(p2, "wb") as f:
        f.write(hud_bytes)
    print(f"Fontes geradas com sucesso:\n - {p1} ({len(snes_bytes)} bytes)\n - {p2} ({len(hud_bytes)} bytes)")


if __name__ == "__main__":
    main()
