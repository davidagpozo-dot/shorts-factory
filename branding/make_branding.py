"""Genera la foto de perfil (800x800) y el banner (2560x1440) del canal Yisi Knows."""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
YELLOW, WHITE, C0, C1 = (255, 229, 0), (255, 255, 255), (18, 16, 72), (110, 30, 170)
font = lambda s: ImageFont.truetype(BOLD, s)  # noqa: E731


def gradient(w, h):
    img = Image.new("RGB", (w, h))
    px = img.load()
    cx, cy, rmax = w * 0.5, h * 0.45, math.hypot(w, h) * 0.6
    for y in range(h):
        for x in range(w):
            t = min(math.hypot(x - cx, y - cy) / rmax, 1)
            px[x, y] = tuple(int(C1[i] * (1 - t) + C0[i] * t) for i in range(3))
    return img


def glow_text(img, xy, text, f, fill, stroke=0, glow=(255, 229, 0), anchor="mm"):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=f, fill=glow + (170,), anchor=anchor, stroke_width=stroke + 6)
    img.paste(layer.filter(ImageFilter.GaussianBlur(28)), (0, 0), layer.filter(ImageFilter.GaussianBlur(28)))
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def sprinkle(img, n, area_ok, seed=7):
    """Signos de interrogación y estrellas tenues de fondo."""
    rnd = random.Random(seed)
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rnd.randint(0, w), rnd.randint(0, h)
        if not area_ok(x, y):
            continue
        if rnd.random() < 0.45:
            d.text((x, y), "?", font=font(rnd.randint(50, 150)), fill=(255, 255, 255, rnd.randint(14, 34)), anchor="mm")
        else:
            r = rnd.randint(2, 6)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(60, 160)))
    img.paste(layer, (0, 0), layer)


# ── Foto de perfil 800x800 (YouTube la recorta en círculo) ──
S = 800
pfp = gradient(S, S)
sprinkle(pfp, 25, lambda x, y: math.hypot(x - S / 2, y - S / 2) > 260)
glow_text(pfp, (S / 2 - 10, S / 2 + 10), "Y", font(560), YELLOW, stroke=12)
d = ImageDraw.Draw(pfp)
d.text((S / 2 + 205, S / 2 - 190), "?", font=font(210), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
pfp.save(OUT / "profile-800.png")

# ── Banner 2560x1440 (zona segura central 1546x423) ──
W, H = 2560, 1440
ban = gradient(W, H)
safe = lambda x, y: not (W / 2 - 900 < x < W / 2 + 900 and H / 2 - 300 < y < H / 2 + 300)  # noqa: E731
sprinkle(ban, 160, safe)
# Todo el texto cabe holgado en la zona segura (1546x423 centrada): bloque de ~300 px de alto
CY = H / 2
f = font(150)
d = ImageDraw.Draw(ban)
w1, w2 = d.textlength("YISI ", font=f), d.textlength("KNOWS", font=f)
x0 = W / 2 - (w1 + w2) / 2
glow_text(ban, (x0, CY - 70), "YISI ", f, WHITE, stroke=7, glow=(160, 120, 255), anchor="lm")
glow_text(ban, (x0 + w1, CY - 70), "KNOWS", f, YELLOW, stroke=7, anchor="lm")
d = ImageDraw.Draw(ban)
d.text((W / 2, CY + 45), "ONE MIND-BLOWING FACT A DAY", font=font(50), fill=WHITE, anchor="mm")
d.rounded_rectangle((W / 2 - 190, CY + 92, W / 2 + 190, CY + 148), radius=28, fill=YELLOW)
d.text((W / 2, CY + 120), "NEW SHORT DAILY", font=font(33), fill=C0, anchor="mm")
ban.save(OUT / "banner-2560x1440.png")
print("ok")

# ── Outro 1080x1920 (los subtítulos van al 62% de alto; YouTube tapa la parte de abajo) ──
OW, OH = 1080, 1920
outro = gradient(OW, OH)
sprinkle(outro, 110, lambda x, y: not (90 < x < OW - 90 and 230 < y < 1330), seed=11)
glow_text(outro, (OW / 2 - 10, 470), "Y", font(430), YELLOW, stroke=11)
d = ImageDraw.Draw(outro)
d.text((OW / 2 + 160, 325), "?", font=font(165), fill=WHITE, anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
f = font(118)
w1, w2 = d.textlength("YISI ", font=f), d.textlength("KNOWS", font=f)
x0 = OW / 2 - (w1 + w2) / 2
glow_text(outro, (x0, 770), "YISI ", f, WHITE, stroke=6, glow=(160, 120, 255), anchor="lm")
glow_text(outro, (x0 + w1, 770), "KNOWS", f, YELLOW, stroke=6, anchor="lm")
d = ImageDraw.Draw(outro)
d.rounded_rectangle((OW / 2 - 290, 890, OW / 2 + 290, 1010), radius=60, fill=YELLOW)
d.text((OW / 2, 951), "FOLLOW ME!", font=font(66), fill=C0, anchor="mm")
d.text((OW / 2, 1070), "@yisiknows", font=font(50), fill=WHITE, anchor="mm")
outro.save(OUT / "outro-1080x1920.png")
