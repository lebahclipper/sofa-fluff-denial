#!/usr/bin/env python3
"""Sofa Fluff Denial — procedural editorial-cartoon PNG (stdlib only).

A golden retriever sits proudly in front of a torn teal sofa, cushion
stuffing everywhere, wearing a puff of fluff like a hat and pretending
nothing happened. Drawn at 2x and box-downsampled for clean edges.
"""
import math, os, struct, zlib

S = 2                      # supersample factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)

INK = (43, 32, 38)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

def px(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i:i+3] = bytes(col)

def span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0, x1 = max(0, x0), min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def fill_poly(pts, col):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i]), int(xs[i + 1]), col)

def fill_ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    r = max(rx, ry)
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        # solve span via sampling endpoints of the row intersection
        lo = hi = None
        # analytic: parametrize, use quadratic in x
        dy = y - cy
        # ((x ca + dy sa)/rx)^2 + ((-x sa + dy ca)/ry)^2 = 1, x rel. centre
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * dy * ca * sa * (1 / rx**2 - 1 / ry**2)
        Cc = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        lo = cx + (-B - sq) / (2 * A); hi = cx + (-B + sq) / (2 * A)
        span(y, int(lo), int(hi), col)

def disc(cx, cy, r, col):
    fill_ellipse(cx, cy, r, r, col)

def line(x1, y1, x2, y2, w, col):
    x1, y1, x2, y2, w = x1 * S, y1 * S, x2 * S, y2 * S, w * S
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    r = w / 2
    for i in range(steps + 1):
        t = i / steps
        cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        for y in range(int(cy - r), int(cy + r) + 1):
            dx = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
            span(y, int(cx - dx), int(cx + dx), col)

def polyline(pts, w, col, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        line(a[0], a[1], b[0], b[1], w, col)

def ellipse_ring(cx, cy, rx, ry, w, col, rot=0.0, a0=0.0, a1=2 * math.pi):
    steps = max(24, int((a1 - a0) * max(rx, ry) / 2))
    prev = None
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        p = (cx + ex * ca - ey * sa, cy + ex * sa + ey * ca)
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p

def rrect(x, y, w, h, r, col, outline=None, ow=5):
    fill_poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
               (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], col)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r)]:
        disc(cx, cy, r, col)
    if outline:
        polyline([(x + r, y), (x + w - r, y)], ow, outline)
        polyline([(x + w, y + r), (x + w, y + h - r)], ow, outline)
        polyline([(x + w - r, y + h), (x + r, y + h)], ow, outline)
        polyline([(x, y + h - r), (x, y + r)], ow, outline)
        for cx, cy, a0 in [(x + w - r, y + r, -math.pi/2), (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, math.pi/2), (x + r, y + r, math.pi)]:
            ellipse_ring(cx, cy, r, r, ow, outline, a0=a0, a1=a0 + math.pi/2)

def puff(cx, cy, r, seed=0):
    """A cloud of cushion stuffing: white lobes, soft grey-blue shading."""
    lobes = [(-0.62, 0.18, 0.55), (-0.25, -0.32, 0.62), (0.28, -0.38, 0.58),
             (0.66, 0.05, 0.52), (0.05, 0.28, 0.66), (-0.45, -0.05, 0.5)]
    for dx, dy, rr in lobes:
        disc(cx + dx * r, cy + dy * r + 4, rr * r, C("C9D6E4"))
    for dx, dy, rr in lobes:
        disc(cx + dx * r, cy + dy * r, rr * r, C("FFFFFF"))
    # one off-centre stuffing swirl (never a symmetric pair — no sleepy faces)
    if r >= 26:
        sx = cx + (0.28 * r if int(cx) % 2 else -0.3 * r)
        ellipse_ring(sx, cy + 0.05 * r, 0.2 * r, 0.16 * r, 3, C("CBDCEC"),
                     a0=math.pi * 0.3, a1=math.pi * 1.9)
        ellipse_ring(sx, cy + 0.05 * r, 0.1 * r, 0.08 * r, 3, C("CBDCEC"),
                     a0=math.pi * 0.9, a1=math.pi * 2.4)

