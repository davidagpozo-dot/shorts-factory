"""«Una de estas curiosidades es mentira»: wombat, lagarto cornudo, rana del bosque y avestruz."""
from __future__ import annotations

import math
import random

import skia

from .engine import (H, PLUS, TAU, W, back, clamp, col, ease, fill, glow, lerp, linear, path, radial, stroke, text,
                     vignette, wob)

INK = "#1b1220"
YEL = "#ffe500"
AMBIENCE = "quiz"


def ink(w=9):
    return stroke(col(INK), w)


def shape(c, p, paint, w=9):
    c.drawPath(p, paint)
    c.drawPath(p, ink(w))


def oval(x, y, rx, ry):
    return skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry)


def eye(c, x, y, r, look=(0, 0), blink=0.0, mood=0.0):
    """mood >0 párpado (concentrado), <0 ojo muy abierto."""
    r *= 1 + .25 * max(-mood, 0)
    c.drawCircle(x, y, r, fill(0xFFFFFFFF))
    c.save()
    c.clipPath(skia.Path().addCircle(x, y, r), skia.ClipOp.kIntersect, True)
    c.drawCircle(x + look[0] * r * .4, y + look[1] * r * .4, r * (.58 - .15 * max(-mood, 0)), fill(col("#0c0810")))
    c.drawCircle(x + look[0] * r * .4 + r * .2, y + look[1] * r * .4 - r * .22, r * .18, fill(0xFFFFFFFF))
    lid = clamp(max(blink, max(mood, 0) * .5))
    if lid > 0:
        c.drawRect(skia.Rect.MakeLTRB(x - 2 * r, y - 2 * r, x + 2 * r, y - r + 2 * r * lid), fill(col(INK, .92)))
    c.restore()
    c.drawCircle(x, y, r, ink(r * .22))


def blinks(t, every=2.3, off=.9):
    u = (t + off) % every
    return clamp(1 - abs(u - every / 2) / .09)


def shake(t, t0, amp=14, dur=.4):
    k = clamp(1 - (t - t0) / dur) if t >= t0 else 0
    return amp * k * math.sin(t * 90), amp * k * math.cos(t * 77)


def zoom(c, k, x=W / 2, y=H / 2):
    c.translate(x, y)
    c.scale(k, k)
    c.translate(-x, -y)


