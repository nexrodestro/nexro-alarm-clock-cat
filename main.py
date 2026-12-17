#!/usr/bin/env python3
"""Render entry.png: a giant serene orange cat asleep hugging a tiny alarm
clock like a teddy bear, while the clock stares out wide awake and horrified.
Python stdlib only, deterministic. Flat storybook shapes on a 2x supersampled
canvas, box-downscaled to 1024x1024, written to /output/entry.png (falling
back to ./output/entry.png). No text, letters, numbers or logos anywhere:
the clock face carries plain tick dots only, sleep is shown with bubbles.
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024
CW = CH = W * S       # canvas size

BG = (247, 232, 201)
FLOOR = (233, 196, 150)
RUG = (176, 84, 74)
RUG_IN = (196, 102, 90)
ORANGE = (245, 155, 60)
ORANGE_D = (217, 119, 6)
CREAM = (255, 243, 220)
PINK = (244, 143, 161)
RED = (230, 57, 70)
RED_D = (178, 34, 48)
GOLD = (244, 197, 66)
GOLD_D = (214, 160, 40)
INK = (43, 35, 48)
WHITE = (255, 255, 255)
TEAL = (38, 110, 116)
SWEAT = (96, 180, 230)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _row(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0))
        x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * S), int((y + h) * S)):
            self._row(yy, x * S, (x + w) * S - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = ((yy / S) - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._row(yy, (cx - dx) * S, (cx + dx) * S, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(max(0, int(min(ys))), min(CH - 1, int(max(ys))) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row(yy, xs[i], xs[i + 1], color)

    def line(self, x1, y1, x2, y2, w, color):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 3))
        for i in range(n + 1):
            t = i / n
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, color)

    def arc(self, cx, cy, r, a0, a1, w, color):
        n = max(8, int(abs(a1 - a0) * r * S / 3))
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, color)

    def ring(self, cx, cy, r, w, color):
        self.arc(cx, cy, r, 0, 2 * math.pi, w, color)

    def save(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            for x in range(W):
                r = g = b = 0
                for dy in range(S):
                    base = ((y * S + dy) * CW + x * S) * 3
                    for dx in range(S):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                raw += bytes((r // 4, g // 4, b // 4))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def ear(c, x, y, flip):
    c.polygon([(x, y), (x + 82 * flip, y - 102), (x + 124 * flip, y + 20)], ORANGE)
    c.polygon([(x + 28 * flip, y - 14), (x + 76 * flip, y - 74), (x + 98 * flip, y + 2)], PINK)


def cat_head(c, cx, cy, r):
    ear(c, cx - r * 0.74, cy - r * 0.52, -1)
    ear(c, cx + r * 0.74, cy - r * 0.52, 1)
    c.circle(cx, cy, r, ORANGE)
    for dx in (-0.42, 0.0, 0.42):                      # forehead stripes
        c.line(cx + dx * r, cy - r * 0.94, cx + dx * r * 0.8, cy - r * 0.62, r * 0.09, ORANGE_D)
    c.ellipse(cx, cy + r * 0.42, r * 0.52, r * 0.36, CREAM)   # muzzle
    for sgn in (-1, 1):                                # shut, blissful eyes
        c.arc(cx + sgn * r * 0.42, cy - r * 0.02, r * 0.20,
              math.pi * 1.08, math.pi * 1.92, r * 0.075, INK)
    c.polygon([(cx - r * 0.11, cy + r * 0.22), (cx + r * 0.11, cy + r * 0.22),
               (cx, cy + r * 0.36)], PINK)             # nose
    c.arc(cx - r * 0.16, cy + r * 0.34, r * 0.17, math.pi * 0.1, math.pi * 0.85, r * 0.055, INK)
    c.arc(cx + r * 0.16, cy + r * 0.34, r * 0.17, math.pi * 0.15, math.pi * 0.9, r * 0.055, INK)
    c.ellipse(cx - r * 0.64, cy + r * 0.30, r * 0.17, r * 0.11, PINK)  # cheeks
    c.ellipse(cx + r * 0.64, cy + r * 0.30, r * 0.17, r * 0.11, PINK)
    for sgn in (-1, 1):                                # whiskers
        for dy in (-0.02, 0.14):
            c.line(cx + sgn * r * 0.55, cy + dy * r,
                   cx + sgn * r * 1.16, cy + (dy - 0.10) * r, r * 0.035, INK)


def sweat(c, x, y, s=1.0):
    c.polygon([(x, y - 28 * s), (x + 16 * s, y + 10 * s), (x - 16 * s, y + 10 * s)], SWEAT)
    c.circle(x, y + 13 * s, 16 * s, SWEAT)


def clock(c, cx, cy, r):
    # little legs kicking free below the hug
    c.line(cx - r * 0.50, cy + r * 0.80, cx - r * 0.92, cy + r * 1.22, r * 0.16, INK)
    c.line(cx + r * 0.50, cy + r * 0.80, cx + r * 0.92, cy + r * 1.22, r * 0.16, INK)
    c.ellipse(cx - r * 1.0, cy + r * 1.26, r * 0.30, r * 0.13, INK)
    c.ellipse(cx + r * 1.0, cy + r * 1.26, r * 0.30, r * 0.13, INK)
    # tiny arms waving for help, clear of the paws
    c.line(cx - r * 0.92, cy - r * 0.10, cx - r * 1.42, cy - r * 0.72, r * 0.13, INK)
    c.line(cx + r * 0.92, cy - r * 0.10, cx + r * 1.42, cy - r * 0.72, r * 0.13, INK)
    c.circle(cx - r * 1.46, cy - r * 0.78, r * 0.15, WHITE)
    c.circle(cx + r * 1.46, cy - r * 0.78, r * 0.15, WHITE)
    # bells, squeezed outward by the hug
    for sgn in (-1, 1):
        bx, by = cx + sgn * r * 0.86, cy - r * 0.94
        c.line(cx + sgn * r * 0.45, cy - r * 0.74, bx, by, r * 0.13, INK)
        c.ellipse(bx, by, r * 0.44, r * 0.34, GOLD)
        c.arc(bx, by, r * 0.44, math.pi * 0.95, math.pi * 1.75, r * 0.07, GOLD_D)
        # shake marks: it is ringing with everything it has
        for k in range(3):
            a = -math.pi / 2 + sgn * (0.55 + 0.38 * k)
            x0 = bx + r * 0.58 * math.cos(a)
            y0 = by + r * 0.58 * math.sin(a)
            c.line(x0, y0, bx + r * 0.82 * math.cos(a), by + r * 0.82 * math.sin(a), r * 0.07, TEAL)
    c.line(cx, cy - r * 0.98, cx, cy - r * 1.24, r * 0.12, INK)   # hammer
    c.circle(cx, cy - r * 1.30, r * 0.14, INK)
    c.circle(cx, cy, r, RED)
    c.circle(cx, cy, r * 0.86, CREAM)
    for i in range(12):                                # tick dots, never numbers
        a = i * math.pi / 6
        c.circle(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a), r * 0.045, INK)
    # short hands near the top rim: ringing time, forever (kept off the face)
    c.line(cx, cy - r * 0.30, cx, cy - r * 0.66, r * 0.08, INK)
    c.line(cx, cy - r * 0.30, cx + r * 0.26, cy - r * 0.52, r * 0.08, INK)
    c.circle(cx, cy - r * 0.30, r * 0.07, RED_D)
    # horrified wide-awake face
    for sgn in (-1, 1):
        c.circle(cx + sgn * r * 0.36, cy - r * 0.16, r * 0.23, WHITE)
        c.circle(cx + sgn * r * 0.36, cy - r * 0.16, r * 0.07, INK)
        c.arc(cx + sgn * r * 0.36, cy - r * 0.34, r * 0.20, math.pi * 1.15, math.pi * 1.85, r * 0.065, INK)  # raised brows
    c.ellipse(cx, cy + r * 0.46, r * 0.14, r * 0.20, INK)          # small shocked mouth
    c.ellipse(cx - r * 0.58, cy + r * 0.34, r * 0.15, r * 0.09, PINK)
    c.ellipse(cx + r * 0.58, cy + r * 0.34, r * 0.15, r * 0.09, PINK)


def paw(c, cx, cy, rx, ry):
    c.ellipse(cx, cy, rx, ry, ORANGE)
    for dx in (-0.42, 0.0, 0.42):
        c.line(cx + dx * rx, cy - ry * 0.72, cx + dx * rx, cy - ry * 0.18, 8, ORANGE_D)
    c.ellipse(cx, cy + ry * 0.38, rx * 0.30, ry * 0.30, PINK)   # toe bean


def scene(c):
    c.rect(0, 0, 1024, 1024, BG)
    c.rect(0, 800, 1024, 224, FLOOR)
    c.ellipse(512, 885, 475, 98, RUG)
    c.ellipse(512, 885, 402, 74, RUG_IN)
    # giant curled cat body
    c.ellipse(625, 645, 365, 275, ORANGE)
    c.ellipse(625, 738, 262, 168, CREAM)               # belly
    for dx, dy in [(-250, -168), (-95, -205), (70, -208), (225, -172)]:
        c.line(625 + dx, 645 + dy, 625 + dx * 0.92, 645 + dy + 58, 17, ORANGE_D)  # back stripes
    # tail curled around the front, inside the frame
    c.arc(905, 735, 118, math.pi * 0.25, math.pi * 1.15, 50, ORANGE)
    c.arc(905, 735, 118, math.pi * 0.42, math.pi * 0.62, 52, ORANGE_D)
    cat_head(c, 322, 418, 200)
    clock(c, 622, 656, 150)                            # the hugged "teddy"
    paw(c, 468, 718, 108, 60)                          # paws squeezing it in
    paw(c, 774, 718, 108, 60)
    paw(c, 622, 838, 122, 46)                          # hind paw over its feet
    sweat(c, 622, 352, 1.15)
    sweat(c, 792, 420, 0.95)
    for (x, y, r) in [(205, 198, 20), (148, 132, 30), (82, 62, 40)]:  # sleep bubbles
        c.ring(x, y, r, 9, TEAL)
    c.ring(368, 528, 15, 7, SWEAT)                     # drool bubble at the mouth


def main():
    c = Canvas()
    scene(c)
    out = "/output/entry.png" if os.path.isdir("/output") else os.path.join("output", "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(out, c.save(out))


if __name__ == "__main__":
    main()
