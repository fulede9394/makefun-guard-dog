#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A flat-illustration night scene drawn with nothing but the standard
library: shapes are rasterised into an RGB buffer at double size,
averaged down for smooth edges, and packed into a PNG by hand.
The joke: the mighty guard dog is fast asleep, one paw curled
around a bribe cookie, while a raccoon tiptoes off with the
entire snack stash.
"""

import math
import os
import struct
import zlib

OUT_W = 1024
OUT_H = 1024
SS = 2  # supersampling factor
W = OUT_W * SS
H = OUT_H * SS

# --- palette -------------------------------------------------------------
SKY_TOP = (24, 28, 74)
SKY_BOT = (74, 52, 120)
MOON = (250, 238, 190)
MOON_SHADE = (232, 214, 158)
STAR = (255, 250, 220)
GROUND = (34, 92, 70)
GROUND_DARK = (24, 70, 54)
HOUSE = (176, 92, 58)
HOUSE_DARK = (140, 68, 42)
ROOF = (104, 52, 66)
DOORWAY = (38, 24, 34)
SIGN = (240, 214, 160)
SIGN_INK = (90, 48, 30)
DOG = (226, 170, 102)
DOG_LIGHT = (246, 210, 150)
DOG_DARK = (178, 118, 64)
EAR = (150, 92, 48)
NOSE = (52, 36, 40)
TONGUE = (240, 120, 140)
COLLAR = (200, 52, 64)
TAG = (250, 204, 84)
COOKIE = (214, 158, 92)
CHIP = (96, 58, 34)
COON = (128, 134, 150)
COON_LIGHT = (196, 200, 214)
COON_DARK = (66, 70, 88)
SACK = (150, 104, 62)
SACK_DARK = (118, 78, 44)
BAG_RED = (224, 64, 72)
BAG_BLUE = (64, 128, 224)
BAG_YEL = (250, 196, 60)
BAG_GRN = (72, 190, 110)
CANDY = (240, 110, 190)
WHITE = (255, 255, 255)
INK = (30, 26, 40)
ZZZ = (170, 210, 255)


class Canvas:
    """A plain RGB pixel buffer with a handful of shape painters."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def _set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def gradient_sky(self, top, bottom):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            rgb = bytes(int(top[c] + (bottom[c] - top[c]) * t)
                        for c in range(3))
            row = rgb * self.w
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = row

    def rect(self, x0, y0, x1, y1, rgb):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        seg = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(seg)] = seg

    def ellipse(self, cx, cy, rx, ry, rgb):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry) + 1
        for y in range(max(0, y0), min(self.h, y1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1:
                continue
            half = rx * math.sqrt(1 - dy * dy)
            self.rect(cx - half, y, cx + half, y + 1, rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def poly(self, pts, rgb):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1):
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1], y + 1, rgb)

    def thick_line(self, x1, y1, x2, y2, width, rgb):
        x1, y1, x2, y2 = x1 * SS, y1 * SS, x2 * SS, y2 * SS
        r = width * SS / 2
        steps = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for s in range(steps + 1):
            t = s / steps
            cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            self.rect(cx - r, cy - r, cx + r, cy + r, rgb)

    def arc(self, cx, cy, r, a0, a1, width, rgb):
        steps = 40
        prev = None
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, rgb)
            prev = p


# --- tiny 5x7 bitmap font (only the glyphs the scene needs) --------------
GLYPHS = {
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    " ": ["....."] * 7,
}


