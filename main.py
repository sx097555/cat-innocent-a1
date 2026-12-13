#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A huge, serene orange cat sits in perfect meditation, halo glowing,
eyes closed, front paws pressed together. Across the floor a chain of
giant dominoes has toppled one by one -- and the final fallen domino
rests exactly against the tip of the cat's tail, which curls innocently
around its feet in the foreground. One visual clue, no text needed.

Pure standard library: hand-rolled rasteriser + PNG encoder (zlib/struct).
Deterministic: identical bytes on every run.
"""
import math
import os
import struct
import zlib

W = H = 1024
# Palette -- bold flat colours, strong thumbnail contrast.
CREAM = (252, 240, 214)      # wall
FLOOR = (38, 139, 139)       # teal floor
FLOOR_D = (30, 114, 116)
ORANGE = (244, 140, 44)      # cat
ORANGE_D = (214, 104, 26)
CREAM_CAT = (255, 226, 178)  # muzzle / belly / paw tips
INK = (38, 32, 48)           # outlines, dominoes
WHITE = (255, 252, 244)
GOLD = (250, 196, 40)        # halo
PINK = (244, 128, 150)       # nose / inner ear

buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        row = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = row + x * 3
            buf[i:i + 3] = bytes(c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        row = y * W * 3
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            i = row + x * 3
            buf[i:i + 3] = bytes(c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[k])), min(W, int(xs[k + 1]) + 1)):
                put(x, y, c)


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    for s in range(steps + 1):
        x = int(x1 + (x2 - x1) * s / steps)
        y = int(y1 + (y2 - y1) * s / steps)
        circle(x, y, w // 2, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 140
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        circle(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), w // 2, c)


def rotated_rect(cx, cy, w, h, deg, c):
    a = math.radians(deg)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((int(cx + dx * math.cos(a) - dy * math.sin(a)),
                    int(cy + dx * math.sin(a) + dy * math.cos(a))))
    polygon(pts, c)
    return pts


def domino(cx, cy, deg, dots):
    """Giant domino: ink slab, white rim, mid-line and pips.
    deg=0 upright, deg=90 flat on the floor (long axis horizontal)."""
    w, h = 96, 204
    rotated_rect(cx, cy, w + 16, h + 16, deg, WHITE)   # bold rim
    rotated_rect(cx, cy, w, h, deg, INK)
    a = math.radians(deg)

    def local(dx, dy):
        return (int(cx + dx * math.cos(a) - dy * math.sin(a)),
                int(cy + dx * math.sin(a) + dy * math.cos(a)))

    x1, y1 = local(-w // 2 + 8, 0)
    x2, y2 = local(w // 2 - 8, 0)
    thick_line(x1, y1, x2, y2, 9, WHITE)
    spots = {1: [(0, -h // 4)], 2: [(-23, -h // 4 - 25), (23, -h // 4 + 25)],
             3: [(-23, h // 4 - 27), (0, h // 4), (23, h // 4 + 27)],
             4: [(-23, -h // 4 - 27), (23, -h // 4 - 27),
                 (-23, -h // 4 + 27), (23, -h // 4 + 27)],
             5: [(-23, h // 4 - 27), (23, h // 4 - 27), (0, h // 4),
                 (-23, h // 4 + 27), (23, h // 4 + 27)],
             6: [(-23, -h // 4 - 31), (23, -h // 4 - 31), (-23, -h // 4),
                 (23, -h // 4), (-23, -h // 4 + 31), (23, -h // 4 + 31)]}
    for half in dots:
        for dx, dy in spots[half]:
            px, py = local(dx, dy)
            circle(px, py, 13, WHITE)


def draw():
    # Room: cream wall, teal floor, skirting line.
    rect(0, 0, W, 688, CREAM)
    rect(0, 688, W, H, FLOOR)
    rect(0, 680, W, 694, INK)
    for x in range(40, W, 190):  # floor boards
        thick_line(x, 1024, x + 80, 694, 7, FLOOR_D)
    # Rug under the cat, kept clear of the domino chain on the left.
    ellipse(742, 916, 282, 86, (250, 205, 92))
    ellipse(742, 916, 236, 64, (244, 170, 64))

    # ---- The evidence: toppled domino chain sweeping down to the tail ----
    # One still standing, then leaning further and further, then flat.
    domino(92, 592, 0, (6, 3))
    domino(206, 614, 20, (5, 2))
    domino(302, 682, 52, (4, 6))
    domino(352, 792, 84, (3, 5))
    domino(338, 900, 90, (6, 1))   # final fallen domino, fully visible

    # ---- The cat: enormous, right of centre, meditating ----
    cx = 742
    # Body: big sitting pear shape.
    ellipse(cx, 738, 206, 204, ORANGE)
    ellipse(cx, 788, 122, 138, CREAM_CAT)          # belly
    # Haunches.
    ellipse(cx - 162, 852, 94, 80, ORANGE)
    ellipse(cx + 162, 852, 94, 80, ORANGE)
    # Front legs: soft vertical ovals pressed together in prayer.
    ellipse(cx - 36, 796, 38, 104, ORANGE)
    ellipse(cx + 36, 796, 38, 104, ORANGE)
    ellipse(cx - 20, 892, 42, 27, CREAM_CAT)       # paw tips touching
    ellipse(cx + 20, 892, 42, 27, CREAM_CAT)
    thick_line(cx, 700, cx, 886, 8, ORANGE_D)      # seam between paws

    # Tail curls around the front in the foreground, its tip resting
    # against the final fallen domino -- the whole joke in one contact.
    tail = [(884, 872), (842, 922), (748, 950), (632, 946),
            (540, 922), (478, 902)]
    for (x1, y1), (x2, y2) in zip(tail, tail[1:]):
        thick_line(x1, y1, x2, y2, 56, ORANGE)
    circle(478, 902, 28, ORANGE)                   # tip on the domino
    circle(462, 900, 20, CREAM_CAT)                # cream tail tip
    for sx, sy in ((800, 934), (700, 950), (600, 936)):
        thick_line(sx, sy - 24, sx + 10, sy + 24, 15, ORANGE_D)

    # Head: huge round face.
    hy = 446
    # Ears.
    polygon([(cx - 172, hy - 94), (cx - 192, hy - 262), (cx - 50, hy - 164)], ORANGE)
    polygon([(cx + 172, hy - 94), (cx + 192, hy - 262), (cx + 50, hy - 164)], ORANGE)
    polygon([(cx - 148, hy - 120), (cx - 160, hy - 216), (cx - 80, hy - 152)], PINK)
    polygon([(cx + 148, hy - 120), (cx + 160, hy - 216), (cx + 80, hy - 152)], PINK)
    circle(cx, hy, 192, ORANGE)
    # Forehead stripes.
    for dx in (-62, 0, 62):
        thick_line(cx + dx, hy - 184, cx + dx, hy - 136, 20, ORANGE_D)
    # Muzzle.
    ellipse(cx, hy + 90, 102, 70, CREAM_CAT)
    # Closed, blissfully innocent eyes (downward arcs).
    arc(cx - 84, hy - 6, 45, 33, math.radians(15), math.radians(165), 15, INK)
    arc(cx + 84, hy - 6, 45, 33, math.radians(15), math.radians(165), 15, INK)
    # Raised innocent brows.
    arc(cx - 84, hy - 60, 41, 25, math.radians(200), math.radians(340), 11, ORANGE_D)
    arc(cx + 84, hy - 60, 41, 25, math.radians(200), math.radians(340), 11, ORANGE_D)
    # Nose and tiny contented mouth.
    polygon([(cx - 23, hy + 56), (cx + 23, hy + 56), (cx, hy + 83)], PINK)
    arc(cx - 25, hy + 81, 26, 21, math.radians(10), math.radians(150), 10, INK)
    arc(cx + 25, hy + 81, 26, 21, math.radians(30), math.radians(170), 10, INK)
    # Blush cheeks.
    ellipse(cx - 136, hy + 74, 37, 21, PINK)
    ellipse(cx + 136, hy + 74, 37, 21, PINK)
    # Whiskers.
    for sgn in (-1, 1):
        for dy, tilt in ((38, -15), (71, 0), (104, 15)):
            thick_line(cx + sgn * 104, hy + dy, cx + sgn * 232, hy + dy + tilt, 8, INK)

    # Halo: thick gold ring floating above the ears.
    arc(cx, 160, 126, 33, 0, 2 * math.pi, 26, GOLD)
    # Sparkles of pure innocence.
    for sx, sy in ((452, 184), (972, 252), (492, 330)):
        thick_line(sx - 25, sy, sx + 25, sy, 11, GOLD)
        thick_line(sx, sy - 25, sx, sy + 25, 11, GOLD)
        circle(sx, sy, 9, GOLD)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png")
