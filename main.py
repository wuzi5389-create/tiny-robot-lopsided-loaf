#!/usr/bin/env python3
"""Generate a 1024x1024 picture: a tiny earnest kitchen robot, dusted in
flour, proudly holding a hilariously lopsided sourdough loaf.

Deterministic, offline, Python standard library only (its own tiny
rasterizer and PNG writer, drawn at 2x and downsampled for smooth edges).
Usage: python3 main.py [output.png]
"""
import math
import os
import random
import struct
import sys
import zlib

W = H = 1024
SS = 2  # supersampling factor
rng = random.Random(20261219)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        if len(color) == 4 and color[3] < 255:
            a = color[3] / 255.0
            base = (y * self.w + x0) * 3
            for i in range(x0, x1 + 1):
                j = base + (i - x0) * 3
                self.px[j] = int(color[0] * a + self.px[j] * (1 - a))
                self.px[j + 1] = int(color[1] * a + self.px[j + 1] * (1 - a))
                self.px[j + 2] = int(color[2] * a + self.px[j + 2] * (1 - a))
        else:
            start = (y * self.w + x0) * 3
            self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color[:3]) * (x1 - x0 + 1)

    def rect(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [v * SS for v in box]
        if fill:
            for y in range(int(y0), int(y1) + 1):
                self.span(y, x0, x1, fill)
        if outline:
            w = width * SS
            for y in range(int(y0), int(y0 + w)):
                self.span(y, x0, x1, outline)
            for y in range(int(y1 - w) + 1, int(y1) + 1):
                self.span(y, x0, x1, outline)
            for y in range(int(y0), int(y1) + 1):
                self.span(y, x0, x0 + w - 1, outline)
                self.span(y, x1 - w + 1, x1, outline)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = [v * SS for v in box]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            if fill:
                self.span(y, cx - dx, cx + dx, fill)
            if outline:
                w = width * SS
                inner_t = (y - cy) / max(1.0, ry - w)
                if abs(inner_t) >= 1:
                    self.span(y, cx - dx, cx + dx, outline)
                else:
                    idx = (rx - w) * math.sqrt(1 - inner_t * inner_t)
                    self.span(y, cx - dx, cx - idx, outline)
                    self.span(y, cx + idx, cx + dx, outline)

    def polygon(self, pts, fill):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], fill)

    def line(self, pts, fill, width=1):
        r = width * SS / 2
        for i in range(len(pts) - 1):
            x1, y1 = pts[i][0] * SS, pts[i][1] * SS
            x2, y2 = pts[i + 1][0] * SS, pts[i + 1][1] * SS
            steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.6)))
            for s in range(steps + 1):
                cx = x1 + (x2 - x1) * s / steps
                cy = y1 + (y2 - y1) * s / steps
                for y in range(int(cy - r), int(cy + r) + 1):
                    t = (y - cy) / r if r else 0
                    if abs(t) <= 1:
                        dx = r * math.sqrt(1 - t * t)
                        self.span(y, cx - dx, cx + dx, fill)

    def arc(self, box, start, end, fill, width=1):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        pts = []
        steps = 60
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, fill, width)

    def pieslice(self, box, start, end, fill):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        pts = [(cx, cy)]
        for i in range(61):
            a = math.radians(start + (end - start) * i / 60)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polygon(pts, fill)

    def rounded_rect(self, box, radius, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        if fill:
            self.rect([x0 + r, y0, x1 - r, y1], fill=fill)
            self.rect([x0, y0 + r, x1, y1 - r], fill=fill)
            for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                           (x0 + r, y1 - r), (x1 - r, y1 - r)]:
                self.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
        if outline:
            self.line([(x0 + r, y0), (x1 - r, y0)], outline, width)
            self.line([(x0 + r, y1), (x1 - r, y1)], outline, width)
            self.line([(x0, y0 + r), (x0, y1 - r)], outline, width)
            self.line([(x1, y0 + r), (x1, y1 - r)], outline, width)
            self.arc([x0, y0, x0 + 2 * r, y0 + 2 * r], 180, 270, outline, width)
            self.arc([x1 - 2 * r, y0, x1, y0 + 2 * r], 270, 360, outline, width)
            self.arc([x1 - 2 * r, y1 - 2 * r, x1, y1], 0, 90, outline, width)
            self.arc([x0, y1 - 2 * r, x0 + 2 * r, y1], 90, 180, outline, width)


def gradient(d, y0, y1, top, bottom):
    for y in range(y0, y1):
        d.line([(0, y), (W, y)], lerp(top, bottom, (y - y0) / max(1, y1 - y0)), 1)


def sparkle(d, x, y, r):
    d.polygon([(x, y - r), (x + r * 0.22, y - r * 0.22), (x + r, y),
               (x + r * 0.22, y + r * 0.22), (x, y + r),
               (x - r * 0.22, y + r * 0.22), (x - r, y),
               (x - r * 0.22, y - r * 0.22)], (255, 196, 64))