def scene():
    # ---- room: mustard wall, plank floor ----
    fill_poly([(0, 0), (1024, 0), (1024, 700), (0, 700)], C("F2C063"))
    for x in range(64, 1024, 128):                     # wallpaper stripes
        fill_poly([(x, 0), (x + 34, 0), (x + 34, 700), (x, 700)], C("EDB453"))
    fill_poly([(0, 700), (1024, 700), (1024, 1024), (0, 1024)], C("9C6642"))
    for i, y in enumerate(range(742, 1024, 56)):
        line(0, y, 1024, y, 4, C("7E4F30"))
        for x in range((i * 173) % 340, 1024, 340):
            line(x, y - 52, x, y, 4, C("7E4F30"))
    line(0, 700, 1024, 700, 7, INK)
    # crooked picture frame (the blast tilted it)
    cx, cy, ang = 150, 150, -0.16
    def rotp(x, y):
        return (cx + x * math.cos(ang) - y * math.sin(ang),
                cy + x * math.sin(ang) + y * math.cos(ang))
    fill_poly([rotp(-95, -75), rotp(95, -75), rotp(95, 75), rotp(-95, 75)], C("7A4A2B"))
    fill_poly([rotp(-78, -58), rotp(78, -58), rotp(78, 58), rotp(-78, 58)], C("BFE3EA"))
    fill_poly([rotp(-78, 58), rotp(-30, -6), rotp(6, 34), rotp(38, -22), rotp(78, 58)], C("5E9C6E"))
    p = rotp(48, -34); disc(p[0], p[1], 17, C("FFD94D"))
    polyline([rotp(-95, -75), rotp(95, -75), rotp(95, 75), rotp(-95, 75)], 6, INK, close=True)
    # wall clock, hands at blast o'clock
    disc(872, 148, 66, C("FFF6E3")); ellipse_ring(872, 148, 66, 66, 8, INK)
    for a in range(12):
        t = a * math.pi / 6
        line(872 + 50 * math.sin(t), 148 - 50 * math.cos(t),
             872 + 58 * math.sin(t), 148 - 58 * math.cos(t), 5, INK)
    line(872, 148, 872, 108, 7, INK); line(872, 148, 906, 166, 7, INK)
    disc(872, 148, 8, C("D64541"))

    # ---- rug ----
    fill_ellipse(512, 905, 430, 105, C("B03A3A"))
    ellipse_ring(512, 905, 430, 105, 6, INK)
    ellipse_ring(512, 905, 368, 82, 5, C("E8A13C"))
    ellipse_ring(512, 905, 300, 60, 4, C("F2D492"))

    # ---- sofa (deep teal), back + arms ----
    TEAL, TEAL_D, TEAL_L = C("16697A"), C("0F4C5C"), C("2A8CA3")
    rrect(118, 330, 788, 330, 46, TEAL_D, INK, 7)          # back shell
    rrect(150, 356, 340, 240, 34, TEAL, INK, 6)            # left back cushion
    rrect(534, 356, 340, 240, 34, TEAL, INK, 6)            # right back cushion
    for bx, by in [(320, 476), (704, 476)]:                # buttons
        disc(bx, by, 10, TEAL_D); ellipse_ring(bx, by, 10, 10, 3, INK)
    # seat cushions, right one askew
    rrect(150, 592, 344, 92, 26, TEAL_L, INK, 6)
    fill_poly([(522, 600), (872, 576), (884, 668), (534, 690)], TEAL_L)
    polyline([(522, 600), (872, 576), (884, 668), (534, 690)], 6, INK, close=True)
    # armrests
    rrect(78, 452, 118, 268, 40, TEAL, INK, 7)
    rrect(828, 452, 118, 268, 40, TEAL, INK, 7)
    rrect(78, 452, 118, 62, 30, TEAL_L, INK, 6)
    rrect(828, 452, 118, 62, 30, TEAL_L, INK, 6)
    for lx in (150, 850):                                  # feet
        fill_poly([(lx - 16, 716), (lx + 16, 716), (lx + 10, 756), (lx - 10, 756)], C("5E3A22"))
        polyline([(lx - 16, 716), (lx + 16, 716), (lx + 10, 756), (lx - 10, 756)], 5, INK, close=True)

    # ---- the explosion: torn hole in left cushion, fluff bursting out ----
    hole = [(196, 398), (262, 368), (296, 424), (356, 398), (352, 472),
            (404, 508), (340, 540), (326, 596), (262, 556), (206, 596),
            (190, 516), (132, 490), (172, 442), (138, 404)]
    fill_poly(hole, C("0B3542"))
    polyline(hole, 7, INK, close=True)
    # torn fabric flaps peeling back from the hole
    for flap in [[(196, 398), (150, 348), (228, 366)],
                 [(356, 398), (412, 362), (388, 438)],
                 [(326, 596), (356, 650), (288, 624)],
                 [(132, 490), (84, 512), (140, 538)]]:
        fill_poly(flap, TEAL_L); polyline(flap, 5, INK, close=True)
    # burst lines radiating from the blast
    for x1, y1, x2, y2 in [(180, 340, 132, 268), (272, 330, 262, 244),
                           (380, 352, 436, 288), (118, 430, 40, 408),
                           (420, 500, 492, 520)]:
        line(x1, y1, x2, y2, 8, C("D64541"))
    puff(268, 482, 88)                                     # main stuffing cloud
    puff(178, 404, 48); puff(372, 442, 46); puff(318, 596, 54)
    # redraw the jagged tear rim OVER the stuffing so the rip reads clearly
    polyline([(196, 398), (262, 368), (296, 424)], 8, INK)
    polyline([(190, 516), (132, 490), (172, 442), (138, 404)], 8, INK)
    polyline([(206, 596), (262, 556), (326, 596)], 8, INK)
    for flap in [[(196, 398), (150, 348), (228, 366)],
                 [(132, 490), (84, 512), (140, 538)],
                 [(326, 596), (356, 650), (288, 624)]]:
        fill_poly(flap, TEAL_L); polyline(flap, 5, INK, close=True)
    # dark gashes where fabric split, peeking between puffs
    fill_poly([(150, 452), (196, 436), (188, 486), (146, 492)], C("0B3542"))
    fill_poly([(238, 576), (292, 560), (282, 602), (232, 606)], C("0B3542"))
    # second, smaller tear in the right seat cushion
    tear = [(700, 606), (752, 592), (786, 622), (748, 646), (706, 640), (682, 620)]
    fill_poly(tear, C("0B3542")); polyline(tear, 5, INK, close=True)
    fill_poly([(752, 592), (796, 566), (792, 612)], TEAL_L)
    polyline([(752, 592), (796, 566), (792, 612)], 5, INK, close=True)
    puff(734, 618, 36)
    polyline([(700, 606), (752, 592), (786, 622)], 6, INK)
    fill_poly([(752, 592), (796, 566), (792, 612)], TEAL_L)
    polyline([(752, 592), (796, 566), (792, 612)], 5, INK, close=True)

    # cushion on the floor, gutted
    fill_poly([(96, 806), (268, 772), (306, 852), (128, 892)], TEAL)
    polyline([(96, 806), (268, 772), (306, 852), (128, 892)], 6, INK, close=True)
    fill_poly([(168, 812), (224, 800), (240, 836), (186, 852)], C("0B3542"))
    puff(204, 822, 52)

    # ---- the dog: golden retriever, sitting proudly, centre stage ----
    GOLD, GOLD_D, CREAM = C("E8A33D"), C("C47A24"), C("FBE3B0")
    # tail sweeping out to the right, fluff stuck to the tip
    polyline([(640, 856), (742, 884), (820, 862)], 52, GOLD)
    line(668, 838, 800, 838, 5, GOLD_D)
    # haunches + body (sitting pear)
    fill_ellipse(408, 838, 96, 78, GOLD, rot=0.5)
    fill_ellipse(616, 838, 96, 78, GOLD, rot=-0.5)
    fill_poly([(512, 540), (618, 640), (652, 812), (616, 902), (408, 902),
               (372, 812), (406, 640)], GOLD)
    polyline([(430, 612), (392, 760), (404, 884)], 7, INK)
    polyline([(594, 612), (632, 760), (620, 884)], 7, INK)
    # cream chest bib
    fill_poly([(512, 596), (574, 676), (566, 856), (512, 892), (458, 856), (450, 676)], CREAM)
    # front legs straight and proper
    for lx in (468, 556):
        rrect(lx - 30, 716, 60, 178, 26, GOLD, INK, 6)
        fill_ellipse(lx, 902, 44, 24, CREAM)
        ellipse_ring(lx, 902, 44, 24, 6, INK)
        line(lx - 15, 886, lx - 15, 904, 5, INK)
        line(lx + 15, 886, lx + 15, 904, 5, INK)
    # back paws peeking out
    for px_, sgn in [(356, -1), (668, 1)]:
        fill_ellipse(px_, 906, 52, 26, GOLD)
        ellipse_ring(px_, 906, 52, 26, 6, INK)
        line(px_ + sgn * 18, 890, px_ + sgn * 18, 908, 5, INK)
    # collar + tag (a good boy, allegedly)
    fill_poly([(438, 566), (586, 566), (596, 606), (428, 606)], C("D64541"))
    polyline([(438, 566), (586, 566), (596, 606), (428, 606)], 6, INK, close=True)
    disc(512, 622, 19, C("FFD94D")); ellipse_ring(512, 622, 19, 19, 5, INK)
    disc(512, 614, 5, INK)

    # head
    fill_ellipse(512, 448, 148, 132, GOLD)
    ellipse_ring(512, 448, 148, 132, 7, INK)
    # floppy ears
    for ex, rot in [(382, 0.35), (642, -0.35)]:
        fill_ellipse(ex, 470, 52, 108, GOLD_D, rot=rot)
        ellipse_ring(ex, 470, 52, 108, 7, INK, rot=rot)
        fill_ellipse(ex, 486, 28, 74, C("A8641E"), rot=rot)
    # forehead tuft
    polyline([(478, 330), (492, 298), (512, 328), (532, 296), (546, 330)], 9, GOLD_D)
    # muzzle
    fill_ellipse(512, 516, 88, 62, CREAM)
    ellipse_ring(512, 516, 88, 62, 6, INK, a0=math.pi * 0.05, a1=math.pi * 0.95)
    fill_ellipse(512, 486, 34, 25, C("2B2026"))            # nose
    disc(500, 478, 9, C("FFFFFF"))
    # smug innocent smile, shifted to one side
    ellipse_ring(528, 516, 44, 30, 7, INK, a0=math.pi * 0.08, a1=math.pi * 0.72)
    line(512, 510, 512, 526, 6, INK)
    disc(596, 516, 20, C("F2A65A"))                        # cheek blush
    disc(428, 516, 20, C("F2A65A"))
    # eyes glancing sideways at the damage (to his left, our right... no: damage is left)
    for ex in (452, 572):
        fill_ellipse(ex, 442, 27, 31, C("FFFFFF"))
        ellipse_ring(ex, 442, 27, 31, 6, INK)
        disc(ex - 11, 446, 13, C("2B2026"))                # pupils slid toward sofa hole
        disc(ex - 15, 440, 4.5, C("FFFFFF"))
    # raised innocent brows
    ellipse_ring(452, 398, 34, 20, 8, GOLD_D, a0=math.pi * 1.12, a1=math.pi * 1.88)
    ellipse_ring(572, 398, 34, 20, 8, GOLD_D, a0=math.pi * 1.12, a1=math.pi * 1.88)
    # halo of innocence (he insists)
    ellipse_ring(512, 238, 74, 20, 9, C("FFD94D"))
    ellipse_ring(512, 238, 74, 20, 3, C("E8A13C"))
    # one guilty sweat drop betraying the performance
    fill_poly([(700, 372), (722, 416), (678, 416)], C("7FC8E8"))
    disc(700, 414, 22, C("7FC8E8"))
    polyline([(700, 372), (722, 416)], 5, INK)
    polyline([(700, 372), (678, 416)], 5, INK)
    ellipse_ring(700, 414, 22, 22, 5, INK, a0=0, a1=math.pi)
    disc(692, 408, 6, C("FFFFFF"))
    # chest fur zigzags
    polyline([(470, 700), (492, 724), (512, 700), (532, 724), (554, 700)], 5, C("E5C184"))
    polyline([(478, 770), (496, 790), (512, 770), (528, 790), (546, 770)], 5, C("E5C184"))

    # ---- fluff everywhere: on the dog, in the air, on the floor ----
    puff(512, 318, 46)          # hat of stuffing on his head
    puff(648, 398, 34)          # stuck to right ear
    puff(372, 560, 30)          # on left shoulder
    puff(826, 852, 38)          # on tail tip
    puff(150, 640, 44); puff(892, 620, 50); puff(770, 330, 40)
    # fluff trail from the crime scene straight to the suspect
    puff(300, 716, 30); puff(352, 780, 24); puff(392, 852, 20)
    puff(120, 300, 36); puff(660, 190, 30); puff(300, 180, 28)
    puff(196, 934, 58); puff(836, 940, 62); puff(512, 962, 48)
    puff(96, 470, 34); puff(934, 452, 36)
    # small drifting bits
    for x, y, r in [(240, 250, 13), (560, 300, 11), (720, 470, 12), (180, 560, 10),
                    (880, 760, 13), (120, 740, 11), (640, 120, 10), (420, 140, 9),
                    (330, 700, 12), (700, 700, 10)]:
        puff(x, y, r)

def write_png(path):
    # box downsample 2x
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3; r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 2 * x * 3; i1 = r1 + 2 * x * 3
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    n = write_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote entry.png {W}x{H} {n} bytes")

if __name__ == "__main__":
    main()
