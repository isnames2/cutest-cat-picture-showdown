"""Cutest Cat Picture Showdown — entry program.

Draws one cute cat picture procedurally with the Python standard
library only and writes it to /output/entry.png (1024x1024 PNG).

The scene: Mochi, a ginger kitten, wedged into a cardboard box that
is clearly too small for him, caught mid-yawn, one paw hooked over
the box edge and a red yarn ball beside him.

Deterministic: no randomness, no clock, no network. The same bytes
come out on every run.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 244, 224)
CREAM_BOT = (255, 226, 196)
SUN = (255, 238, 190)
RUG = (243, 203, 168)
SHADOW = (120, 84, 52)
BOX = (198, 142, 84)
BOX_DARK = (172, 118, 64)
BOX_LIGHT = (216, 164, 102)
BOX_INNER = (122, 82, 46)
TAPE = (228, 192, 132)
FUR = (245, 166, 90)
FUR_LIGHT = (255, 222, 178)
FUR_DARK = (214, 120, 52)
EAR_PINK = (255, 170, 180)
NOSE = (232, 110, 130)
TONGUE = (240, 130, 140)
MOUTH = (96, 52, 52)
EYE = (58, 40, 30)
BLUSH = (255, 150, 150)
YARN = (214, 69, 80)
YARN_DARK = (168, 44, 54)
HEART = (240, 120, 140)
TEXT = (122, 82, 60)
WHISKER = (120, 88, 66)
WHITE = (255, 255, 255)

canvas = bytearray(W * H * 3)


def _set(x, y, rgb):
    i = (y * W + x) * 3
    canvas[i] = rgb[0]
    canvas[i + 1] = rgb[1]
    canvas[i + 2] = rgb[2]


def _blend(x, y, rgb, alpha):
    i = (y * W + x) * 3
    canvas[i] = int(canvas[i] * (1 - alpha) + rgb[0] * alpha)
    canvas[i + 1] = int(canvas[i + 1] * (1 - alpha) + rgb[1] * alpha)
    canvas[i + 2] = int(canvas[i + 2] * (1 - alpha) + rgb[2] * alpha)


def span(y, x0, x1, rgb, alpha=1.0):
    """Fill one horizontal run of pixels."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if alpha >= 1.0:
        for x in range(x0, x1 + 1):
            _set(x, y, rgb)
    else:
        for x in range(x0, x1 + 1):
            _blend(x, y, rgb, alpha)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0):
    """Filled ellipse."""
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (y - cy) / ry
        if abs(dy) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        span(y, cx - dx, cx + dx, rgb, alpha)


def circle(cx, cy, r, rgb, alpha=1.0):
    ellipse(cx, cy, r, r, rgb, alpha)