# ── fondos ─────────────────────────────────────────────────────────────────
def hills(c, y, amp, color, seed, off=0.0, step=180):
    p = skia.Path()
    p.moveTo(-60, H + 60)
    for i in range(0, (W + 160) // 20):
        x = i * 20 - 60
        p.lineTo(x, y + amp * math.sin((x + off) / step + seed) + amp * .45 * math.sin((x + off) / (step * .43) + seed * 2))
    p.lineTo(W + 80, H + 60)
    p.close()
    c.drawPath(p, fill(col(color)))


def rays(c, x, y, t, hex_, a, n=14):
    c.save()
    c.translate(x, y)
    c.rotate(t * 7)
    for i in range(n):
        c.save()
        c.rotate(i * 360 / n)
        c.drawPath(path(("m", 0, 0), ("l", 1700, -130), ("l", 1700, 130), "z"), fill(col(hex_, a)))
        c.restore()
    c.restore()


def outback(c, t):
    c.drawPaint(fill(0xFFFFFFFF, shader=linear(0, 1250, [col("#3b1d5e"), col("#c24a5a"), col("#ffb25c")])))
    c.drawCircle(780, 640, 170, fill(col("#ffe9a8")))
    glow(c, 780, 640, 620, "#ffcf70", .5)
    hills(c, 900, 26, "#7a3350", 1, t * 8)
    hills(c, 985, 20, "#5a2740", 3, t * 16)
    c.drawRect(skia.Rect.MakeLTRB(0, 1040, W, H), fill(0xFFFFFFFF, shader=linear(1040, H, [col("#b9603a"), col("#5e2a2b")])))
    r = random.Random(3)
    for _ in range(26):
        x, y = r.uniform(0, W), r.uniform(1075, 1880)
        k = .5 + (y - 1040) / 800
        for a in (-18, 0, 18):
            c.drawLine(x, y, x + a * k + 4 * wob(t, .4, x), y - 36 * k, stroke(col("#e0a050", .7), 5 * k))


def desert(c, t):
    c.drawPaint(fill(0xFFFFFFFF, shader=linear(0, 1200, [col("#1277a8"), col("#5cc4d4"), col("#fbe6b0")])))
    glow(c, 240, 330, 700, "#fff3b0", .45)
    for x, h, w in ((90, 330, 210), (480, 210, 260), (900, 390, 250)):
        shape(c, path(("m", x - w * .75, 1000), ("l", x - w * .5, 1000 - h), ("l", x + w * .5, 1000 - h), ("l", x + w * .75, 1000), "z"),
              fill(0xFFFFFFFF, shader=linear(1000 - h, 1000, [col("#d9714a"), col("#a8492f")])), 0.01)
    c.drawRect(skia.Rect.MakeLTRB(0, 990, W, H), fill(0xFFFFFFFF, shader=linear(990, H, [col("#eebd77"), col("#a5653a")])))
    for x, y, s in ((985, 1010, 1.0), (60, 1010, .75)):
        for pts in ((0, 0, 0, -230), (0, -90, -62, -90), (-62, -90, -62, -160), (0, -60, 58, -60), (58, -60, 58, -135)):
            c.drawLine(x + pts[0] * s, y + pts[1] * s, x + pts[2] * s, y + pts[3] * s, stroke(col(INK), 56 * s))
        for pts in ((0, 0, 0, -230), (0, -90, -62, -90), (-62, -90, -62, -160), (0, -60, 58, -60), (58, -60, 58, -135)):
            c.drawLine(x + pts[0] * s, y + pts[1] * s, x + pts[2] * s, y + pts[3] * s, stroke(col("#3f8a55"), 40 * s))


def forest(c, t, spring=0.0):
    def mix(a, b):
        A, B = (int(a[1:], 16), int(b[1:], 16))
        return col("#%06x" % sum(int(lerp(A >> k & 255, B >> k & 255, spring)) << k for k in (16, 8, 0)))
    c.drawPaint(fill(0xFFFFFFFF, shader=linear(0, 1150, [mix("#16305c", "#2a86b8"), mix("#6fa6cf", "#bfe9d2")])))
    glow(c, 820, 360, 600, "#fff6c8", .55 * spring + .1)
    r = random.Random(8)
    for layer, (hx, sx) in enumerate((("#4a78a4", "#5fa587"), ("#284f78", "#2f7a55"))):
        for i in range(9):
            x, h = i * 140 - 40 + layer * 66 + r.uniform(-20, 20), r.uniform(300, 520) - layer * 40
            for k in range(3):
                y = 1010 - h * .27 * k
                hw = (105 - 24 * k)
                c.drawPath(path(("m", x - hw, y), ("l", x, y - h * .45), ("l", x + hw, y), "z"), fill(mix(hx, sx)))
                if spring < 1:
                    c.drawPath(path(("m", x - hw * .4, y - h * .27), ("l", x, y - h * .45), ("l", x + hw * .4, y - h * .27), "z"),
                               fill(col("#eaf6ff", .8 * (1 - spring))))
    c.drawRect(skia.Rect.MakeLTRB(0, 1000, W, H), fill(0xFFFFFFFF, shader=linear(1000, H, [mix("#eef8ff", "#7cc26a"), mix("#6d9cc4", "#2c6b45")])))
    r = random.Random(4)
    for _ in range(90):  # nieve
        x, y, z, ph = r.random(), r.random(), r.random(), r.random() * TAU
        c.drawCircle(x * W + 30 * wob(t, .2, ph), (y * H + t * (90 + 160 * z)) % H, 3 + 8 * z, fill(col("#ffffff", .85 * (1 - spring))))


def savanna(c, t, base=1010):
    c.drawPaint(fill(0xFFFFFFFF, shader=linear(0, 1100, [col("#2b8fc9"), col("#9fdcdf"), col("#fff0b8")])))
    glow(c, 830, 380, 620, "#fff6c0", .6)
    hills(c, 930, 18, "#c9a94f", 2, t * 6)
    for x, y, s in ((170, 955, 1.0), (930, 945, .7)):
        c.drawPath(path(("m", x - 14 * s, y), ("q", x, y - 120 * s, x - 34 * s, y - 210 * s), ("l", x + 30 * s, y - 210 * s), ("q", x + 14 * s, y - 100 * s, x + 16 * s, y), "z"), fill(col("#5b3a2a")))
        c.drawOval(oval(x, y - 235 * s, 190 * s, 46 * s), fill(col("#4c7a3a")))
        c.drawOval(oval(x + 40 * s, y - 275 * s, 120 * s, 36 * s), fill(col("#5f9446")))
    c.drawRect(skia.Rect.MakeLTRB(0, base, W, H), fill(0xFFFFFFFF, shader=linear(base, H, [col("#e8c265"), col("#8f5a30")])))


# ── personajes (origen = punto de apoyo en el suelo, miran a la derecha) ───
def shadow(c, w, a=.3):
    c.drawOval(oval(0, 4, w, w * .12), fill(col("#000000", a), 10))


def cube(c, x, y, s, rot=0.0, shine=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    a, b = s * .5, s * .32
    faces = (((-a, -a), (a, -a), (a, a), (-a, a), "#8a5a34"), ((-a, -a), (-a + b, -a - b), (a + b, -a - b), (a, -a), "#b98250"),
             ((a, -a), (a + b, -a - b), (a + b, a - b), (a, a), "#5d3a22"))
    for p0, p1, p2, p3, h in faces:
        shape(c, path(("m", *p0), ("l", *p1), ("l", *p2), ("l", *p3), "z"), fill(col(h)), max(s * .075, 3))
    if shine:
        for k in range(4):
            q = k * math.pi / 2 + .6
            c.drawLine(math.cos(q) * s * 1.05, math.sin(q) * s * 1.05, math.cos(q) * s * 1.35, math.sin(q) * s * 1.35,
                       stroke(col("#fff7a8", shine), s * .09))
    c.restore()


def wombat(c, x, y, s, t, push=0.0, happy=0.0, look=(.4, 0), xray=0.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    shadow(c, 270)
    c.translate(4 * push * math.sin(t * 60), 0)
    for lx, d in ((-150, 1), (90, 1), (-95, 0), (150, 0)):
        shape(c, path(("m", lx - 38, -80), ("l", lx - 40, -8), ("q", lx, 12, lx + 48, -8), ("l", lx + 40, -80), "z"),
              fill(col("#5b3d31" if d else "#7d5745")), 8)
    k = 1 + .02 * wob(t, .8) + .05 * push
    c.save()
    c.scale(1, k)
    body = path(("m", -250, -150), ("c", -262, -290, -120, -338, 20, -322), ("c", 120, -330, 212, -300, 226, -190),
                ("c", 230, -80, 120, -46, -20, -46), ("c", -150, -40, -240, -60, -250, -150), "z")
    shape(c, body, fill(0xFFFFFFFF, shader=radial(20, -260, 380, [(0, col("#b98a6c")), (.6, col("#8f6650")), (1, col("#694536"))])))
    c.save()
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    r = random.Random(2)
    for _ in range(60):
        fx, fy = r.uniform(-240, 150), r.uniform(-320, -60)
        c.drawLine(fx, fy, fx - 16, fy + 9, stroke(col("#4d3226", .35), 5))
    if xray:
        c.drawOval(oval(-60, -170, 175, 92), fill(col("#ff9fa8", .9 * xray), 5))
        gut = path(("m", 80, -215), ("c", -20, -262, -60, -190, 10, -178), ("c", 90, -160, 60, -110, -30, -130), ("c", -110, -150, -150, -190, -235, -150))
        c.drawPath(gut, stroke(col("#8f2f45", xray), 62))
        c.drawPath(gut, stroke(col("#ffc2c4", xray), 48))
        pm = skia.PathMeasure(gut, False)
        for i in range(5):
            u = (i / 5 + t * .16) % 1
            q, tan = pm.getPosTan(pm.getLength() * u)
            if u < .5:  # entra redondo y sale con esquinas
                c.drawCircle(q.x(), q.y(), 17, fill(col("#8a5a34", xray)))
            else:
                cube(c, q.x(), q.y(), 30, math.degrees(math.atan2(tan.y(), tan.x())))
    c.restore()
    c.restore()
    # cabeza
    c.translate(178, -205 + 5 * wob(t, .8) + 8 * push)
    c.rotate(5 * push + 2 * wob(t, .4))
    for ex in (-46, 44):
        shape(c, path(("m", ex - 34, -86), ("q", ex - 22, -168, ex + 16, -150), ("q", ex + 46, -128, ex + 32, -80), "z"), fill(col("#8f6650")), 8)
        c.drawOval(oval(ex + 3, -112, 13, 24), fill(col("#d79a92")))
    head = path(("m", -112, -4), ("c", -118, -96, -40, -122, 22, -112), ("c", 96, -104, 132, -50, 130, 10), ("c", 126, 72, 60, 86, 0, 84),
                ("c", -70, 84, -108, 54, -112, -4), "z")
    shape(c, head, fill(0xFFFFFFFF, shader=radial(20, -50, 190, [(0, col("#c69a7b")), (1, col("#86604b"))])))
    if push > .3:
        for ex in (-22, 74):
            d = 1 if ex < 0 else -1
            c.drawPath(path(("m", ex - 20 * d, -44), ("l", ex + 16 * d, -28), ("l", ex - 20 * d, -12)), ink(9))
    elif happy > .5:
        for ex in (-22, 74):
            c.drawPath(path(("m", ex - 21, -18), ("q", ex, -50, ex + 21, -18)), ink(10))
    else:
        for ex in (-22, 74):
            eye(c, ex, -28, 20, look, blinks(t))
    c.drawOval(oval(36, 14, 40, 27), fill(col("#33212a")))
    c.drawOval(oval(26, 5, 13, 6), fill(col("#ffffff", .4)))
    if push > .3:
        c.drawPath(path(("m", 10, 58), ("q", 24, 48, 36, 58), ("q", 50, 66, 64, 56)), ink(7))
    else:
        c.drawPath(path(("m", 2, 46), ("q", 36, 72 + 10 * happy, 70, 46)), ink(7))
    for ex in (-66, 104):
        c.drawCircle(ex, 20, 19, fill(col("#ff8f80", .45 + .4 * push), 6))
    c.restore()


def lizard(c, x, y, s, t, shoot=0.0, look=(1, 0), alarm=0.0):
    """Lagarto cornudo. Devuelve la posición del ojo en pantalla."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    shadow(c, 290)
    puff = 1 + .04 * wob(t, .9) + .08 * alarm
    shape(c, path(("m", -190, -92), ("c", -270, -80, -320, -40, -400, -52), ("c", -330, -4, -260, -18, -180, -40), "z"), fill(col("#b57c44")))
    for lx, dk in ((-140, 1), (110, 1), (-80, 0), (160, 0)):
        c.drawPath(path(("m", lx, -60), ("q", lx - 34, -40, lx - 18, -8), ("l", lx + 36, -6)), stroke(col(INK), 46))
        c.drawPath(path(("m", lx, -60), ("q", lx - 34, -40, lx - 18, -8), ("l", lx + 36, -6)), stroke(col("#94602f" if dk else "#c48a50"), 29))
    c.save()
    c.scale(1, puff)
    for i in range(10):  # flecos espinosos
        u = i / 9
        bx, by = lerp(-205, 160, u), -92 - 128 * math.sin(math.pi * lerp(.08, .93, u))
        shape(c, path(("m", bx - 17, by + 12), ("l", bx - 12, by - 34), ("l", bx + 19, by + 8), "z"), fill(col("#f3d9a0")), 6)
    body = path(("m", -222, -84), ("c", -170, -220, -20, -248, 90, -206), ("c", 170, -180, 200, -120, 180, -70), ("c", 120, -14, -140, -10, -222, -84), "z")
    shape(c, body, fill(0xFFFFFFFF, shader=linear(-240, -20, [col("#d9a263"), col("#c0813f"), col("#f1d6a2")])))
    c.save()
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    for bx, by, r in ((-130, -130, 34), (-40, -176, 38), (60, -164, 34), (-60, -98, 24), (40, -92, 26), (130, -120, 24)):
        c.drawCircle(bx, by, r, fill(col("#7c4a26", .7)))
        c.drawCircle(bx, by, r * .55, fill(col("#a5683a", .8)))
    c.restore()
    c.restore()
    c.save()
    c.translate(196, -150 - 14 * alarm)
    c.rotate(-8 * shoot + 2 * wob(t, .5))
    for a, ln in ((-168, 74), (-146, 104), (-122, 98), (-98, 70)):  # corona de cuernos
        q = math.radians(a)
        bx, by = -14 + 62 * math.cos(q), -14 + 60 * math.sin(q)
        nx, ny = -math.sin(q) * 19, math.cos(q) * 19
        shape(c, path(("m", bx - nx, by - ny), ("l", bx + math.cos(q) * ln, by + math.sin(q) * ln), ("l", bx + nx, by + ny), "z"), fill(col("#fbe8bd")), 7)
    head = path(("m", -78, 10), ("c", -84, -72, 0, -94, 58, -64), ("c", 116, -44, 140, -8, 134, 22), ("c", 122, 62, 10, 74, -40, 60), ("c", -66, 52, -76, 34, -78, 10), "z")
    shape(c, head, fill(0xFFFFFFFF, shader=radial(20, -30, 150, [(0, col("#e6b577")), (1, col("#b87a3e"))])))
    c.drawPath(path(("m", 132, 26), ("q", 60, 40 - 14 * alarm, 6, 30)), ink(7))
    c.drawCircle(116, -6, 5, fill(col(INK)))
    eye(c, 40, -28, 30, look, 0 if alarm > .3 else blinks(t), -alarm)
    if shoot > 0:
        c.drawCircle(40, -28, 38, stroke(col("#e0243c", shoot), 9))
    q = c.getTotalMatrix().mapXY(66, -34)
    c.restore()
    c.restore()
    inv = skia.Matrix()
    c.getTotalMatrix().invert(inv)
    p = inv.mapXY(q.x(), q.y())
    return p.x(), p.y()


def coyote(c, x, y, s, t, yuck=0.0, snarl=1.0):
    """Cabeza y cuello, mira a la izquierda."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.rotate(14 * yuck)
    shape(c, path(("m", 10, 70), ("q", 50, 270, 330, 330), ("l", 900, 400), ("l", 900, -120), ("q", 400, -130, 130, -70), "z"), fill(col("#9a8168")))
    c.drawPath(path(("m", 24, 90), ("q", 70, 262, 330, 318), ("l", 900, 385), ("l", 900, 300), ("q", 300, 240, 170, 110), "z"), fill(col("#e4d6bd")))
    for ex in (70, 176):
        shape(c, path(("m", ex - 48, -60), ("l", ex + 6 + 40 * yuck, -226 + 60 * yuck), ("l", ex + 58, -46), "z"), fill(col("#9a8168")))
        c.drawPath(path(("m", ex - 24, -72), ("l", ex + 8 + 32 * yuck, -176 + 50 * yuck), ("l", ex + 34, -62), "z"), fill(col("#d79a8c")))
    jaw = 26 * snarl * (1 - yuck) + 6 * abs(wob(t, 3)) * yuck
    shape(c, path(("m", -60, 60), ("l", -190, 66 + jaw), ("q", -170, 112 + jaw, -40, 128), "z"), fill(col("#cbb596")), 8)
    c.drawPath(path(("m", -60, 48), ("l", -186, 56 + jaw * .6), ("l", -40, 104), "z"), fill(col("#7c1f30")))
    if yuck > .3:
        shape(c, path(("m", -130, 74), ("q", -190, 90, -178, 168), ("q", -150, 190, -128, 160), ("q", -130, 110, -86, 96), "z"), fill(col("#f0728a")), 6)
    head = path(("m", -196, 26), ("c", -190, -6, -120, -18, -70, -30), ("c", -30, -110, 120, -124, 190, -40), ("c", 236, 40, 170, 130, 60, 134),
                ("c", -10, 120, -60, 70, -190, 62), "z")
    shape(c, head, fill(0xFFFFFFFF, shader=linear(-110, 130, [col("#b39878"), col("#8d745a"), col("#dccbb0")])))
    if snarl * (1 - yuck) > .2:
        for k in range(4):
            tx = -166 + k * 28
            shape(c, path(("m", tx, 56 + k * 3), ("l", tx + 9, 84 + k * 3), ("l", tx + 20, 60 + k * 3), "z"), fill(0xFFFFFFFF), 4)
    c.drawOval(oval(-188, 16, 26, 20), fill(col(INK)))
    if yuck > .3:
        for ex in (-22, 62):
            c.drawPath(path(("m", ex - 20, -44), ("l", ex + 18, -26), ("l", ex - 20, -8)), ink(9))
    else:
        for ex in (-22, 62):
            eye(c, ex, -28, 23, (-1, .3), 0, .8)
    c.restore()


def frog(c, x, y, s, t, ice=0.0, happy=0.0, beat=0.0, leap=0.0):
    c.save()
    c.translate(x, y - 250 * math.sin(math.pi * leap))
    c.scale(s, s)
    if leap in (0, 1):
        shadow(c, 220)
    c.rotate(-10 * math.sin(math.pi * leap))
    skin, dk = "#b5763f", "#7c4a28"
    live = 1 - ice
    for side in (0, 1):  # patas traseras
        ox = -40 if side else 0
        shape(c, path(("m", -60 + ox, -30), ("c", -230 + ox, -190, -260 + ox, -60, -170 + ox, -20), ("l", -20 + ox, -4), ("l", 10 + ox, -30), "z"),
              fill(col(dk if side else skin)), 8)
    br = 1 + .03 * wob(t, 1.4) * live
    body = path(("m", -170, -70), ("c", -150, -190, -30, -250, 90, -250), ("c", 190, -250, 236, -190, 220, -140), ("c", 200, -80, 130, -30, 20, -16),
                ("c", -90, -8, -170, -20, -170, -70), "z")
    c.save()
    c.scale(1, br)
    shape(c, body, fill(0xFFFFFFFF, shader=linear(-250, -10, [col("#d39455"), col(skin), col("#f3dcb4")])))
    c.save()
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    # antifaz oscuro, su marca
    c.drawPath(path(("m", 226, -170), ("c", 170, -206, 110, -200, 60, -160), ("c", 90, -110, 150, -124, 226, -150), "z"), fill(col("#3a2018")))
    for bx, by, r in ((-90, -140, 16), (-30, -190, 20), (-110, -90, 13), (-20, -120, 13)):
        c.drawOval(oval(bx, by, r * 1.4, r), fill(col(dk, .7)))
    c.restore()
    c.drawPath(path(("m", 216, -132), ("q", 150, -96 + 12 * happy, 88, -122)), ink(7))
    c.restore()
    c.drawPath(path(("m", 90, -50), ("q", 130, -30, 116, -6), ("l", 168, -4)), stroke(col(INK), 40))
    c.drawPath(path(("m", 90, -50), ("q", 130, -30, 116, -6), ("l", 168, -4)), stroke(col(skin), 24))
    # ojo saltón
    c.drawCircle(122, -240, 48, fill(col("#c98847")))
    c.drawCircle(122, -240, 48, ink(8))
    if ice > .55:
        c.drawPath(path(("m", 92, -238), ("q", 122, -216, 152, -238)), ink(9))
    else:
        eye(c, 126, -242, 32, (.5, 0), blinks(t) if happy else 0, 0)
    if beat:
        k = 1 + .22 * max(0, wob(t, 1.25)) ** 3 * (beat > .5)
        c.save()
        c.translate(20, -112)
        c.scale(1.05 * k, 1.05 * k)
        hp = path(("m", 0, 40), ("c", -72, -10, -46, -60, 0, -26), ("c", 46, -60, 72, -10, 0, 40), "z")
        if beat > .5:
            c.drawPath(hp, fill(col("#ff5470", .6), 18, PLUS))
        shape(c, hp, fill(col("#ff3f5f" if beat > .5 else "#8fb4d8")), 6)
        c.restore()
    if ice > 0:  # escarcha sobre la piel y bloque de hielo
        c.save()
        c.clipPath(body, skia.ClipOp.kIntersect, True)
        c.drawPaint(fill(col("#a6dcff", .55 * ice)))
        c.restore()
    c.restore()


def iceblock(c, x, y, w, h, a, crack=0.0):
    if a <= 0:
        return
    r = skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y)
    c.drawRoundRect(r, 46, 46, fill(0xFFFFFFFF, shader=linear(y - h, y, [col("#e9fbff", .55 * a), col("#8fd0f5", .42 * a), col("#5aa6dc", .6 * a)])))
    c.drawRoundRect(r, 46, 46, stroke(col("#ffffff", .95 * a), 10))
    for k, (dx, ln) in enumerate(((.12, .34), (.19, .2), (.74, .26))):
        c.drawLine(x - w / 2 + w * dx, y - h * .9, x - w / 2 + w * dx - h * ln * .4, y - h * .9 + h * ln, stroke(col("#ffffff", .8 * a), 16 - 4 * k))
    for i in range(7):
        ix = x - w / 2 + 50 + i * (w - 100) / 6
        ln = 30 + 34 * ((i * 7) % 3)
        c.drawPath(path(("m", ix - 16, y - h + 4), ("l", ix, y - h + ln), ("l", ix + 16, y - h + 4), "z"), fill(col("#f4fdff", .9 * a)))
    if crack:
        for pts in ((0, -h, 40, -h * .7, -30, -h * .5, 30, -h * .2), (-w * .3, -h * .8, -w * .15, -h * .5, -w * .35, -h * .2, -w * .2, 0),
                    (w * .4, -h * .9, w * .22, -h * .55, w * .36, -h * .3, w * .2, -20)):
            p = skia.Path()
            p.moveTo(x + pts[0], y + pts[1])
            for j in range(2, 8, 2):
                p.lineTo(x + pts[j], y + pts[j + 1])
            pm, part = skia.PathMeasure(p, False), skia.Path()
            pm.getSegment(0, pm.getLength() * crack, part, True)
            c.drawPath(part, stroke(col("#ffffff", a), 8))


def ostrich(c, x, y, s, t, down=0.0, depth=0.0, look=(.6, 0), scared=0.0, happy=0.0):
    """down 0→1: cabeza arriba→a ras de suelo; depth: cuánto entra en la tierra (recórtalo con ground())."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    shadow(c, 200)
    j = 7 * scared * math.sin(t * 45)
    for lx, dk in ((-50, 1), (34, 0)):
        pts = path(("m", lx, -300), ("l", lx + 30 + j, -150), ("l", lx - 2, -14), ("l", lx + 62, -8))
        c.drawPath(pts, stroke(col(INK), 38))
        c.drawPath(pts, stroke(col("#d98f86" if dk else "#f0aca0"), 22))
    # cola
    for k in range(5):
        a = math.radians(196 + k * 13 + 3 * wob(t, .7, k))
        c.save()
        c.translate(-168 + j, -410)
        c.rotate(math.degrees(a))
        shape(c, path(("m", 0, -20), ("q", 100, -52, 142, 0), ("q", 100, 46, 0, 20), "z"), fill(col("#fff6ea")), 7)
        c.restore()
    c.save()
    c.translate(j, 0)
    # cuello
    nx, ny = 150, -410
    hx, hy = lerp(210, 330, down), lerp(-790, -36 + 130 * depth, down)
    hx += 8 * wob(t, .5) * (1 - down)
    c1 = (lerp(260, 300, down), lerp(-520, -470, down))
    c2 = (lerp(120, 345, down), lerp(-640, -300, down))
    neck = path(("m", nx - 20, ny + 10), ("c", *c1, *c2, hx, hy))
    c.drawPath(neck, stroke(col(INK), 66))
    c.drawPath(neck, stroke(col("#f0b3a4"), 48))
    # cuerpo de plumas
    body = skia.Path()
    n = 18
    for i in range(n + 1):
        a = TAU * i / n
        px, py = 205 * math.cos(a), 132 * math.sin(a)
        if i == 0:
            body.moveTo(px, py)
        else:
            m = TAU * (i - .5) / n
            body.quadTo(238 * math.cos(m), 164 * math.sin(m), px, py)
    c.save()
    c.translate(0, -410)
    c.rotate(-6 + 6 * down)
    shape(c, body, fill(0xFFFFFFFF, shader=radial(20, -60, 270, [(0, col("#5a4a63")), (1, col("#231a2b"))])))
    wing = path(("m", -110, -50), ("c", 0, -100, 110, -70, 120, 0), ("c", 90, 70, -40, 76, -150, 40), ("q", -90, 20, -110, -50), "z")
    shape(c, wing, fill(col("#3a2d45")), 7)
    for k in range(4):
        shape(c, path(("m", -150 + k * 34, 26 + k * 8), ("q", -196 + k * 32, 66 + k * 8, -160 + k * 34, 92 + k * 6), ("q", -120 + k * 34, 70 + k * 6, -112 + k * 34, 36 + k * 8), "z"), fill(col("#fff6ea")), 6)
    c.restore()
    # cabeza
    c.save()
    c.translate(hx, hy)
    c.rotate(lerp(0, 78, down))
    for k in range(3):
        c.drawLine(-20 + k * 14, -44, -34 + k * 22, -84, stroke(col(INK), 7))
    op = 12 * scared * (1 - down)
    shape(c, path(("m", 34, 8), ("l", 118, 24 + op), ("q", 70, 40 + op, 26, 32), "z"), fill(col("#d9853b")), 7)
    shape(c, path(("m", 34, -18), ("q", 100, -14, 136, 14), ("q", 90, 22, 30, 20), "z"), fill(col("#f5a64a")), 7)
    shape(c, skia.Path().addOval(oval(0, -4, 58, 50)), fill(col("#f6c1b2")), 8)
    if happy > .5:
        c.drawPath(path(("m", -8, -10), ("q", 14, -40, 36, -10)), ink(9))
    else:
        eye(c, 12, -18, 27, look, 0 if scared else blinks(t), -scared)
        for k in range(3):
            c.drawLine(-2 + k * 13, -46, -8 + k * 16, -62, stroke(col(INK), 6))
    c.restore()
    c.restore()
    c.restore()


def egg(c, x, y, s, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    shape(c, skia.Path().addOval(oval(0, 0, 56 * s, 70 * s)), fill(0xFFFFFFFF, shader=radial(-16 * s, -24 * s, 90 * s, [(0, col("#fffdf4")), (1, col("#e2cfa6"))])), 7 * s)
    for a, b in ((-18, 12), (14, -14), (20, 24), (-6, 40)):
        c.drawCircle(a * s, b * s, 5 * s, fill(col("#c0a877", .8)))
    c.restore()


def badge(c, t, n, t0=.1, x=190, y=330, s=1.0):
    k = back(t, t0, t0 + .35) if t >= t0 else 0
    if k <= 0:
        return
    c.save()
    c.translate(x, y)
    c.scale(k * s, k * s)
    c.rotate(-8 + 3 * wob(t, .6))
    c.drawCircle(0, 10, 104, fill(col("#000000", .35), 10))
    c.drawCircle(0, 0, 100, fill(col(YEL)))
    c.drawCircle(0, 0, 100, ink(12))
    text(c, str(n), 0, 50, 140, col(INK))
    c.restore()


def stamp(c, t, t0, s, hex_, x, y, size=150, rot=-12):
    if t < t0:
        return
    k = lerp(2.6, 1, ease(t, t0, t0 + .16))
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(k, k)
    w = len(s) * size * .37 + 46
    c.drawRoundRect(skia.Rect.MakeLTRB(-w, -size * .72, w, size * .56), 26, 26, fill(col("#ffffff", .95)))
    c.drawRoundRect(skia.Rect.MakeLTRB(-w, -size * .72, w, size * .56), 26, 26, stroke(col(hex_), 16))
    text(c, s, 0, size * .3, size, col(hex_))
    c.restore()


# ── tarjetas ───────────────────────────────────────────────────────────────
def card(c, i, t, x, y, w, h, k=1.0, glow_=0.0):
    """Tarjeta i (0-3) con el personaje dentro."""
    c.save()
    c.translate(x, y)
    c.rotate(1.6 * wob(t, .45, i * 1.7))
    c.scale(k, k)
    r = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-w / 2, -h / 2, w / 2, h / 2), 40, 40)
    c.drawRRect(r, fill(col("#000000", .45), 18))
    bg = (("#ff9d5c", "#b84a52"), ("#7fdcd8", "#1b86a6"), ("#cfeaff", "#4a86c0"), ("#ffe48a", "#e09a3c"))[i]
    c.drawRRect(r, fill(0xFFFFFFFF, shader=linear(-h / 2, h / 2, [col(bg[0]), col(bg[1])])))
    c.save()
    c.clipRRect(r, skia.ClipOp.kIntersect, True)
    z = min(h / 420, w / 560)
    c.translate(0, h / 2 - 34 * z)
    if i == 0:
        wombat(c, 34 * z, 0, .74 * z, t, look=(.6, .3))
        cube(c, -178 * z, -30 * z, 46 * z, 8)
    elif i == 1:
        lizard(c, 10 * z, 0, .72 * z, t)
    elif i == 2:
        frog(c, 0, 0, .86 * z, t, 1)
        iceblock(c, 0, 4 * z, 430 * z, 310 * z, .8)
    else:
        ostrich(c, -20 * z, 0, .43 * z, t, scared=.4)
    c.restore()
    c.drawRRect(r, stroke(col("#ffffff"), 12))
    if glow_:
        c.drawRRect(r, stroke(col(YEL, glow_), 20))
    c.restore()


def quizbg(c, t, a="#5a1fa0", b="#1c0a3c"):
    c.drawPaint(fill(0xFFFFFFFF, shader=radial(W / 2, 800, 1300, [(0, col(a)), (1, col(b))])))
    rays(c, W / 2, 760, t, "#ffffff", .045)
    r = random.Random(6)
    for i in range(16):
        x, y = r.uniform(0, W), (r.uniform(0, H) - t * r.uniform(30, 90)) % (H + 200) - 100
        c.save()
        c.translate(x, y)
        c.rotate(18 * wob(t, .3, i))
        text(c, "?", 0, 0, r.uniform(50, 130), col("#ffffff", .10))
        c.restore()


SPOT = [(285, 480), (795, 480), (285, 915), (795, 915)]


# ── escenas ────────────────────────────────────────────────────────────────
def scene_intro(c, t, d):
    c.save()
    zoom(c, 1 + .03 * ease(t, 0, d), 540, 850)
    quizbg(c, t)
    who = int(t / .28) % 4 if t > 1.0 else -1
    for i in range(4):
        k = lerp(.55, 1, back(t, i * .06, i * .06 + .3))
        x, y = 285 + 510 * (i % 2), 748 + 275 * (i // 2)
        card(c, i, t, x, y, 480, 255, k * (1.06 if i == who else 1), 1 if i == who else 0)
    c.restore()
    vignette(c, .4)


def scene_wombat(c, t, d):
    c.save()
    zoom(c, lerp(1.0, 1.12, ease(t, 0, d)), 480, 900)
    outback(c, t)
    drops = [.45, .95, 1.45]
    push = max(clamp(1 - abs(t - a + .12) / .22) for a in drops)
    done = t > drops[-1] + .3
    wombat(c, 590, 1062, 1.18, t, push, 1 if done else 0)
    for i, a in enumerate(drops):
        if t < a:
            continue
        k = clamp((t - a) / .42)
        gx, gy = ((165, 1022), (268, 1022), (216, 930))[i]
        x, y = lerp(300, gx, k), lerp(900, gy, k * k) - 60 * math.sin(math.pi * k)
        s = lerp(40, 92, ease(k, 0, .7))
        cube(c, x, y, s, lerp(-160, 0, k), clamp(1 - (t - a - .42) / .5) if k >= 1 else 0)
    c.restore()
    badge(c, t, 1)
    vignette(c, .45)


def drops_(c, x0, y0, x1, y1, t, on, off):
    """Chorro de sangre estilizado (gotas en parábola)."""
    r = random.Random(3)
    for i in range(int((off - on) * 100)):
        born = on + i / 100
        u = (t - born) / .26
        if not 0 <= u <= 1:
            continue
        j = r.uniform(-1, 1)
        x, y = lerp(x0, x1, u), lerp(y0, y1, u) - 150 * math.sin(math.pi * u) + j * 26 * u
        c.drawCircle(x, y, 17 - 5 * u + 4 * j, fill(col(INK)))
    r = random.Random(3)
    for i in range(int((off - on) * 100)):
        born = on + i / 100
        u = (t - born) / .26
        if not 0 <= u <= 1:
            continue
        j = r.uniform(-1, 1)
        x, y = lerp(x0, x1, u), lerp(y0, y1, u) - 150 * math.sin(math.pi * u) + j * 26 * u
        c.drawCircle(x, y, 12 - 4 * u + 4 * j, fill(col("#e0243c")))


def scene_lizard(c, t, d):
    on = min(1.25, d * .42)
    off = on + 1.1
    c.save()
    zoom(c, lerp(1, 1.08, ease(t, on - .1, on + .3)), 520, 900)
    c.translate(*shake(t, on, 16, .6))
    desert(c, t)
    come = ease(t, 0, on)
    y = ease(t, on + .22, on + .4)
    coyote(c, lerp(1250, 855, come) + 130 * ease(t, off, d + .4), 800 - 20 * y, .95, t, y)
    ex, ey = lizard(c, 330, 1058, 1.0, t, 1 if on < t < off else 0, (1, -.2), ease(t, .35, .6))
    drops_(c, ex, ey, 800, 800, t, on, off)
    if t > on + .3:
        r = random.Random(1)
        for _ in range(9):  # salpicaduras en la cara
            sx, sy, sr = r.uniform(-130, 90), r.uniform(-50, 70), r.uniform(9, 22)
            c.drawCircle(860 + sx + 130 * ease(t, off, d + .4), 800 + sy, sr, fill(col("#e0243c")))
    c.restore()
    badge(c, t, 2)
    vignette(c, .45)


def scene_frog(c, t, d):
    fz = ease(t, .25, min(1.5, d * .35))
    th0 = d * .55
    warm = ease(t, th0, th0 + .7)
    ice = fz * (1 - warm)
    leap = clamp((t - th0 - .85) / .6)
    c.save()
    zoom(c, 1.04 + .04 * ease(t, 0, d), 540, 900)
    c.translate(*shake(t, th0 + .45, 12))
    forest(c, t, warm)
    frog(c, 520, 1060, 1.35, t, ice, 1 if warm > .6 else 0, leap=leap)
    if ice > 0:
        iceblock(c, 530, 1072, 700, 480, clamp(fz * 1.1) * (1 - ease(t, th0 + .4, th0 + .6)), ease(t, th0, th0 + .4))
    if t > th0 + .45:  # trozos de hielo
        u = t - th0 - .45
        r = random.Random(7)
        for _ in range(18):
            a, v, z = r.uniform(-math.pi, 0), r.uniform(400, 1100), r.uniform(16, 44)
            x, y = 530 + math.cos(a) * v * u, 860 + math.sin(a) * v * u + 1500 * u * u
            c.save()
            c.translate(x, y)
            c.rotate(u * 400)
            c.drawPath(path(("m", -z, z * .6), ("l", 0, -z), ("l", z, z * .5), "z"), fill(col("#dff5ff", clamp(1.3 - u))))
            c.restore()
    c.restore()
    badge(c, t, 3)
    vignette(c, .4)


def ground(c, draw, x, y):
    """Dibuja algo recortado por encima del suelo y tapa la boca del agujero con tierra."""
    c.drawOval(oval(x, y, 105, 24), fill(col("#4a2a18")))
    c.save()
    c.clipRect(skia.Rect.MakeLTRB(-400, -400, W + 400, y + 6), skia.ClipOp.kIntersect, True)
    draw()
    c.restore()
    p = path(("m", x - 150, y + 26), ("q", x - 130, y - 6, x - 96, y + 2), ("q", x, y + 34, x + 96, y + 2), ("q", x + 134, y - 8, x + 152, y + 26), ("q", x, y + 60, x - 150, y + 26), "z")
    c.drawPath(p, fill(col("#c98f4a")))


def scene_ostrich(c, t, d):
    fall = min(1.35, d * .38)
    c.save()
    zoom(c, 1.0 + .06 * ease(t, fall, d), 560, 900)
    c.translate(*shake(t, fall + .25, 16))
    savanna(c, t)
    down = ease(t, fall, fall + .28)
    dep = ease(t, fall + .16, fall + .3)
    hx = 420 + 330 * .92
    ground(c, lambda: ostrich(c, 420, 1064, .92, t, down, dep, (-1, 0), 1 if t < fall + .5 else .35), hx, 1064)
    if t > fall + .22:
        r = random.Random(2)
        u = t - fall - .22
        for _ in range(16):
            a, v = r.uniform(-2.8, -.3), r.uniform(150, 520)
            c.drawCircle(hx + math.cos(a) * v * u, 1054 + math.sin(a) * v * u + 900 * u * u, r.uniform(8, 20), fill(col("#d9a55c", clamp(1 - u * 1.2))))
    if .25 < t < fall:
        k = back(t, .25, .45)
        text(c, "!", 820, 420, 210 * k + 1, col(YEL), 18)
    c.restore()
    badge(c, t, 4)
    vignette(c, .4)


def scene_question(c, t, d):
    """Las cuatro opciones numeradas y la cuenta atrás en la pausa final."""
    quizbg(c, t, "#a01f5a", "#3c0a24")
    p0 = d - 2.4
    n = -1 if t < p0 else min(int((t - p0) / .8), 2)
    for i, (x, y) in enumerate(SPOT):
        k = lerp(.5, 1, back(t, i * .07, i * .07 + .3))
        who = int(t / .4) % 4 == i
        card(c, i, t, x, y - 10, 480, 410, k * (1.04 if who else 1), 1 if who else 0)
        badge(c, t, i + 1, .1 + i * .07, x + (188 if i % 2 else -188), y - 165, .56)
    if n >= 0:
        u = (t - p0) - n * .8
        k = lerp(1.7, 1, ease(u, 0, .2))
        c.drawCircle(540, 690, 108 * k, fill(col("#000000", .5), 14))
        c.drawCircle(540, 690, 100 * k, fill(col(INK)))
        c.drawArc(oval(540, 690, 100 * k, 100 * k), -90, 360 * (1 - u / .8), False, stroke(col(YEL), 18))
        text(c, "321"[n], 540, 740, 140 * k, col(YEL))
    vignette(c, .35)


def scene_true1(c, t, d):
    """Los cubos son reales: el intestino les da forma."""
    c.save()
    zoom(c, lerp(1.05, 1.16, ease(t, 0, d)), 480, 880)
    outback(c, t)
    wombat(c, 540, 1062, 1.3, t, 0, 1, xray=ease(t, .1, .45))
    k = clamp((t * 1.1) % 1)
    cube(c, lerp(230, 110, k), lerp(880, 1020, k * k), 74, -160 * (1 - k))
    c.restore()
    stamp(c, t, .3, "TRUE", "#1f9e3c", 760, 400, 130, 9)
    vignette(c, .4)


def scene_true2(c, t, d):
    """La sangre es real."""
    c.save()
    zoom(c, 1.5, 430, 960)
    desert(c, t)
    on = .15
    ex, ey = lizard(c, 370, 1040, 1.0, t, 1 if t > on else 0, (1, -.2), .8)
    drops_(c, ex, ey, 1000, 850, t, on, d + .4)
    c.restore()
    stamp(c, t, .3, "TRUE", "#1f9e3c", 730, 400, 130, -9)
    vignette(c, .4)


def scene_true3(c, t, d):
    """El corazón de la rana se para... y vuelve a latir."""
    go = d * .58
    c.save()
    zoom(c, 1.12, 540, 960)
    forest(c, t, ease(t, go, go + .6))
    ice = 1 - ease(t, go, go + .5)
    frog(c, 510, 1060, 1.42, t, ice, 1 - ice, .4 if t < go else 1)
    iceblock(c, 530, 1072, 720, 500, .7 * ice, ease(t, go - .1, go + .2))
    c.restore()
    # electro
    pts = skia.Path()
    for i in range(0, 181):
        x = 120 + i * 4.67
        u = t - (180 - i) * .012
        v = 0
        if u > go:
            q = (u * 1.25) % 1
            v = 105 * math.exp(-((q - .25) / .03) ** 2) - 45 * math.exp(-((q - .33) / .035) ** 2)
        (pts.moveTo if i == 0 else pts.lineTo)(x, 420 - v)
    c.drawRoundRect(skia.Rect.MakeLTRB(90, 280, 990, 500), 34, 34, fill(col("#06131f", .8)))
    hue = "#ff5470" if t < go else "#4dff9a"
    c.drawPath(pts, stroke(col(hue, .6), 20, 10, PLUS))
    c.drawPath(pts, stroke(col(hue), 9))
    vignette(c, .4)


def scene_lie(c, t, d):
    """La mentira: el avestruz. Corte del suelo: en realidad está girando los huevos del nido."""
    cut = d * .34
    c.save()
    c.translate(0, -75)
    zoom(c, lerp(1.09, 1.13, ease(t, cut, cut + .5)), 660, 1000)
    c.translate(*shake(t, .42, 18))
    savanna(c, t, 1010)
    k = ease(t, cut, cut + .45)
    hx = 330 + 330 * .92
    if k > 0:  # nido excavado, en sección
        pit = path(("m", hx - 290, 1010), ("c", hx - 230, 1010 + 215 * k, hx + 230, 1010 + 215 * k, hx + 290, 1010), "z")
        c.drawPath(pit, fill(0xFFFFFFFF, shader=linear(1010, 1190, [col("#7a4826"), col("#4a2814")])))
        c.drawPath(path(("m", hx - 290, 1010), ("c", hx - 230, 1010 + 215 * k, hx + 230, 1010 + 215 * k, hx + 290, 1010)), stroke(col(INK), 9))
        roll = 55 * wob(t, .55)
        for i, ex in enumerate((-120, 130, 10)):
            a = clamp(k * 1.5 - .3)
            egg(c, hx + ex + (roll * .35 if i == 2 else 0), 1088 + (26 if i == 2 else 0) + 90 * (1 - a), .95 * max(a, .01), (12, -14, roll * 2)[i])
        ostrich(c, 330, 1064, .92, t, 1, -.42 + .12 * wob(t, .55), (.6, .6), 0, 1 if t > cut + 1.2 else 0)
    else:
        ground(c, lambda: ostrich(c, 330, 1064, .92, t, 1, 1, scared=.3), hx, 1064)
    c.restore()
    stamp(c, t, .42, "LIE!", "#e0243c", 620, 375, 165, -8)
    vignette(c, .4)


def scene_vote(c, t, d):
    quizbg(c, t)
    for i in range(4):
        k = back(t, i * .1, i * .1 + .3) if t >= i * .1 else 0
        x, y = SPOT[i]
        up = 26 * max(0, wob(t, 1.1, -i * 1.2))
        if k > 0:
            c.save()
            c.translate(x, y + 10 - up)
            c.scale(k, k)
            c.drawCircle(0, 0, 172, fill(col("#000000", .4), 16))
            c.drawCircle(0, 0, 165, fill(col((YEL, "#4dd8ff", "#ff7aa8", "#7dff9a")[i])))
            c.drawCircle(0, 0, 165, ink(16))
            text(c, str(i + 1), 0, 82, 230, col(INK))
            c.restore()
    vignette(c, .35)


def sounds(name, d):
    p0 = d - 2.4
    th0, on = d * .55, min(1.25, d * .42)
    return {
        "intro": [(i * .06, "pluck") for i in range(4)],
        "wombat": [(.12, "pluck"), (.45, "pop"), (.95, "pop"), (1.45, "pop")],
        "lizard": [(.12, "pluck"), (on, "squirt"), (on + .55, "squirt")],
        "frog": [(.12, "pluck"), (.3, "freeze"), (th0 + .45, "crack")],
        "ostrich": [(.12, "pluck"), (min(1.35, d * .38) + .2, "chomp")],
        "question": [(p0 + k * .8, "tick") for k in range(3)],
        "true1": [(.3, "ding")],
        "true2": [(.15, "squirt"), (.3, "ding")],
        "true3": [(d * .58, "crack")] + [(d * .58 + .1 + k * .8, "heart") for k in range(max(int(d * .42 / .8), 1))],
        "lie": [(.42, "chomp"), (.5, "ding")],
        "vote": [(i * .1, "pluck") for i in range(4)],
    }.get(name, [])
