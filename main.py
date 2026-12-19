#!/usr/bin/env python3
"""Generate a 1024x1024 picture: a tiny earnest kitchen robot, dusted in
flour, proudly holding a hilariously lopsided sourdough loaf.

Deterministic, offline, standard library + Pillow only.
Usage: python3 main.py [output.png]
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024
rng = random.Random(20261219)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(draw, top, bottom, y0=0, y1=H):
    for y in range(y0, y1):
        draw.line([(0, y), (W, y)], fill=lerp(top, bottom, (y - y0) / max(1, y1 - y0)))


def ellipse(draw, box, **kw):
    draw.ellipse(box, **kw)


def rrect(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)


def sparkle(draw, cx, cy, r, color=(255, 214, 90)):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=color)


def draw_background(img):
    d = ImageDraw.Draw(img)
    vertical_gradient(d, (255, 238, 205), (255, 214, 160), 0, 760)
    # floor
    vertical_gradient(d, (196, 132, 84), (150, 94, 58), 760, H)
    for x in range(-200, W + 200, 170):
        d.line([(x, 760), (x - 120, H)], fill=(132, 80, 48), width=5)
    d.line([(0, 760), (W, 760)], fill=(120, 72, 42), width=6)
    # window with morning light, left
    rrect(d, [70, 90, 330, 400], 26, fill=(255, 250, 225), outline=(176, 118, 70), width=12)
    d.line([(200, 96), (200, 394)], fill=(176, 118, 70), width=9)
    d.line([(76, 245), (324, 245)], fill=(176, 118, 70), width=9)
    ellipse(d, [112, 128, 172, 188], fill=(255, 205, 82))
    for cx, cy, r in [(255, 165, 34), (292, 150, 26), (238, 300, 28), (278, 288, 22)]:
        ellipse(d, [cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], fill=(255, 255, 255))
    # shelf with jars, right
    d.rectangle([690, 300, 965, 322], fill=(150, 96, 56))
    for x, h, col in [(715, 92, (244, 164, 97)), (790, 118, (168, 205, 180)), (872, 82, (240, 128, 128))]:
        rrect(d, [x, 300 - h, x + 58, 300], 14, fill=col, outline=(120, 76, 44), width=5)
        d.rectangle([x + 8, 300 - h - 16, x + 50, 300 - h + 2], fill=(120, 76, 44))
    # hanging pan
    d.line([(835, 70), (835, 150)], fill=(90, 90, 100), width=8)
    ellipse(d, [765, 148, 905, 288], fill=(105, 112, 128), outline=(70, 76, 92), width=8)
    ellipse(d, [792, 175, 878, 261], fill=(140, 148, 165))
    # bunting
    cols = [(244, 128, 128), (255, 196, 86), (140, 205, 170), (130, 180, 235)]
    for i in range(9):
        x = 360 + i * 62
        y = 66 + int(26 * math.sin(i / 8 * math.pi))
        d.polygon([(x, y), (x + 44, y + 4), (x + 22, y + 52)], fill=cols[i % 4])
    # rug
    ellipse(d, [212, 880, 812, 992], fill=(214, 96, 92))
    ellipse(d, [262, 898, 762, 976], fill=(238, 140, 120))
    ellipse(d, [322, 914, 702, 960], fill=(250, 190, 150))


def draw_loaf(img):
    """Big lopsided sourdough on its own layer, tilted, held overhead."""
    loaf = Image.new("RGBA", (640, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(loaf)
    # lopsided body: one huge bulge on the left, sad little tail on the right
    body = []
    for i in range(121):
        t = i / 120 * 2 * math.pi
        # radius modulated so left side balloons, right side droops
        rx = 272 * (1 + 0.16 * math.cos(t + 0.5))
        ry = 168 * (1 + 0.22 * math.cos(t + 2.4))
        x = 320 + rx * math.cos(t)
        y = 235 + ry * math.sin(t) + 26 * math.cos(t)  # right side sags down
        body.append((x, y))
    d.polygon(body, fill=(222, 152, 74, 255))
    d.line(body + [body[0]], fill=(160, 96, 40, 255), width=10)
    # baked shading
    shade = Image.new("RGBA", loaf.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse([60, 250, 580, 450], fill=(150, 84, 32, 90))
    sd.ellipse([90, 60, 430, 250], fill=(255, 214, 140, 110))
    loaf.alpha_composite(shade.filter(ImageFilter.GaussianBlur(38)))
    d = ImageDraw.Draw(loaf)
    # flour dusting on top
    for _ in range(90):
        x = rng.gauss(270, 130)
        y = rng.gauss(150, 52)
        r = rng.uniform(4, 16)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(255, 248, 232, rng.randint(70, 170)))
    # scoring slashes (the classic sourdough ear, very uneven)
    for (x, y, ln, ang) in [(170, 165, 150, -0.42), (300, 128, 190, -0.30), (445, 150, 105, -0.18)]:
        dx, dy = ln * math.cos(ang), ln * math.sin(ang)
        d.line([(x, y), (x + dx, y + dy)], fill=(255, 236, 196, 255), width=15)
        d.line([(x, y + 8), (x + dx, y + dy + 8)], fill=(176, 106, 44, 255), width=5)
    # a few blisters
    for _ in range(46):
        x, y = rng.uniform(90, 550), rng.uniform(120, 360)
        r = rng.uniform(3, 8)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(190, 116, 48, 160))
    loaf = loaf.rotate(9, resample=Image.BICUBIC, expand=True)
    loaf = loaf.resize((int(loaf.width * 0.80), int(loaf.height * 0.80)), Image.LANCZOS)
    img.alpha_composite(loaf, (512 - loaf.width // 2, 6))


def draw_robot(img):
    d = ImageDraw.Draw(img)
    cx = 512
    # soft shadow
    ellipse(d, [352, 918, 672, 972], fill=(110, 64, 36))
    # legs and big shoes
    for sx in (-1, 1):
        d.rectangle([cx + sx * 62 - 24, 838, cx + sx * 62 + 24, 918], fill=(84, 96, 112))
        rrect(d, [cx + sx * 62 - 62, 902, cx + sx * 62 + 66, 950], 24,
              fill=(214, 84, 76), outline=(150, 52, 46), width=6)
        d.rectangle([cx + sx * 62 - 62, 932, cx + sx * 62 + 66, 950], fill=(255, 240, 220))
    # arms raised high, holding the loaf (drawn before body so shoulders tuck in)
    for sx in (-1, 1):
        shoulder = (cx + sx * 138, 640)
        elbow = (cx + sx * 238, 520)
        hand = (cx + sx * 222, 338)
        d.line([shoulder, elbow, hand], fill=(84, 96, 112), width=44, joint="curve")
        d.line([shoulder, elbow, hand], fill=(120, 200, 196), width=30, joint="curve")
        # three-finger gripper hands gripping the loaf
        for a in (-0.7, 0.0, 0.7):
            tip = (hand[0] + 52 * math.sin(a + sx * 0.25), hand[1] - 52 * math.cos(a))
            d.line([hand, tip], fill=(84, 96, 112), width=17)
        ellipse(d, [hand[0] - 30, hand[1] - 30, hand[0] + 30, hand[1] + 30],
                fill=(150, 220, 214), outline=(84, 96, 112), width=6)
    # body: round teal belly with apron
    rrect(d, [cx - 168, 596, cx + 168, 884], 92, fill=(96, 196, 190), outline=(58, 128, 126), width=9)
    rrect(d, [cx - 118, 676, cx + 118, 884], 60, fill=(255, 250, 238), outline=(214, 196, 168), width=6)
    d.polygon([(cx - 118, 700), (cx + 118, 700), (cx + 86, 640), (cx - 86, 640)], fill=(255, 250, 238))
    # apron pocket with a tiny wheat sprig
    rrect(d, [cx - 56, 786, cx + 56, 856], 16, outline=(214, 160, 110), width=6)
    d.line([(cx, 848), (cx, 798)], fill=(214, 160, 60), width=6)
    for i in range(4):
        y = 806 + i * 11
        d.line([(cx, y), (cx - 20, y - 12)], fill=(232, 180, 76), width=6)
        d.line([(cx, y), (cx + 20, y - 12)], fill=(232, 180, 76), width=6)
    # chest light: a proud little heart gauge
    ellipse(d, [cx - 34, 612, cx + 34, 680], fill=(255, 255, 255), outline=(58, 128, 126), width=6)
    hx, hy = cx, 652
    d.polygon([(hx, hy + 20), (hx - 20, hy - 2), (hx - 12, hy - 18), (hx, hy - 8),
               (hx + 12, hy - 18), (hx + 20, hy - 2)], fill=(240, 96, 110))
    # neck + head
    d.rectangle([cx - 42, 566, cx + 42, 612], fill=(84, 96, 112))
    rrect(d, [cx - 156, 386, cx + 156, 592], 86, fill=(172, 228, 222), outline=(58, 128, 126), width=9)
    # ears / side dials
    for sx in (-1, 1):
        ellipse(d, [cx + sx * 156 - 30, 468, cx + sx * 156 + 30, 532],
                fill=(255, 196, 86), outline=(190, 140, 48), width=6)
    # face screen
    rrect(d, [cx - 122, 424, cx + 122, 562], 62, fill=(38, 52, 72))
    # happy squeezed-shut proud eyes (upward arcs)
    for sx in (-1, 1):
        ex = cx + sx * 58
        d.arc([ex - 34, 452, ex + 34, 512], start=200, end=340, fill=(140, 240, 220), width=13)
    # open delighted mouth
    d.pieslice([cx - 36, 496, cx + 36, 556], start=15, end=165, fill=(255, 150, 140))
    d.arc([cx - 36, 496, cx + 36, 556], start=15, end=165, fill=(140, 240, 220), width=8)
    # rosy cheeks
    for sx in (-1, 1):
        ellipse(d, [cx + sx * 92 - 26, 500, cx + sx * 92 + 26, 534], fill=(248, 140, 150))
    # tilted chef hat, squashed by the loaf's glory
    hat = Image.new("RGBA", (340, 210), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    for (x, y, r) in [(90, 105, 62), (170, 72, 76), (252, 105, 62), (130, 118, 58), (214, 118, 58)]:
        hd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255),
                   outline=(214, 204, 188, 255), width=6)
    hd.rounded_rectangle([62, 128, 278, 188], radius=22, fill=(255, 252, 244, 255),
                         outline=(214, 204, 188, 255), width=6)
    hat = hat.rotate(-13, resample=Image.BICUBIC, expand=True)
    hat = hat.resize((int(hat.width * 0.74), int(hat.height * 0.74)), Image.LANCZOS)
    img.alpha_composite(hat, (cx - hat.width // 2 + 20, 292))
    d = ImageDraw.Draw(img)
    # flour dust all over the robot
    for _ in range(150):
        x = rng.gauss(cx, 150)
        y = rng.gauss(660, 190)
        if 360 < y < 950 and cx - 190 < x < cx + 190:
            r = rng.uniform(3, 13)
            d.ellipse([x - r, y - r * 0.65, x + r, y + r * 0.65],
                      fill=(255, 252, 244))
    # one flour handprint on the apron
    px, py = cx - 78, 742
    ellipse(d, [px - 17, py - 14, px + 17, py + 20], fill=(240, 230, 212))
    for i, a in enumerate((-0.9, -0.45, 0.0, 0.45, 0.9)):
        tip = (px + 30 * math.sin(a), py - 26 * math.cos(a) - 6)
        d.line([(px, py), tip], fill=(240, 230, 212), width=10)


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "output.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    img = Image.new("RGBA", (W, H), (255, 238, 205, 255))
    draw_background(img)
    draw_robot(img)
    draw_loaf(img)  # loaf last: it overlaps hat and hands, held overhead
    d = ImageDraw.Draw(img)
    # sparkles of pride + drifting flour motes
    for (x, y, r) in [(238, 330, 30), (792, 372, 36), (700, 210, 24), (322, 196, 22), (856, 560, 26), (168, 560, 24)]:
        sparkle(d, x, y, r)
    for _ in range(110):
        x, y = rng.uniform(40, W - 40), rng.uniform(60, 900)
        r = rng.uniform(2, 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    img.convert("RGB").save(out, "PNG")
    print(f"wrote {out} {W}x{H}")


if __name__ == "__main__":
    main()