def rect(x0, y0, x1, y1, rgb, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        span(y, x0, x1, rgb, alpha)


def poly(points, rgb, alpha=1.0):
    """Filled polygon via scanlines."""
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if y0 == y1:
                continue
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        if len(xs) >= 2:
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                span(y, xs[k], xs[k + 1], rgb, alpha)


def thick_line(x0, y0, x1, y1, r, rgb, alpha=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, rgb, alpha)


def thin_line(x0, y0, x1, y1, rgb, alpha=0.8):
    """1px Bresenham line."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        if 0 <= x < W and 0 <= y < H:
            _blend(x, y, rgb, alpha)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


# ------------------------------------------------------- tiny 5x7 font
# Only the letters the caption needs: "this box is mine now".
FONT = {
    "t": (0b00100, 0b00100, 0b01110, 0b00100, 0b00100, 0b00100, 0b00010),
    "h": (0b01000, 0b01000, 0b01110, 0b01010, 0b01010, 0b01010, 0b01010),
    "i": (0b00100, 0b00000, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110),
    "s": (0b01110, 0b10001, 0b10000, 0b01110, 0b00001, 0b10001, 0b01110),
    "b": (0b01000, 0b01000, 0b01110, 0b01010, 0b01010, 0b01010, 0b01110),
    "o": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "x": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "m": (0b00000, 0b00000, 0b11011, 0b10101, 0b10101, 0b10101, 0b10101),
    "n": (0b00000, 0b00000, 0b01110, 0b01010, 0b01010, 0b01010, 0b01010),
    "e": (0b01110, 0b10001, 0b10000, 0b11110, 0b10000, 0b10000, 0b01110),
    "w": (0b00000, 0b00000, 0b10101, 0b10101, 0b10101, 0b11011, 0b01010),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def draw_text(text, cx, y, scale, rgb):
    """Draw centred text with the tiny font."""
    cell = 6 * scale
    total = len(text) * cell - scale
    x = cx - total // 2
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    rect(x + col * scale, y + row * scale,
                         x + col * scale + scale - 1,
                         y + row * scale + scale - 1, rgb)
        x += cell


def heart(cx, cy, s, rgb, alpha=1.0):
    """Small heart: two circles plus a triangle."""
    circle(cx - int(0.45 * s), cy - int(0.15 * s), int(0.5 * s), rgb, alpha)
    circle(cx + int(0.45 * s), cy - int(0.15 * s), int(0.5 * s), rgb, alpha)
    poly([(cx - int(0.9 * s), cy - int(0.05 * s)),
          (cx + int(0.9 * s), cy - int(0.05 * s)),
          (cx, cy + s)], rgb, alpha)


# ---------------------------------------------------------------- scene
def draw():
    # Warm cream background, gently deeper towards the floor.
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM_TOP[0] * (1 - t) + CREAM_BOT[0] * t)
        g = int(CREAM_TOP[1] * (1 - t) + CREAM_BOT[1] * t)
        b = int(CREAM_TOP[2] * (1 - t) + CREAM_BOT[2] * t)
        span(y, 0, W - 1, (r, g, b))

    # Soft morning sun glow, top left.
    ellipse(170, 140, 300, 220, SUN, 0.45)
    ellipse(170, 140, 190, 140, (255, 246, 210), 0.5)

    # Rug the box sits on.
    ellipse(512, 905, 445, 92, RUG)
    ellipse(512, 905, 445, 92, (255, 255, 255), 0.0)  # no-op keeps order clear
    ellipse(512, 905, 380, 72, (247, 212, 178))

    # Soft shadow under the box.
    ellipse(512, 928, 330, 34, SHADOW, 0.28)

    # Tail curling up beside the box, right side: banded by drawing
    # alternating fur-coloured discs along its curve, pale tip.
    tail_pts = [(848, 836), (906, 756), (928, 668), (912, 584), (868, 528)]
    samples = []
    for i in range(len(tail_pts) - 1):
        x0, y0 = tail_pts[i]
        x1, y1 = tail_pts[i + 1]
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) / 40) + 1
        for s in range(steps):
            t = s / steps
            samples.append((int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)))
    samples.append(tail_pts[-1])
    for i, (tx, ty) in enumerate(samples):
        if i == len(samples) - 1:
            circle(tx, ty, 34, FUR_LIGHT)
        elif (i // 2) % 2 == 1:
            circle(tx, ty, 32, FUR_DARK)
        else:
            circle(tx, ty, 32, FUR)

    # Cardboard box: body, open flaps, dark opening.
    rect(210, 640, 814, 920, BOX)
    rect(210, 640, 814, 664, BOX_LIGHT)          # top rim highlight
    rect(210, 896, 814, 920, BOX_DARK)           # bottom shade
    rect(210, 640, 234, 920, BOX_DARK)           # left edge shade
    rect(790, 640, 814, 920, BOX_DARK)           # right edge shade
    # Packing tape down the middle of the front.
    rect(492, 640, 532, 920, TAPE)
    rect(492, 640, 502, 920, (240, 208, 150))
    # Open flaps sticking out at the top.
    poly([(210, 640), (96, 556), (150, 520), (262, 606)], BOX_LIGHT)
    poly([(814, 640), (928, 556), (874, 520), (762, 606)], BOX_LIGHT)
    poly([(210, 640), (96, 556), (150, 520), (262, 606)], BOX_DARK, 0.0)
    # Dark opening the kitten is wedged into.
    ellipse(512, 648, 300, 52, BOX_INNER)
    ellipse(512, 648, 268, 40, (96, 62, 34))

    # ---- kitten -------------------------------------------------------
    # Ears (behind head).
    poly([(332, 372), (300, 218), (452, 300)], FUR)
    poly([(692, 372), (724, 218), (572, 300)], FUR)
    poly([(348, 342), (326, 252), (420, 306)], EAR_PINK)
    poly([(676, 342), (698, 252), (604, 306)], EAR_PINK)
    # Head.
    ellipse(512, 478, 238, 216, FUR)
    # Forehead stripes: three short vertical tabby marks.
    for (sx, sy) in [(452, 302), (512, 292), (572, 302)]:
        ellipse(sx, sy, 13, 30, FUR_DARK)
    # Cheek fur tufts.
    poly([(300, 560), (268, 600), (312, 606)], FUR_LIGHT)
    poly([(724, 560), (756, 600), (712, 606)], FUR_LIGHT)
    # Muzzle patch.
    ellipse(512, 566, 96, 58, FUR_LIGHT)
    # Blush.
    ellipse(362, 548, 34, 20, BLUSH, 0.55)
    ellipse(662, 548, 34, 20, BLUSH, 0.55)
    # Big round eyes, looking up at the viewer.
    for ex in (424, 600):
        circle(ex, 448, 44, EYE)
        circle(ex, 448, 44, WHITE, 0.0)
        circle(ex - 14, 432, 15, WHITE)
        circle(ex + 12, 462, 7, WHITE)
    # Tiny nose.
    poly([(492, 528), (532, 528), (512, 552)], NOSE)
    # Wide mid-yawn mouth with tongue.
    ellipse(512, 602, 56, 44, MOUTH)
    ellipse(512, 618, 36, 24, TONGUE)
    ellipse(512, 606, 30, 12, (120, 66, 66))
    # Whiskers.
    for (wx0, wy0, wx1, wy1) in [
            (430, 556, 300, 528), (430, 572, 296, 566), (432, 588, 308, 606),
            (594, 556, 724, 528), (594, 572, 728, 566), (592, 588, 716, 606)]:
        thin_line(wx0, wy0, wx1, wy1, WHISKER, 0.75)

    # ---- paws draped over the box edge -------------------------------
    for px in (372, 652):
        ellipse(px, 668, 72, 46, FUR)
        ellipse(px, 668, 72, 46, FUR_LIGHT, 0.0)
        ellipse(px, 692, 52, 22, FUR_LIGHT)
        # Toe beans.
        for (bx, by) in [(px - 26, 690), (px, 698), (px + 26, 690)]:
            circle(bx, by, 9, (255, 170, 175))
    # Yarn strand from the ball to the left paw.
    thick_line(262, 868, 330, 760, 5, YARN_DARK)
    thick_line(330, 760, 372, 700, 5, YARN_DARK)

    # ---- red yarn ball ----------------------------------------------
    circle(252, 880, 64, YARN)
    for (ax, ay, bx, by) in [
            (196, 852, 306, 842), (192, 880, 310, 872),
            (200, 908, 300, 900), (222, 826, 250, 936), (282, 828, 252, 934)]:
        thick_line(ax, ay, bx, by, 4, YARN_DARK, 0.85)
    circle(232, 856, 12, (255, 130, 140), 0.8)

    # ---- floating hearts --------------------------------------------
    heart(150, 250, 26, HEART)
    heart(884, 296, 20, HEART, 0.9)
    heart(846, 168, 15, HEART, 0.85)
    heart(196, 420, 13, HEART, 0.8)
    circle(880, 430, 6, (255, 205, 120))
    circle(140, 560, 5, (255, 205, 120))
    circle(912, 520, 5, (255, 205, 120))

    # Caption: the little story in the frame.
    draw_text("this box is mine now", 512, 962, 3, TEXT)

    # Warm frame.
    for y in range(0, 14):
        span(y, 0, W - 1, (226, 178, 120), 0.9)
        span(H - 1 - y, 0, W - 1, (226, 178, 120), 0.9)
    for x in range(0, 14):
        for y in range(H):
            _blend(x, y, (226, 178, 120), 0.9)
            _blend(W - 1 - x, y, (226, 178, 120), 0.9)


# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += canvas[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, mode=0o755, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"))
    print("wrote %s (%d bytes, %dx%d)" % (
        os.path.join(out_dir, "entry.png"), size, W, H))


if __name__ == "__main__":
    main()