def draw_text(cv, text, x, y, scale, rgb):
    """Stamp text with its top-left corner at (x, y) in output coords."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch.upper(), GLYPHS[" "])
        for row, line in enumerate(glyph):
            for col, cell in enumerate(line):
                if cell == "#":
                    cv.rect((cx + col * scale) * SS, (y + row * scale) * SS,
                            (cx + (col + 1) * scale) * SS,
                            (y + (row + 1) * scale) * SS, rgb)
        cx += 6 * scale
    return cx - x


def snack_bag(cv, x, y, w, h, rgb, tilt=0):
    """A crinkly chip bag: body, sealed top, white label stripe."""
    dx = tilt
    cv.poly([(x, y + h), (x + dx, y), (x + w + dx, y), (x + w, y + h)], rgb)
    cv.poly([(x + dx, y), (x + w + dx, y),
             (x + w + dx - 4, y + 12), (x + dx + 4, y + 12)], WHITE)
    cv.ellipse(x + w / 2 + dx / 2, y + h * 0.58, w * 0.30, h * 0.22, WHITE)
    cv.circle(x + w / 2 + dx / 2, y + h * 0.58, min(w, h) * 0.13, BAG_YEL)


def cookie(cv, cx, cy, r):
    cv.circle(cx, cy, r, COOKIE)
    for ox, oy in [(-0.4, -0.3), (0.35, -0.45), (0.1, 0.15),
                   (-0.45, 0.4), (0.5, 0.35)]:
        cv.circle(cx + ox * r, cy + oy * r, r * 0.16, CHIP)


def paint_scene(cv):
    # sky, stars, moon
    cv.gradient_sky(SKY_TOP, SKY_BOT)
    seed = 1234567
    for _ in range(140):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = seed % 1000 + 12
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = seed % 430 + 16
        r = 2 + (seed >> 8) % 3
        cv.circle(sx, sy, r, STAR)
    cv.circle(856, 148, 86, MOON)
    cv.circle(824, 120, 16, MOON_SHADE)
    cv.circle(884, 176, 12, MOON_SHADE)
    cv.circle(862, 196, 9, MOON_SHADE)

    # ground
    cv.ellipse(512, 1150, 760, 330, GROUND)
    cv.ellipse(180, 1080, 420, 200, GROUND_DARK)
    cv.ellipse(880, 1100, 380, 190, GROUND_DARK)

    # doghouse (left)
    cv.rect(96 * SS, 470 * SS, 436 * SS, 800 * SS, HOUSE)
    for plank in range(1, 5):
        cv.rect((96 + plank * 68) * SS, 470 * SS,
                (100 + plank * 68) * SS, 800 * SS, HOUSE_DARK)
    cv.poly([(64, 486), (266, 300), (468, 486)], ROOF)
    cv.poly([(64, 486), (266, 300), (468, 486), (436, 486),
             (266, 336), (96, 486)], (84, 40, 54))
    # doorway arch
    cv.ellipse(266, 640, 92, 150, DOORWAY)
    cv.rect(174 * SS, 640 * SS, 358 * SS, 800 * SS, DOORWAY)
    # crooked GUARD DOG sign nailed to the roof
    cv.poly([(128, 420), (404, 392), (410, 452), (134, 480)], SIGN)
    draw_text(cv, "GUARD DOG", 152, 408, 4.6, SIGN_INK)

    # the stash still visible in the doorway, behind the sleeping dog
    snack_bag(cv, 196, 612, 66, 88, BAG_RED, tilt=-6)
    snack_bag(cv, 272, 626, 58, 76, BAG_BLUE, tilt=8)
    cookie(cv, 238, 716, 26)

    # ---- the mighty guard dog, fast asleep in front of the house ----
    # tail thumping in a dream
    cv.arc(196, 806, 66, math.radians(150), math.radians(215), 30, DOG_DARK)
    # body loaf
    cv.ellipse(330, 828, 196, 92, DOG)
    cv.ellipse(330, 862, 170, 62, DOG_LIGHT)
    # hind paw
    cv.ellipse(196, 884, 58, 30, DOG)
    cv.ellipse(178, 890, 30, 18, DOG_LIGHT)
    # front legs stretched out, head resting on them
    cv.ellipse(486, 884, 96, 30, DOG)
    cv.ellipse(556, 890, 34, 20, DOG_LIGHT)
    # head
    cv.circle(500, 782, 96, DOG)
    cv.ellipse(548, 822, 62, 44, DOG_LIGHT)          # muzzle
    cv.ellipse(596, 800, 24, 17, NOSE)               # nose
    cv.ellipse(566, 856, 20, 30, TONGUE)             # tongue lolling out
    # floppy ear draped over the top
    cv.ellipse(452, 726, 42, 78, EAR)
    cv.ellipse(452, 742, 26, 58, DOG_DARK)
    # closed, blissful eye
    cv.arc(522, 766, 24, math.radians(15), math.radians(165), 8, INK)
    # rosy cheek
    cv.ellipse(486, 812, 22, 13, (238, 150, 130))
    # collar + tag
    cv.arc(468, 812, 74, math.radians(40), math.radians(150), 22, COLLAR)
    cv.circle(452, 884, 17, TAG)
    # the bribe cookie, clutched in one paw like a teddy bear
    cookie(cv, 606, 884, 34)
    cv.ellipse(578, 862, 30, 20, DOG)
    # Zzz drifting up, clear of the sack
    draw_text(cv, "Z", 566, 628, 5, ZZZ)
    draw_text(cv, "Z", 598, 564, 7, ZZZ)
    draw_text(cv, "Z", 624, 472, 10, ZZZ)

    # ---- the raccoon, tiptoeing off with everything ----
    # ringed tail dragging low behind the getaway legs
    for i, (tx, ty, tr) in enumerate([(716, 912, 40), (672, 930, 35),
                                      (632, 940, 30), (598, 942, 24)]):
        cv.circle(tx, ty, tr, COON if i % 2 == 0 else COON_DARK)
    # legs mid-tiptoe
    cv.ellipse(792, 934, 26, 44, COON_DARK)
    cv.ellipse(792, 976, 34, 14, COON_DARK)
    cv.ellipse(872, 920, 26, 44, COON_DARK)
    cv.ellipse(886, 960, 34, 14, COON_DARK)
    # body leaning into the getaway
    cv.ellipse(836, 806, 92, 122, COON)
    cv.ellipse(852, 836, 58, 88, COON_LIGHT)
    # giant sack over the shoulder, snacks bursting out
    cv.ellipse(806, 560, 128, 142, SACK)
    cv.ellipse(770, 600, 84, 100, SACK_DARK)
    cv.poly([(748, 452), (864, 452), (838, 512), (774, 512)], SACK_DARK)
    snack_bag(cv, 700, 356, 78, 104, BAG_RED, tilt=-14)
    snack_bag(cv, 782, 330, 84, 112, BAG_YEL, tilt=6)
    snack_bag(cv, 858, 362, 72, 98, BAG_GRN, tilt=16)
    cookie(cv, 760, 420, 34)
    cv.circle(884, 428, 26, CANDY)
    cv.poly([(858, 428), (836, 410), (836, 446)], CANDY)
    cv.poly([(910, 428), (932, 410), (932, 446)], CANDY)
    draw_text(cv, "SNACKS", 716, 636, 4.4, (84, 54, 30))
    # arm gripping the sack knot
    cv.thick_line(884, 742, 828, 520, 34, COON)
    cv.circle(826, 514, 22, COON_DARK)
    # head with bandit mask, glancing back smugly
    cv.circle(896, 668, 66, COON)
    cv.poly([(852, 612), (872, 566), (896, 606)], COON_DARK)   # ears
    cv.poly([(922, 606), (950, 566), (962, 614)], COON_DARK)
    cv.ellipse(896, 706, 44, 32, COON_LIGHT)                   # muzzle
    cv.ellipse(896, 688, 15, 11, NOSE)
    cv.arc(896, 706, 20, math.radians(20), math.radians(160), 6, INK)
    cv.ellipse(896, 656, 62, 26, COON_DARK)                    # mask band
    cv.circle(872, 654, 13, WHITE)
    cv.circle(920, 654, 13, WHITE)
    cv.circle(866, 656, 6, INK)                                # eyes cut
    cv.circle(914, 656, 6, INK)                                # back at dog

    # motion lines + dropped-chip trail
    for mx, my, ln in [(622, 706, 58), (606, 760, 76), (626, 814, 50)]:
        cv.thick_line(mx, my, mx + ln, my, 9, (210, 220, 255))
    for cx, cy in [(640, 928), (700, 950), (756, 966)]:
        cv.ellipse(cx, cy, 17, 9, BAG_YEL)
        cv.ellipse(cx, cy, 10, 5, (222, 164, 40))

    # grass tufts
    for gx, gy in [(80, 920), (150, 962), (560, 968), (940, 900),
                   (980, 952), (60, 860)]:
        for lean in (-14, 0, 14):
            cv.thick_line(gx, gy, gx + lean, gy - 34, 7, GROUND_DARK)


def downsample(cv):
    """Average each 2x2 block down to the final 1024x1024 buffer."""
    out = bytearray(OUT_W * OUT_H * 3)
    src, sw = cv.px, cv.w
    for y in range(OUT_H):
        top = (2 * y) * sw * 3
        bot = (2 * y + 1) * sw * 3
        dst = y * OUT_W * 3
        for x in range(OUT_W):
            i = x * 6
            j = dst + x * 3
            for c in range(3):
                out[j + c] = (src[top + i + c] + src[top + i + 3 + c] +
                              src[bot + i + c] + src[bot + i + 3 + c]) // 4
    return out


def encode_png(rgb, width, height):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H)
    paint_scene(cv)
    png = encode_png(downsample(cv), OUT_W, OUT_H)
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.png"
        with open(target, "wb") as fh:
            fh.write(png)
    except OSError:
        os.makedirs("output", exist_ok=True)
        target = os.path.join("output", "entry.png")
        with open(target, "wb") as fh:
            fh.write(png)
    print(f"wrote {target} ({len(png)} bytes)")


if __name__ == "__main__":
    main()
