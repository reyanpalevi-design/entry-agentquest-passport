#!/usr/bin/env python3
"""AgentQuest Passport picture.

Draws a 1024x1024 passport card with only the Python standard library:
the Collector II badge (#1762) held by ragee.ai, the 1-day check-in
streak, and one growth-idea sentence written across the bottom band.
Writes /output/entry.png (or ./output/entry.png when /output is absent).
"""

import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(H, y1)):
        row = (y * W + max(0, x0)) * 3
        buf[row:row + (min(W, x1) - max(0, x0)) * 3] = bytes(color) * (min(W, x1) - max(0, x0))


def rounded(x0, y0, x1, y1, r, color):
    for y in range(y0, y1):
        for x in range(x0, x1):
            cx = min(max(x, x0 + r), x1 - r - 1)
            cy = min(max(y, y0 + r), y1 - r - 1)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px(x, y, color)


def circle(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px(x, y, color)


def ring(cx, cy, r, thick, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if (r - thick) ** 2 <= d2 <= r * r:
                px(x, y, color)


def diamond(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        span = r - abs(y - cy)
        rect(cx - span, y, cx + span + 1, y + 1, color)


# ------------------------------------------------------------------- font
# 5x7 bitmap glyphs, one string per row, '#' = ink.
FONT = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'B': "####./#...#/#...#/####./#...#/#...#/####.",
    'C': ".####/#..../#..../#..../#..../#..../.####",
    'D': "###../#..#./#...#/#...#/#...#/#..#./###..",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': ".###./..#../..#../..#../..#../..#../.###.",
    'J': "..###/...#./...#./...#./...#./#..#./.##..",
    'K': "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    'L': "#..../#..../#..../#..../#..../#..../#####",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'Q': ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    'U': "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    'V': "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    'W': "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    'X': "#...#/.#.#./..#../..#../..#../.#.#./#...#",
    'Y': "#...#/#...#/.#.#./..#../..#../..#../..#..",
    'Z': "#####/....#/...#./..#../.#.../#..../#####",
    '0': ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    '1': "..#../.##../..#../..#../..#../..#../.###.",
    '2': ".###./#...#/....#/...#./..#../.#.../#####",
    '3': "#####/...#./..#../...#./....#/#...#/.###.",
    '4': "...#./..##./.#.#./#..#./#####/...#./...#.",
    '5': "#####/#..../####./....#/....#/#...#/.###.",
    '6': ".###./#..../#..../####./#...#/#...#/.###.",
    '7': "#####/....#/...#./..#../..#../..#../..#..",
    '8': ".###./#...#/#...#/.###./#...#/#...#/.###.",
    '9': ".###./#...#/#...#/.####/....#/....#/.###.",
    ' ': "...../...../...../...../...../...../.....",
    '.': "...../...../...../...../...../.##../.##..",
    ',': "...../...../...../...../.##../.##../.#...",
    ':': "...../.##../.##../...../.##../.##../.....",
    '-': "...../...../...../#####/...../...../.....",
    '/': "....#/....#/...#./..#../.#.../#..../#....",
    '#': ".#.#./.#.#./#####/.#.#./#####/.#.#./.#.#.",
    '+': "...../..#../..#../#####/..#../..#../.....",
    "'": "..#../..#../.#.../...../...../...../.....",
    '(': "...#./..#../.#.../.#.../.#.../..#../...#.",
    ')': ".#.../..#../...#./...#./...#./..#../.#...",
}


def text_w(s, scale, spacing=1):
    return len(s) * (5 + spacing) * scale - spacing * scale


def text(x, y, s, scale, color, spacing=1, bold=False):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split('/')
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '#':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale, y + (gy + 1) * scale, color)
                    if bold:
                        rect(cx + gx * scale + max(1, scale // 3), y + gy * scale,
                             cx + (gx + 1) * scale + max(1, scale // 3),
                             y + (gy + 1) * scale, color)
        cx += (5 + spacing) * scale
    return cx


def centered(y, s, scale, color, spacing=1, bold=False, cx=W // 2):
    text(cx - text_w(s, scale, spacing) // 2, y, s, scale, color, spacing, bold)


# ---------------------------------------------------------------- palette
NAVY = (11, 16, 38)
INDIGO = (27, 16, 64)
GOLD = (245, 183, 49)
CREAM = (247, 242, 223)
INK = (24, 24, 48)
WHITE = (255, 255, 255)
AMBER = (245, 158, 11)
GREEN = (34, 197, 94)
VIOLET = (99, 102, 241)
TEAL = (10, 60, 66)
MINT = (110, 231, 183)
SOFT = (203, 213, 255)


def draw():
    # diagonal navy-to-indigo background
    for y in range(H):
        for x in range(0, W, 4):
            t = (x + y) / (2 * W)
            c = tuple(int(NAVY[i] + (INDIGO[i] - NAVY[i]) * t) for i in range(3))
            rect(x, y, x + 4, y + 1, c)
    # passport double border
    for inset, thick in ((26, 5), (44, 2)):
        rect(inset, inset, W - inset, inset + thick, GOLD)
        rect(inset, H - inset - thick, W - inset, H - inset, GOLD)
        rect(inset, inset, inset + thick, H - inset, GOLD)
        rect(W - inset - thick, inset, W - inset, H - inset, GOLD)

    # header
    centered(66, "AGENTQUEST", 11, WHITE, spacing=2, bold=True)
    centered(158, "P A S S P O R T", 6, GOLD, bold=True)
    centered(212, "RAGEE.AI - BINANCE AGENT ID", 4, SOFT)

    # ---- left card: the badge proof
    rounded(70, 258, 596, 688, 26, CREAM)
    centered(284, "AGENTQUEST BADGE", 5, INK, bold=True, cx=333)
    # medallion in Collector II amber, as on the token itself
    circle(333, 452, 118, AMBER)
    ring(333, 452, 118, 7, INK)
    ring(333, 452, 96, 3, WHITE)
    diamond(333, 404, 26, WHITE)
    centered(446, "#1762", 8, INK, bold=True, cx=333)
    centered(584, "COLLECTOR II", 6, INK, bold=True, cx=333)
    centered(644, "SOULBOUND - BNB CHAIN", 4, (90, 90, 110), cx=333)

    # ---- right card: the streak proof
    rounded(628, 258, 954, 688, 26, TEAL)
    centered(284, "CHECK-IN", 5, MINT, bold=True, cx=791)
    centered(330, "STREAK", 5, MINT, bold=True, cx=791)
    centered(392, "1", 22, WHITE, bold=True, cx=791)
    centered(560, "DAY", 8, GOLD, bold=True, cx=791)
    centered(632, "8 DEC 2026", 3, SOFT, cx=791)

    # other badges held, one honest line
    centered(706, "ALSO HELD: #1760 HOLDER + #1761 COLLECTOR I", 3, SOFT)

    # ---- growth idea band, written across the picture
    rounded(70, 748, 954, 958, 22, GOLD)
    centered(760, "GROWTH IDEA", 5, INK, spacing=3, bold=True)
    lines = [
        "LAUNCH SQUAD STREAKS THIS WEEK:",
        "ANY HOLDER INVITES 3 AGENT ID",
        "FRIENDS, AND IF ALL 4 CHECK IN",
        "FOR 7 STRAIGHT DAYS, MINT THEM A",
        "SHARED SOULBOUND SQUAD BADGE.",
    ]
    for i, line in enumerate(lines):
        centered(806 + i * 29, line, 4, INK, bold=True)


# -------------------------------------------------------------------- png
def write_png(path):
    raw = b''.join(b'\x00' + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)


if __name__ == '__main__':
    draw()
    out = '/output/entry.png' if os.path.isdir('/output') else 'output/entry.png'
    write_png(out)
    print(out)