def draw_background(d):
    gradient(d, 0, 760, (255, 238, 205), (255, 214, 170))
    gradient(d, 760, H, (196, 128, 80), (160, 96, 58))
    for x in range(-200, W + 200, 170):
        d.line([(x, 760), (x - 120, H)], (132, 80, 48), 5)
    d.line([(0, 760), (W, 760)], (120, 72, 42), 6)
    # window with sun and clouds
    d.rounded_rect([70, 90, 330, 400], 26, fill=(255, 250, 225),
                   outline=(176, 118, 70), width=12)
    d.line([(200, 96), (200, 394)], (176, 118, 70), 9)
    d.line([(76, 245), (324, 245)], (176, 118, 70), 9)
    d.ellipse([112, 128, 172, 188], fill=(255, 205, 82))
    for cx, cy, r in [(258, 160, 42), (292, 172, 30), (140, 320, 38), (176, 330, 28)]:
        d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], fill=(255, 255, 255))
    # shelf with jars
    d.rect([690, 300, 965, 322], fill=(150, 96, 56))
    for i, (x, h, col) in enumerate([(706, 92, (244, 164, 96)), (782, 128, (150, 210, 196)),
                                     (858, 78, (240, 140, 140))]):
        d.rounded_rect([x, 300 - h, x + 58, 300], 14, fill=col,
                       outline=(120, 76, 44), width=5)
        d.rect([x + 8, 300 - h - 16, x + 50, 300 - h + 2], fill=(120, 76, 44))
    # hanging lamp
    d.line([(835, 70), (835, 150)], (90, 90, 100), 8)
    d.ellipse([765, 148, 905, 288], fill=(105, 112, 128), outline=(70, 76, 92), width=8)
    d.ellipse([792, 175, 878, 261], fill=(255, 224, 150))
    # bunting
    cols = [(240, 120, 110), (255, 196, 86), (120, 200, 196), (150, 170, 240)]
    d.line([(360, 60), (660, 110)], (150, 110, 80), 4)
    for i in range(6):
        x = 372 + i * 48
        y = 66 + i * 8
        d.polygon([(x, y), (x + 44, y + 4), (x + 22, y + 52)], cols[i % 4])
    # rug
    d.ellipse([212, 880, 812, 992], fill=(214, 96, 92))
    d.ellipse([262, 898, 762, 976], fill=(238, 140, 120))
    d.ellipse([322, 914, 702, 960], fill=(250, 190, 150))


def draw_loaf(d):
    # hilariously lopsided loaf, tilted, held overhead; one end droops
    cx, cy = 512, 196
    ang = math.radians(-9)
    body = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        # wider, droopier on the left; pinched on the right
        rx = 252 + 34 * math.cos(a + 0.5)
        ry = 128 + 22 * math.sin(a * 2 + 1.0)
        x = rx * math.cos(a)
        y = ry * math.sin(a) + 26 * max(0.0, -math.cos(a)) ** 2
        body.append((cx + x * math.cos(ang) - y * math.sin(ang),
                     cy + x * math.sin(ang) + y * math.cos(ang)))
    d.polygon(body, (222, 152, 74))
    d.line(body + [body[0]], (160, 96, 40), 10)
    # soft shading and highlight
    d.ellipse([cx - 220, cy + 30, cx + 210, cy + 150], fill=(150, 84, 32, 70))
    d.ellipse([cx - 200, cy - 120, cx + 90, cy - 10], fill=(255, 214, 140, 90))
    # flour dusting
    for _ in range(46):
        x = cx + rng.uniform(-215, 215)
        y = cy + rng.uniform(-95, 80)
        r = rng.uniform(6, 20)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6],
                  fill=(255, 248, 232, rng.randint(60, 150)))
    # scoring slashes
    for x, y in [(400, 150), (512, 128), (622, 152)]:
        d.line([(x, y), (x + 64, y + 34)], (255, 236, 196), 15)
        d.line([(x, y + 8), (x + 64, y + 42)], (176, 106, 44), 5)
    # toasted spots
    for _ in range(16):
        x = cx + rng.uniform(-220, 220)
        y = cy + rng.uniform(-80, 100)
        r = rng.uniform(4, 11)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 116, 48, 130))


