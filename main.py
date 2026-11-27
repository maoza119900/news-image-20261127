#!/usr/bin/env python3
"""news-image-20261127: draw the front page of THE WORLD TODAY for
Friday 27 November 2026 as a 1024x1024 PNG.

Pure Python 3.13 standard library. Hand-rolled PNG encoder (CRC32 +
zlib), a framebuffer rasteriser and a 5x7 bitmap font. No network, no
clock, no randomness: two runs write byte-identical files.
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 243, 232)
INK = (26, 26, 26)
RED = (163, 22, 33)
BLUE = (31, 78, 121)
GOLD = (184, 134, 11)
BOXBG = (239, 232, 213)
GREY = (138, 133, 120)
SMOKE = (154, 149, 138)
BUILDING = (58, 58, 58)
FLAME = (208, 96, 0)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- font
# 5x7 bitmap font, '#' = on. Only uppercase + digits + punctuation:
# every string drawn is upper-cased first.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}
BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            buf[base], buf[base + 1], buf[base + 2] = color
            base += 3


def hline(x0, x1, y, color, thick=1):
    for t in range(thick):
        for x in range(x0, x1 + 1):
            set_px(x, y + t, color)


def vline(x, y0, y1, color, thick=1):
    for t in range(thick):
        for y in range(y0, y1 + 1):
            set_px(x + t, y, color)


def rect(x0, y0, x1, y1, color, thick=1):
    hline(x0, x1, y0, color, thick)
    hline(x0, x1, y1 - thick + 1, color, thick)
    vline(x0, y0, y1, color, thick)
    vline(x1 - thick + 1, y0, y1, color, thick)


def line(x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r:
                set_px(x, y, color)


def ring(cx, cy, r, color, thick=2):
    for y in range(cy - r - 1, cy + r + 2):
        for x in range(cx - r - 1, cx + r + 2):
            d2 = (x - cx) * (x - cx) + (y - cy) * (y - cy)
            if (r - thick) * (r - thick) <= d2 <= r * r:
                set_px(x, y, color)


# ---------------------------------------------------------------- text
def norm(s):
    return (s.replace("\u2014", "-").replace("\u2013", "-")
             .replace("\u2019", "'").replace("\u201c", '"')
             .replace("\u201d", '"').upper())


def text_w(s, scale):
    s = norm(s)
    return len(s) * 6 * scale - scale if s else 0


def draw_text(x, y, s, scale, color):
    s = norm(s)
    cx = x
    for ch in s:
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, color)
        cx += 6 * scale


def draw_text_c(cx, y, s, scale, color):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, color)


def draw_text_r(x1, y, s, scale, color):
    draw_text(x1 - text_w(s, scale), y, s, scale, color)


def wrap(s, max_w, scale):
    s = norm(s)
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(x, y, s, max_w, scale, color, lh=None):
    if lh is None:
        lh = 9 * scale
    for ln in wrap(s, max_w, scale):
        draw_text(x, y, ln, scale, color)
        y += lh
    return y


def draw_wrapped_c(cx, y, s, max_w, scale, color, lh=None):
    if lh is None:
        lh = 9 * scale
    for ln in wrap(s, max_w, scale):
        draw_text_c(cx, y, ln, scale, color)
        y += lh
    return y


# ---------------------------------------------------------------- PNG
def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- layout
def draw_page():
    fill_rect(0, 0, W - 1, H - 1, PAPER)
    rect(14, 14, 1009, 1009, INK, 3)
    rect(24, 24, 999, 999, INK, 1)

    # Masthead
    draw_text_c(512, 40, "THE WORLD TODAY", 8, INK)
    hline(40, 983, 116, INK, 2)

    # Dateline
    draw_text(40, 126, "FRIDAY, 27 NOVEMBER 2026", 2, INK)
    draw_text_r(983, 126, "ONE DAY \u00b7 ONE PAGE", 2, RED)
    hline(40, 983, 152, INK, 2)

    # Lead kicker + headline
    draw_text_c(512, 166, "NEW ZEALAND DECIDES - FINAL COUNT", 3, RED)
    draw_text_c(512, 202, "DEADLOCK IN WELLINGTON", 5, INK)
    draw_text_c(512, 247, "COALITION ONE SEAT SHORT", 5, INK)
    draw_text_c(512, 292, "AS FINAL COUNT TIES 65-65", 5, INK)

    # Scoreboard: 130 seats in three blocks, majority line at 66
    fill_rect(40, 348, 983, 478, BOXBG)
    rect(40, 348, 983, 478, INK, 2)
    draw_text(60, 360, "SEATS IN THE 130-SEAT PARLIAMENT", 2, INK)
    draw_text_r(963, 360, "66 = MAJORITY", 2, RED)
    bar_x0, bar_x1, bar_y, bar_h = 60, 963, 386, 30
    total_w = bar_x1 - bar_x0
    seg_right = int(total_w * 65 / 130)
    seg_left = int(total_w * 58 / 130)
    fill_rect(bar_x0, bar_y, bar_x0 + seg_right - 1, bar_y + bar_h - 1, RED)
    fill_rect(bar_x0 + seg_right, bar_y,
              bar_x0 + seg_right + seg_left - 1, bar_y + bar_h - 1, BLUE)
    fill_rect(bar_x0 + seg_right + seg_left, bar_y,
              bar_x1, bar_y + bar_h - 1, GOLD)
    rect(bar_x0, bar_y, bar_x1, bar_y + bar_h - 1, INK, 1)
    draw_text_c(bar_x0 + seg_right // 2, bar_y + 8, "RIGHT 65", 2, WHITE)
    draw_text_c(bar_x0 + seg_right + seg_left // 2, bar_y + 8, "LEFT 58",
                2, WHITE)
    draw_text_c(bar_x1 - (total_w - seg_right - seg_left) // 2, bar_y + 8,
                "7", 2, INK)
    # majority line at 66 seats, dashed
    maj_x = bar_x0 + int(total_w * 66 / 130)
    for yy in range(bar_y - 6, bar_y + bar_h + 6, 4):
        vline(maj_x, yy, min(yy + 1, bar_y + bar_h + 5), RED, 2)
    draw_text_c(512, 436, "ONE SEAT SHORT OF A MAJORITY", 3, INK)

    # Lead body
    draw_wrapped(40, 492,
                 "THE FINAL COUNT FROM THE 7 NOVEMBER ELECTION ERASED THE "
                 "GOVERNING BLOC'S SLIM LEAD. PRIME MINISTER CHRISTOPHER "
                 "LUXON NOW NEEDS THE SEVEN MPS OF THE NEW CENTRIST "
                 "OPPORTUNITY PARTY, LED BY QIULAE WONG, TO STAY IN POWER. "
                 "IF NO DEAL IS REACHED, NEW ZEALAND COULD VOTE AGAIN.",
                 944, 2, INK, lh=18)

    hline(40, 983, 566, INK, 2)

    # ---- middle band: three columns
    vline(350, 578, 750, GREY, 1)
    vline(666, 578, 750, GREY, 1)

    # Column 1: EU budget
    draw_text(40, 578, "EUROPE", 2, RED)
    draw_wrapped(40, 600, "EU LEADERS FAIL TO AGREE 1.582TN BUDGET",
                 304, 3, INK, lh=27)
    draw_wrapped(40, 682,
                 "NO DEAL IN BRUSSELS ON THE BUDGET OR A EUR 45BN UKRAINE "
                 "LOAN. TALKS RESUME 17-18 DECEMBER.",
                 304, 2, INK, lh=18)

    # Column 2: Gaza
    draw_text(356, 578, "MIDDLE EAST", 2, RED)
    draw_wrapped(356, 600, "GAZA STRIKES KILL 10 DESPITE CEASEFIRE",
                 304, 3, INK, lh=27)
    draw_wrapped(356, 682,
                 "STRIKES KILLED 10, INCLUDING A HAMAS DEPUTY MINISTER. "
                 "GAZA SAYS 19 DEAD IN 48 HOURS.",
                 304, 2, INK, lh=18)

    # Column 3: Kuwait + oil
    draw_text(672, 578, "THE GULF", 2, RED)
    draw_wrapped(672, 600, "DRONE KILLS TWO ITALIANS IN KUWAIT",
                 304, 3, INK, lh=27)
    draw_wrapped(672, 682,
                 "DRONE KILLS TWO ITALIANS IN KUWAIT. STRIKE ON ARAMCO'S "
                 "JAZAN REFINERY KILLS ONE WORKER.",
                 304, 2, INK, lh=18)

    hline(40, 983, 766, INK, 2)

    # ---- by the numbers
    rect(40, 778, 983, 870, INK, 2)
    draw_text(56, 788, "BY THE NUMBERS", 2, RED)
    cells = [
        ("65-65", "NZ SEATS TIED"),
        ("1.582TN", "EUR EU BUDGET"),
        ("19", "DEAD IN GAZA"),
        ("$84.38", "WTI CRUDE"),
        ("400,000", "JAZAN BPD"),
    ]
    for i, (val, lab) in enumerate(cells):
        cx = 40 + (i * 944 + 472) // 5
        draw_text_c(cx, 812, val, 3, INK)
        draw_text_c(cx, 840, lab, 2, INK)

    # ---- briefs strip
    draw_wrapped(40, 882,
                 "ALSO TODAY: DE COS TO LEAD THE ECB \u00b7 INDONESIA MINE "
                 "FLOOD TOLL 13 \u00b7 THANKSGIVING STORM BATTERS THE US "
                 "EAST COAST \u00b7 BLACK FRIDAY SHOPPERS BRACE FOR "
                 "INFLATION \u00b7 KIM CALLS FOR MORE WARHEADS \u00b7 TRUMP "
                 "TELLS PUTIN TO PULL BACK",
                 944, 2, INK, lh=18)

    hline(40, 983, 940, INK, 1)
    draw_text_c(512, 950,
                "SOURCES: REUTERS, AP, BBC - 27 NOVEMBER 2026 \u00b7 "
                "DRAWN BY CODE", 2, GREY)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw_page()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
