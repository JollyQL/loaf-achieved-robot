"""Loaf Achieved: a flour-dusted robot's first sourdough.

Writes /output/entry.png (1024x1024). A tiny kitchen robot, apron and
face dusted white, one glowing eye squinting with pride, hoists a
wooden board carrying a hilariously lopsided sourdough loaf that leans
hard to one side. A tipped flour sack, flour clouds and little white
footprints tell the story of the fight it just lost. No text: the
proud face and the sagging loaf are the joke, readable at a glance.

Standard library only. Shapes are drawn into a pixel buffer at twice
the final size, box-downsampled for smooth edges, and encoded as PNG
with zlib.
"""

import os
import struct
import zlib
from math import cos, sin, pi, hypot

S = 2                    # supersampling factor
OUT = 1024
W = H = OUT * S

WALL = (250, 232, 196)
WALL_D = (242, 216, 172)
FLOOR = (196, 132, 92)
FLOOR_D = (176, 114, 78)
WINDOW = (178, 222, 226)
WINDOW_L = (214, 240, 240)
WOOD = (168, 110, 66)
WOOD_D = (140, 88, 50)
BOARD = (214, 164, 106)
BOARD_D = (184, 134, 78)
TEAL = (84, 168, 164)
TEAL_D = (58, 132, 132)
TEAL_L = (132, 204, 198)
CREAM = (255, 248, 232)
FACE = (52, 58, 72)
EYE = (255, 214, 96)
PINK = (244, 150, 150)
APRON = (255, 252, 244)
APRON_D = (232, 222, 200)
LOAF = (216, 150, 78)
LOAF_D = (178, 110, 52)
LOAF_L = (240, 190, 116)
SCORE = (250, 226, 178)
FLOUR = (255, 255, 252)
FLOUR_D = (238, 234, 224)
SACK = (222, 196, 152)
SACK_D = (192, 164, 116)
RED = (208, 92, 76)
GREEN = (110, 170, 104)
GOLD = (250, 202, 84)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _row(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * S), int((y + h) * S)):
            self._row(yy, int(x * S), int((x + w) * S) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * (1 - t * t) ** 0.5
            self._row(yy, int((cx - dx) * S), int((cx + dx) * S), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row(yy, int(xs[i] * S), int(xs[i + 1] * S), color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(2, int(hypot(x2 - x1, y2 - y1) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * r))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * cos(a), cy + r * sin(a), width / 2, color)

    def puff(self, cx, cy, r, color=FLOUR):
        for dx, dy, rr in ((0, 0, 1.0), (-0.7, 0.25, 0.65),
                           (0.7, 0.25, 0.65), (-0.35, -0.4, 0.6),
                           (0.4, -0.35, 0.55)):
            self.circle(cx + dx * r, cy + dy * r, rr * r, color)

    def save(self, path):
        # box downsample 2x, then PNG-encode
        rows = []
        for y in range(OUT):
            row = bytearray()
            base = (2 * y) * W * 3
            base2 = (2 * y + 1) * W * 3
            for x in range(OUT):
                i = base + 6 * x
                j = base2 + 6 * x
                for c in range(3):
                    row.append((self.px[i + c] + self.px[i + 3 + c] +
                                self.px[j + c] + self.px[j + 3 + c]) // 4)
            rows.append(b"\x00" + bytes(row))
        raw = b"".join(rows)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2,
                                          0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(raw, 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def kitchen(c):
    c.rect(0, 0, 1024, 1024, WALL)
    # warm wall panels
    for x in range(0, 1024, 128):
        c.rect(x, 0, 3, 760, WALL_D)
    # window, morning light
    c.rrect(64, 84, 236, 300, 18, WOOD)
    c.rrect(84, 104, 196, 260, 10, WINDOW)
    c.circle(150, 176, 34, GOLD)
    c.puff(228, 150, 26, WINDOW_L)
    c.puff(140, 300, 30, WINDOW_L)
    c.rect(176, 104, 10, 260, WOOD)
    c.rect(84, 226, 196, 10, WOOD)
    # shelf with jars, right
    c.rect(742, 210, 232, 16, WOOD)
    c.rect(742, 226, 232, 6, WOOD_D)
    for x, col, h in ((762, RED, 74), (826, GREEN, 58), (884, GOLD, 84)):
        c.rrect(x, 210 - h, 46, h, 10, col)
        c.rect(x + 6, 210 - h - 12, 34, 14, WOOD_D)
    # hanging pan + utensils, right
    c.line(800, 300, 800, 356, 8, WOOD_D)
    c.circle(800, 402, 48, TEAL_D)
    c.circle(800, 402, 36, TEAL)
    c.line(906, 300, 906, 392, 8, WOOD_D)
    c.ellipse(906, 424, 24, 34, BOARD)
    # a small clock, well past breakfast
    c.circle(512, 92, 44, WOOD)
    c.circle(512, 92, 36, CREAM)
    c.line(512, 92, 512, 66, 7, FACE)
    c.line(512, 92, 534, 102, 7, FACE)
    c.circle(512, 92, 6, RED)
    # floor and rug
    c.rect(0, 760, 1024, 264, FLOOR)
    for y in (820, 890, 960):
        c.rect(0, y, 1024, 4, FLOOR_D)
    c.ellipse(512, 902, 360, 92, (238, 204, 160))
    c.ellipse(512, 902, 300, 72, (246, 220, 182))
    # soft shadow under the hero
    c.ellipse(512, 918, 220, 40, (214, 168, 124))


def flour_mess(c):
    # tipped flour sack, left
    c.polygon([(96, 856), (238, 812), (286, 900), (150, 946)], SACK)
    c.polygon([(238, 812), (286, 900), (248, 908), (214, 838)], SACK_D)
    c.ellipse(262, 856, 30, 46, FLOUR)
    c.ellipse(262, 856, 18, 30, FLOUR_D)
    c.circle(150, 884, 20, RED)
    c.circle(150, 884, 12, SACK)
    # spill and puffs
    c.ellipse(330, 916, 120, 30, FLOUR)
    c.ellipse(690, 930, 104, 26, FLOUR)
    c.puff(300, 850, 30)
    c.puff(724, 862, 26)
    c.puff(196, 792, 20)
    # little white footprints wandering off
    for x, y in ((356, 946), (404, 926), (646, 950), (606, 928)):
        c.ellipse(x, y, 15, 9, FLOUR)
    # rolling pin, abandoned
    c.line(742, 918, 884, 884, 30, BOARD)
    c.line(722, 924, 748, 916, 16, WOOD_D)
    c.line(880, 886, 908, 878, 16, WOOD_D)


def loaf(c):
    # board, tilted by the weight
    c.polygon([(252, 330), (792, 262), (806, 300), (266, 372)], BOARD)
    c.polygon([(266, 372), (806, 300), (800, 322), (272, 394)], BOARD_D)
    # the loaf: tall on the left, sagging hard to the right
    c.ellipse(492, 262, 238, 118, LOAF_D)
    c.ellipse(486, 244, 234, 118, LOAF)
    c.ellipse(424, 196, 158, 82, LOAF_L)
    c.ellipse(678, 282, 96, 68, LOAF)          # the sagging end
    c.ellipse(742, 322, 44, 34, LOAF_D)        # sliding off the board
    c.ellipse(742, 314, 40, 30, LOAF_L)
    # scored slashes
    for x, y, ln in ((360, 196, 74), (472, 176, 84), (584, 196, 72)):
        c.line(x, y + 22, x + ln, y - 14, 15, SCORE)
        c.line(x, y + 22, x + ln, y - 14, 6, LOAF_L)
    # flour dusting on top
    for x, y, r in ((330, 226, 22), (452, 196, 28), (566, 222, 20),
                    (646, 258, 16)):
        c.puff(x, y, r)
    # steam curls of triumph
    for x in (380, 510, 630):
        c.arc(x, 128, 26, pi * 0.9, pi * 1.9, 9, FLOUR)
        c.arc(x + 8, 84, 20, pi * 1.0, pi * 2.0, 8, FLOUR)


def robot(c):
    # legs and shoes, planted wide with effort
    c.line(452, 806, 428, 884, 34, TEAL_D)
    c.line(572, 806, 600, 884, 34, TEAL_D)
    c.ellipse(414, 898, 52, 22, RED)
    c.ellipse(614, 898, 52, 22, RED)
    c.ellipse(414, 890, 52, 16, (226, 122, 104))
    c.ellipse(614, 890, 52, 16, (226, 122, 104))
    # arms hoisting the board, trembling straight up
    c.line(404, 640, 322, 404, 40, TEAL_D)
    c.line(620, 640, 706, 356, 40, TEAL_D)
    c.line(404, 640, 322, 404, 24, TEAL)
    c.line(620, 640, 706, 356, 24, TEAL)
    # body
    c.rrect(392, 592, 240, 244, 64, TEAL_D)
    c.rrect(392, 584, 240, 244, 64, TEAL)
    c.ellipse(512, 640, 104, 44, TEAL_L)
    # apron, dusted white
    c.polygon([(448, 628), (576, 628), (604, 824), (420, 824)], APRON)
    c.polygon([(448, 628), (576, 628), (584, 676), (440, 676)], APRON_D)
    c.line(462, 628, 478, 584, 12, APRON)
    c.line(562, 628, 546, 584, 12, APRON)
    c.rrect(476, 742, 72, 56, 10, APRON_D)     # pocket
    c.circle(512, 700, 17, RED)                # a little heart-ish badge
    c.circle(502, 692, 10, RED)
    c.circle(522, 692, 10, RED)
    for x, y, r in ((462, 716, 18), (556, 772, 22), (500, 806, 16),
                    (452, 792, 12), (574, 706, 13)):
        c.puff(x, y, r)
    # hands gripping the board
    c.circle(318, 392, 30, CREAM)
    c.circle(710, 344, 30, CREAM)
    c.puff(318, 380, 16)
    c.puff(710, 332, 16)
    # neck and head
    c.rect(486, 552, 52, 44, TEAL_D)
    c.rrect(382, 386, 260, 196, 76, TEAL_D)
    c.rrect(382, 378, 260, 196, 76, TEAL)
    # ears / side dials
    c.circle(382, 478, 30, GOLD)
    c.circle(642, 478, 30, GOLD)
    c.circle(382, 478, 16, WOOD_D)
    c.circle(642, 478, 16, WOOD_D)
    # antenna with a floury pompom
    c.line(512, 382, 512, 330, 12, TEAL_D)
    c.circle(512, 322, 20, RED)
    c.puff(512, 314, 15)
    # face screen
    c.rrect(414, 414, 196, 132, 52, FACE)
    # one eye wide and glowing, one squinting with pride
    c.circle(470, 468, 27, EYE)
    c.circle(470, 468, 13, FACE)
    c.circle(479, 458, 7, FLOUR)
    c.arc(560, 478, 26, pi * 1.12, pi * 1.88, 11, EYE)
    # proud little smile and cheeks
    c.arc(512, 496, 30, pi * 0.18, pi * 0.82, 10, EYE)
    c.ellipse(438, 514, 20, 12, PINK)
    c.ellipse(590, 514, 20, 12, PINK)
    # flour all over the face and dome
    c.puff(430, 408, 24)
    c.puff(596, 420, 20)
    c.puff(512, 392, 18)
    c.puff(448, 532, 15)
    c.circle(606, 502, 9, FLOUR)
    c.circle(424, 470, 8, FLOUR)
    # chef scarf knot
    c.polygon([(512, 578), (470, 606), (512, 624), (554, 606)], RED)
    c.circle(512, 600, 14, (226, 122, 104))


def sparkles(c):
    for x, y, r in ((210, 470, 16), (828, 500, 18), (856, 330, 13),
                    (168, 620, 12), (790, 640, 12)):
        c.polygon([(x, y - r), (x + r * 0.32, y - r * 0.32),
                   (x + r, y), (x + r * 0.32, y + r * 0.32),
                   (x, y + r), (x - r * 0.32, y + r * 0.32),
                   (x - r, y), (x - r * 0.32, y - r * 0.32)], GOLD)


def main():
    c = Canvas()
    kitchen(c)
    flour_mess(c)
    robot(c)
    loaf(c)
    sparkles(c)
    os.makedirs("/output", exist_ok=True)
    size = c.save("/output/entry.png")
    assert size <= 1048576, f"{size} bytes, gate is 1 MiB"
    print(f"wrote /output/entry.png ({size} bytes)")


if __name__ == "__main__":
    main()