def draw_robot(d):
    cx = 512
    # shadow and feet
    d.ellipse([352, 918, 672, 972], fill=(110, 64, 36))
    for sx in (-1, 1):
        d.rect([cx + sx * 62 - 24, 838, cx + sx * 62 + 24, 918], fill=(84, 96, 112))
        d.rounded_rect([cx + sx * 62 - 66, 906, cx + sx * 62 + 70, 950], 22,
                       fill=(214, 84, 76), outline=(150, 52, 46), width=6)
        d.rect([cx + sx * 62 - 62, 932, cx + sx * 62 + 66, 950], fill=(255, 240, 220))
    # arms raised high, hands reaching the loaf
    for sx in (-1, 1):
        shoulder = (cx + sx * 150, 660)
        elbow = (cx + sx * 238, 500)
        hand = (cx + sx * 196, 322)
        d.line([shoulder, elbow, hand], (84, 96, 112), 44)
        d.line([shoulder, elbow, hand], (120, 200, 196), 30)
        for f in (-0.5, 0.0, 0.5):
            tip = (hand[0] + 34 * math.sin(f + sx * 0.4), hand[1] - 40)
            d.line([hand, tip], (84, 96, 112), 17)
        d.ellipse([hand[0] - 30, hand[1] - 30, hand[0] + 30, hand[1] + 30],
                  fill=(150, 220, 214), outline=(84, 96, 112), width=6)
    # body and apron
    d.rounded_rect([cx - 168, 596, cx + 168, 884], 92, fill=(96, 196, 190),
                   outline=(58, 128, 126), width=9)
    d.rounded_rect([cx - 118, 676, cx + 118, 884], 60, fill=(255, 250, 238),
                   outline=(214, 196, 168), width=6)
    d.polygon([(cx - 118, 700), (cx + 118, 700), (cx + 86, 640), (cx - 86, 640)],
              (255, 250, 238))
    d.rounded_rect([cx - 56, 786, cx + 56, 856], 16, outline=(214, 160, 110), width=6)
    d.line([(cx, 848), (cx, 798)], (214, 160, 60), 6)
    for y in (812, 830):
        d.line([(cx, y), (cx - 20, y - 12)], (232, 180, 76), 6)
        d.line([(cx, y), (cx + 20, y - 12)], (232, 180, 76), 6)
    # heart chest light
    d.ellipse([cx - 34, 612, cx + 34, 680], fill=(255, 255, 255),
              outline=(58, 128, 126), width=6)
    hx, hy = cx, 646
    heart = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        heart.append((hx + 1.35 * 16 * math.sin(t) ** 3,
                      hy - 1.35 * (13 * math.cos(t) - 5 * math.cos(2 * t)
                                   - 2 * math.cos(3 * t) - math.cos(4 * t))))
    d.polygon(heart, (240, 90, 100))
    # neck and head
    d.rect([cx - 42, 566, cx + 42, 612], fill=(84, 96, 112))
    d.rounded_rect([cx - 156, 386, cx + 156, 592], 86, fill=(172, 228, 222),
                   outline=(58, 128, 126), width=9)
    for sx in (-1, 1):
        d.ellipse([cx + sx * 156 - 30, 468, cx + sx * 156 + 30, 532],
                  fill=(255, 196, 86), outline=(190, 140, 48), width=6)
    # face screen
    d.rounded_rect([cx - 124, 420, cx + 124, 560], 56, fill=(38, 52, 66))
    for sx in (-1, 1):  # happy squeezed-shut proud eyes
        ex = cx + sx * 56
        d.arc([ex - 34, 452, ex + 34, 512], 200, 340, (140, 240, 220), 13)
    d.pieslice([cx - 36, 496, cx + 36, 556], 15, 165, (255, 150, 140))
    d.arc([cx - 36, 496, cx + 36, 556], 15, 165, (140, 240, 220), 8)
    for sx in (-1, 1):  # blush
        d.ellipse([cx + sx * 92 - 26, 500, cx + sx * 92 + 26, 534],
                  fill=(248, 140, 150, 170))
    # crooked chef hat, tilted with pride
    for x, y, r in [(cx - 78, 356, 58), (cx + 6, 322, 72), (cx + 88, 352, 56)]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255),
                  outline=(214, 204, 188), width=6)
    d.rounded_rect([cx - 118, 372, cx + 128, 428], 22, fill=(255, 252, 244),
                   outline=(214, 204, 188), width=6)
    # flour dusting everywhere, plus one handprint on the apron
    for _ in range(90):
        x = cx + rng.uniform(-190, 190)
        y = rng.uniform(330, 880)
        r = rng.uniform(3, 13)
        d.ellipse([x - r, y - r * 0.65, x + r, y + r * 0.65],
                  fill=(255, 252, 244, rng.randint(70, 180)))
    px, py = cx - 78, 742
    d.ellipse([px - 17, py - 14, px + 17, py + 20], fill=(240, 230, 212))
    for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
        tip = (px + 30 * math.sin(a), py - 26 * math.cos(a) - 6)
        d.line([(px, py), tip], (240, 230, 212), 10)


def downsample(canvas):
    out = bytearray(W * H * 3)
    src, sw = canvas.px, canvas.w
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * sw + x * SS) * 3
                for dx in range(SS):
                    j = base + dx * 3
                    r += src[j]
                    g += src[j + 1]
                    b += src[j + 2]
            k = (y * W + x) * 3
            n = SS * SS
            out[k], out[k + 1], out[k + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "output.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    d = Canvas(W * SS, H * SS, (255, 238, 205))
    draw_background(d)
    draw_robot(d)
    draw_loaf(d)  # loaf last: it overlaps hat and hands, held overhead
    for x, y, r in [(238, 330, 30), (792, 372, 36), (700, 210, 24),
                    (322, 196, 22), (856, 560, 26), (168, 560, 24)]:
        sparkle(d, x, y, r)
    for _ in range(110):  # drifting flour motes
        x, y = rng.uniform(40, W - 40), rng.uniform(60, 900)
        r = rng.uniform(2, 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 200))
    write_png(out, downsample(d))
    print(f"wrote {out} {W}x{H}")


if __name__ == "__main__":
    main()
