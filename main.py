#!/usr/bin/env python3
"""World's Worst Guard Dog: a proud dog forms a living ramp so a raccoon
can wheel a wagon of stolen snacks up his back to the kitchen counter.
Pure-stdlib flat cartoon, rendered at 2x and box-downsampled to 1024x1024.
Wordless by design: no text anywhere in the picture.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

# palette
INK    = (43, 32, 40)
WALL   = (23, 107, 115)
WALL_D = (17, 84, 92)
FLOOR  = (232, 176, 106)
FLOOR_D= (205, 142, 78)
CREAM  = (255, 243, 214)
CAB    = (214, 84, 66)
CAB_D  = (176, 60, 48)
TOP    = (255, 224, 168)
DOG    = (244, 172, 74)
DOG_D  = (214, 132, 46)
BELLY  = (255, 230, 184)
EAR    = (146, 84, 44)
NAVY   = (36, 58, 122)
GOLD   = (255, 205, 64)
PINK   = (248, 120, 140)
RAC    = (128, 138, 152)
RAC_D  = (74, 82, 98)
RAC_L  = (226, 232, 240)
RED    = (220, 48, 56)
COOKIE = (196, 128, 66)
CHOC   = (92, 52, 32)
SACK   = (122, 176, 92)
WHITE  = (255, 255, 255)


def px(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(SH, y1)):
        i = (y * SW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    r = max(rx, ry)
    cosr, sinr = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        if not 0 <= y < SH:
            continue
        dy = y - cy
        for x in range(int(cx - r), int(cx + r) + 1):
            if not 0 <= x < SW:
                continue
            dx = x - cx
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            if u * u + v * v <= 1.0:
                i = (y * SW + x) * 3
                buf[i:i + 3] = bytes(c)


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring_ellipse(cx, cy, rx, ry, c, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, c, rot)


def capsule(x0, y0, x1, y1, r, c):
    """Thick line segment with round caps."""
    minx, maxx = min(x0, x1) - r, max(x0, x1) + r
    miny, maxy = min(y0, y1) - r, max(y0, y1) + r
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for yy in range(int(miny * S), int(maxy * S) + 1):
        if not 0 <= yy < SH:
            continue
        y = yy / S
        for xx in range(int(minx * S), int(maxx * S) + 1):
            if not 0 <= xx < SW:
                continue
            x = xx / S
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            ddx, ddy = x - (x0 + t * dx), y - (y0 + t * dy)
            if ddx * ddx + ddy * ddy <= r * r:
                i = (yy * SW + xx) * 3
                buf[i:i + 3] = bytes(c)


def ocapsule(x0, y0, x1, y1, r, c, ow=7):
    capsule(x0, y0, x1, y1, r + ow, INK)
    capsule(x0, y0, x1, y1, r, c)


def poly(points, c, outline=True, ow=7):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not 0 <= y < SH:
            continue
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[i]), int(nodes[i + 1])
            row = bytes(c) * max(0, min(SH, xb) - max(0, xa))
            j = (y * SW + max(0, xa)) * 3
            buf[j:j + len(row)] = row
    if outline:
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            capsule(x0, y0, x1, y1, ow / 2, INK)


def arc(cx, cy, r, a0, a1, width, c):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], width / 2, c)
        prev = p


def heart(cx, cy, r, c):
    disc(cx - r * 0.45, cy - r * 0.25, r * 0.55, c)
    disc(cx + r * 0.45, cy - r * 0.25, r * 0.55, c)
    poly([(cx - r * 0.95, cy - r * 0.05), (cx + r * 0.95, cy - r * 0.05),
          (cx, cy + r)], c, outline=False)


def sparkle(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], c, outline=False)


def cookie(cx, cy, r, rot=0.0):
    ring_ellipse(cx, cy, r, r * 0.92, COOKIE, rot, ow=5)
    for dx, dy in [(-0.4, -0.3), (0.25, -0.45), (0.45, 0.25),
                   (-0.15, 0.35), (-0.55, 0.25), (0.05, 0.0)]:
        disc(cx + dx * r, cy + dy * r, r * 0.16, CHOC)


# ---------------------------------------------------------------- scene
def background():
    fill_rect(0, 0, W, 800, WALL)
    fill_rect(0, 800, W, H, FLOOR)
    for i in range(6):                      # floor planks
        fill_rect(0, 800 + i * 38, W, 804 + i * 38, FLOOR_D)
    # wall tiles hint (subtle, uncluttered)
    for x in range(0, W, 128):
        fill_rect(x, 0, x + 4, 800, WALL_D)
    fill_rect(0, 796, W, 806, INK)
    # window with moon, top-left
    ring_ellipse(150, 150, 92, 92, (16, 52, 78), ow=9)
    disc(182, 122, 34, CREAM)
    disc(162, 110, 30, (16, 52, 78))
    for sx, sy in [(96, 96), (118, 196), (210, 190), (88, 150)]:
        sparkle(sx, sy, 11, GOLD)
    # hanging lamp
    capsule(560, 0, 560, 92, 5, INK)
    poly([(505, 150), (615, 150), (582, 88), (538, 88)], GOLD)
    disc(560, 158, 20, CREAM)
    for lx in (512, 560, 608):
        capsule(lx, 186, lx + (lx - 560) // 3, 216, 5, GOLD)


def counter():
    # cabinet block on the right
    fill_rect(726, 452, 1024, 884, CAB)
    poly([(726, 452), (1024, 452), (1024, 884), (726, 884)], CAB, outline=False)
    for (x0, y0, x1, y1) in [(748, 500, 862, 660), (884, 500, 1002, 660),
                             (748, 690, 862, 852), (884, 690, 1002, 852)]:
        fill_rect(x0, y0, x1, y1, CAB_D)
        fill_rect(x0 + 10, y0 + 10, x1 - 10, y1 - 10, CAB)
    for hx, hy in [(842, 580), (904, 580), (842, 770), (904, 770)]:
        disc(hx, hy, 10, GOLD)
    poly([(726, 452), (1024, 452), (1024, 884), (726, 884)], CAB, outline=True, ow=9)
    for (x0, y0, x1, y1) in [(748, 500, 862, 660), (884, 500, 1002, 660),
                             (748, 690, 862, 852), (884, 690, 1002, 852)]:
        fill_rect(x0, y0, x1, y1, CAB_D)
        fill_rect(x0 + 10, y0 + 10, x1 - 10, y1 - 10, CAB)
    for hx, hy in [(842, 580), (904, 580), (842, 770), (904, 770)]:
        disc(hx, hy, 10, GOLD)
    # countertop slab
    poly([(700, 414), (1024, 414), (1024, 462), (700, 462)], TOP, ow=9)
    # cookie jar on top (lid knocked askew, cookies escaping)
    poly([(884, 300), (986, 300), (976, 414), (894, 414)], (168, 216, 228), ow=8)
    cookie(922, 372, 30)
    cookie(958, 340, 26)
    cookie(918, 322, 22)
    ellipse(930, 290, 56, 18, INK, rot=-0.22)
    ellipse(930, 288, 50, 14, RED, rot=-0.22)
    disc(922, 268, 14, RED)
    # cheese wedge on counter
    poly([(820, 414), (884, 414), (884, 366)], GOLD, ow=7)
    disc(862, 398, 10, (222, 168, 40))
    disc(842, 406, 7, (222, 168, 40))


def stool():
    # stool under the dog's hindquarters
    poly([(196, 700), (372, 700), (356, 742), (212, 742)], EAR, ow=8)
    ocapsule(232, 742, 214, 888, 15, EAR)
    ocapsule(336, 742, 354, 888, 15, EAR)
    capsule(222, 824, 348, 824, 8, EAR)


def dog():
    # tail wagging high at far left, motion arcs
    arc(116, 566, 92, -2.4, -0.7, 10, CREAM)
    arc(116, 566, 124, -2.3, -0.9, 10, CREAM)
    ocapsule(226, 652, 126, 520, 32, DOG)
    capsule(158, 552, 126, 520, 28, BELLY)

    # hind leg dangling off the stool
    ocapsule(292, 724, 262, 842, 38, DOG)
    ring_ellipse(256, 860, 52, 30, BELLY, ow=7)
    for tx in (226, 256, 286):
        capsule(tx, 842, tx, 860, 4, INK)

    # main body: a steep living ramp, rump on the stool, shoulders high
    ocapsule(252, 664, 632, 482, 112, DOG, ow=9)
    # sagging belly brushing toward the floor mid-ramp
    ellipse(430, 706, 150, 84, DOG, rot=-0.16)
    ellipse(436, 722, 122, 62, BELLY, rot=-0.16)
    # darker back stripe: the road the wagon rolls up
    capsule(282, 574, 606, 408, 24, DOG_D)
    # spots
    ellipse(380, 628, 42, 30, EAR, rot=-0.4)
    ellipse(548, 566, 32, 24, EAR, rot=-0.3)

    # far front leg stretched right onto the countertop (paw drawn later)
    ocapsule(624, 528, 786, 446, 32, DOG_D)

    # head, turned to viewer, beside the counter
    ring_ellipse(682, 362, 116, 102, DOG, ow=9)
    # floppy ear
    ring_ellipse(584, 368, 40, 86, EAR, rot=0.35, ow=8)
    ellipse(588, 382, 22, 60, (178, 112, 62), rot=0.35)
    # muzzle
    ring_ellipse(700, 424, 76, 52, BELLY, ow=7)
    ring_ellipse(700, 394, 34, 24, INK, ow=0)
    ellipse(688, 386, 12, 8, (120, 110, 120))
    # huge proud grin, tongue lolling out one side, rounded tip
    arc(700, 416, 54, 0.2, math.pi - 0.2, 9, INK)
    poly([(714, 448), (762, 442), (764, 500), (718, 506)], PINK, ow=7)
    ellipse(741, 504, 24, 18, PINK)
    capsule(740, 458, 741, 496, 5, (214, 84, 108))
    # eyes: one blissfully shut, one bright and proud
    arc(640, 352, 24, math.pi * 1.05, math.pi * 1.95, 11, INK)
    disc(742, 334, 16, INK)
    disc(748, 327, 6, WHITE)
    arc(742, 306, 28, math.pi * 1.15, math.pi * 1.85, 9, INK)   # raised brow
    # cheek blush
    ellipse(606, 418, 25, 15, (250, 160, 140))
    ellipse(788, 412, 23, 14, (250, 160, 140))
    # askew guard cap, tilted hard, short brim
    poly([(588, 292), (628, 204), (744, 184), (798, 254), (752, 294),
          (640, 312)], NAVY, ow=8)
    poly([(738, 282), (828, 254), (836, 284), (752, 316)], NAVY, ow=8)  # brim
    disc(698, 242, 23, GOLD)
    sparkle(698, 242, 14, NAVY)
    capsule(640, 312, 752, 294, 7, GOLD)

    # front paw planted proudly on the countertop slab
    ring_ellipse(800, 440, 46, 27, BELLY, rot=-0.12, ow=7)
    for tx in (776, 800, 824):
        capsule(tx, 424, tx, 442, 4, INK)

    # near front paw: big fist, short chunky thumbs-up
    ocapsule(632, 588, 694, 656, 36, DOG)
    ring_ellipse(706, 668, 50, 44, BELLY, ow=8)
    ocapsule(736, 642, 756, 604, 24, BELLY)          # short chunky thumb
    for fx in (682, 706, 730):
        capsule(fx, 640, fx, 664, 5, INK)            # curled fingers


def raccoon_and_wagon():
    # striped tail curling up behind, left
    ocapsule(292, 548, 206, 540, 32, RAC)
    ocapsule(206, 540, 172, 462, 30, RAC)
    capsule(228, 518, 228, 570, 11, RAC_D)     # tail bands across the tail
    capsule(178, 496, 208, 480, 11, RAC_D)
    capsule(158, 462, 184, 444, 10, RAC_D)
    disc(170, 452, 24, RAC_L)

    # wagon on the dog's back, tilted with the slope; bed and loot first,
    # then big wheels in front so they read at a glance
    poly([(392, 438), (578, 366), (596, 422), (410, 496)], RED, ow=8)
    poly([(392, 438), (578, 366), (584, 390), (400, 464)], (244, 96, 100), ow=6)
    # snack sack + cookie pile heaped in the wagon
    poly([(466, 398), (474, 326), (508, 300), (542, 326), (550, 384)], SACK, ow=7)
    cookie(508, 296, 26)
    cookie(434, 410, 34)
    cookie(486, 384, 30)
    cookie(544, 364, 28)
    cookie(462, 368, 26)
    for wx, wy in [(436, 500), (556, 436)]:
        disc(wx, wy, 42, INK)
        disc(wx, wy, 26, GOLD)
        capsule(wx - 20, wy, wx + 20, wy, 7, INK)
        capsule(wx, wy - 20, wx, wy + 20, 7, INK)
        disc(wx, wy, 10, INK)
    # push handle from wagon rear down to the raccoon's paws
    capsule(404, 466, 362, 486, 9, INK)
    capsule(416, 492, 374, 514, 9, INK)

    # raccoon body leaning hard into the push, feet braced on the rump
    ring_ellipse(322, 528, 70, 84, RAC, rot=0.42, ow=8)
    ellipse(342, 552, 43, 56, RAC_L, rot=0.42)
    # legs braced against the slope
    ocapsule(296, 600, 254, 660, 23, RAC_D)
    ring_ellipse(246, 668, 34, 20, RAC_D, ow=6)
    ocapsule(362, 604, 398, 656, 23, RAC_D)
    ring_ellipse(406, 664, 34, 20, RAC_D, ow=6)
    # arms locked straight, shoving the wagon handle uphill
    ocapsule(374, 498, 404, 472, 21, RAC)
    disc(408, 470, 19, RAC_D)
    ocapsule(370, 540, 406, 514, 21, RAC)
    disc(410, 512, 19, RAC_D)
    # head with bandit mask, smug grin
    ring_ellipse(348, 408, 70, 62, RAC, ow=8)
    poly([(294, 362), (314, 306), (344, 346)], RAC, ow=7)     # ears
    poly([(376, 344), (412, 302), (420, 358)], RAC, ow=7)
    poly([(304, 354), (318, 324), (334, 348)], PINK, outline=False)
    poly([(386, 340), (406, 318), (410, 350)], PINK, outline=False)
    ellipse(354, 404, 60, 33, RAC_D, rot=-0.06)               # mask
    ellipse(354, 448, 43, 29, RAC_L)                          # muzzle
    ellipse(331, 400, 14, 11, WHITE)                          # half-lidded,
    ellipse(384, 398, 14, 11, WHITE)                          # smug eyes
    disc(337, 402, 7, INK)                                    # glancing
    disc(390, 400, 7, INK)                                    # toward loot
    capsule(318, 392, 344, 390, 7, RAC_D)                     # heavy lids
    capsule(371, 390, 397, 388, 7, RAC_D)
    ring_ellipse(356, 438, 16, 12, INK, ow=0)                 # nose
    arc(364, 446, 26, 0.15, math.pi * 0.62, 8, INK)           # smug smirk
    ellipse(298, 442, 18, 12, (250, 160, 140))


def crumbs_and_sparkles():
    # crumb trail down the dog's back behind the wagon
    for cx, cy, r in [(438, 540, 9), (472, 560, 7), (512, 578, 10),
                      (402, 566, 6), (556, 592, 7), (604, 606, 9),
                      (356, 880, 8), (420, 896, 10), (496, 884, 7)]:
        disc(cx, cy, r, COOKIE)
        disc(cx - r // 3, cy - r // 3, max(2, r // 3), CHOC)
    heart(452, 196, 28, PINK)
    heart(836, 150, 24, PINK)
    heart(330, 180, 20, (250, 160, 180))
    sparkle(640, 150, 20, GOLD)
    sparkle(170, 330, 18, GOLD)
    sparkle(900, 540, 16, GOLD)


def render():
    background()
    counter()
    stool()
    dog()
    raccoon_and_wagon()
    crumbs_and_sparkles()


def write_png(path):
    # box downsample 2x2
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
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


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    render()
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
