"""Historia del pez abisal: personajes y escenas."""
from __future__ import annotations

import math
import random

import skia

from .engine import (H, PLUS, TAU, W, Snow, back, clamp, col, ease, fill, glow, lerp, linear, path, radial, stroke,
                     text, vignette, wob)

LURE = "#5ff5e6"
SNOW, SNOW2 = Snow(150, 3), Snow(60, 9)
_r = random.Random(5)
SPOTS = [(_r.uniform(-190, 170), _r.uniform(-190, 210), _r.uniform(4, 17), _r.random()) for _ in range(70)]
BUGS = [(_r.uniform(-1, 1), _r.uniform(-1, 1), _r.random() * TAU, _r.uniform(.6, 1.3)) for _ in range(46)]


# ── fondo ──────────────────────────────────────────────────────────────────
def water(c, t, lit=.5, light=(540, 700), cam=(0, 0), top="#06303f", rocks=True):
    c.drawPaint(fill(0xFFFFFFFF, shader=linear(0, H, [col(top), col("#031a26"), col("#010910")])))
    glow(c, *light, 1150, "#0e7f8a", .55 * lit)
    if rocks:
        for k, (base, hue, par) in enumerate(((1610, "#04202c", .25), (1735, "#02131c", .5))):
            p = skia.Path()
            p.moveTo(-60, H + 60)
            for i in range(-1, 14):
                x = i * 100 - (cam[0] * par) % 100
                j = i + int(cam[0] * par // 100)
                p.lineTo(x, base + 75 * math.sin(j * 1.7 + k * 2) + 45 * math.sin(j * .6 + k) - cam[1] * par)
            p.lineTo(W + 60, H + 60)
            p.close()
            c.drawPath(p, fill(col(hue), 3))
    SNOW.draw(c, t, [(*light, 760 * (.35 + lit))], cam)


def front(c, t, light=(540, 700), lit=.5, cam=(0, 0), vig=.6):
    SNOW2.draw(c, t, [(*light, 700 * lit)], cam, near=True)
    vignette(c, vig)


# ── personajes ─────────────────────────────────────────────────────────────
def bulb_pos(t, sway=1.0):
    return 262 + 16 * wob(t, .45) * sway, -292 + 12 * wob(t, .6, 1) * sway


def angler(c, x, y, s=1.4, t=0.0, mouth=.25, belly=1.0, light=1.0, face=1, look=(0, 0), tilt=0.0, blink=0.0,
           xray=None, sway=1.0, swim=1.0, angry=1.0, prey=None):
    """Hembra de pez abisal mirando a la derecha (face=-1: izquierda). Devuelve dónde está la luz en pantalla."""
    c.save()
    c.translate(x, y + 9 * wob(t, .35))
    c.scale(s * face, s)
    c.rotate(tilt + 1.6 * wob(t, .3))
    bx, by = bulb_pos(t, sway)
    m, up, lo = mouth, -40 - 70 * mouth, 62 + 120 * mouth
    skin_d, skin = col("#140d1d"), col("#3a2742")
    fin = col("#4a3350", .92)

    # cola y aletas (con radios)
    def finray(ox, oy, ang, spread, length, n, phase, w=3.2):
        c.save()
        c.translate(ox, oy)
        pts = []
        for i in range(n):
            a = ang + spread * (i / (n - 1) - .5) + .13 * swim * wob(t, 1.15, phase + i * .33)
            ln = length * (.82 + .18 * math.sin(math.pi * i / (n - 1)))
            pts.append((math.cos(a) * ln, math.sin(a) * ln))
        p = skia.Path()
        p.moveTo(0, -16)
        for i, q in enumerate(pts):
            if i:
                a, b = pts[i - 1], q
                p.quadTo((a[0] + b[0]) / 2 * .86, (a[1] + b[1]) / 2 * .86, *b)
            else:
                p.lineTo(*q)
        p.lineTo(0, 16)
        p.close()
        c.drawPath(p, fill(fin, shader=radial(0, 0, length * 1.05, [(0, skin), (.6, fin), (1, col("#2c5a66", .75))])))
        for q in pts:
            c.drawLine(0, 0, *q, stroke(col("#8a6b86", .55), w))
        c.restore()

    finray(-196, 22, math.pi, 1.15, 150, 7, 0)
    finray(-70, -168, -2.05, .95, 105, 6, 1.2)
    finray(-95, 170 * belly, 2.25, .8, 85, 5, 2.4)

    # interior de la boca
    inner = path(("m", 205, up - 10), ("c", 120, up + 20, 40, 10, 22, 52), ("c", 40, 95, 120, lo + 10, 222, lo + 6), "z")
    c.drawPath(inner, fill(col("#12040a"), shader=radial(40, 55, 230, [(0, col("#050104")), (1, col("#5a1526"))])))

    # dientes de detrás
    def teeth(top: bool, back_row: bool):
        n = 8
        for i in range(n):
            k = (i + (.5 if back_row else 0)) / n
            q = lerp(.42, .97, k)  # la raíz de cada diente sigue la curva del labio
            lip = ((22, 52), (46, 2), (130, up + 10), (226, up)) if top else ((22, 52), (46, 92), (130, lo - 8), (248, lo + 2))
            px, py = (sum(w * v[j] for w, v in zip(((1 - q) ** 3, 3 * q * (1 - q) ** 2, 3 * q * q * (1 - q), q ** 3), lip))
                      for j in (0, 1))
            ln = (26 + 44 * k + (18 if i % 2 else 0)) * (.55 + .45 * clamp(m * 2.2)) * (.8 if back_row else 1)
            d = 1 if top else -1
            tip = (px + 7 + 10 * k, py + d * ln)
            p = path(("m", px - 7, py), ("q", px - 2, py + d * ln * .6, *tip), ("q", px + 9, py + d * ln * .5, px + 8, py), "z")
            c.drawPath(p, fill(col("#d8f7ee", .45 if back_row else .92)))
            if not back_row:
                c.drawPath(p, stroke(col("#6fb9b4", .5), 1.4))

    teeth(True, True)
    teeth(False, True)
    if prey:  # entre el fondo de la boca y el cuerpo: la presa entra de verdad
        prey()

    # cuerpo (la mandíbula de abajo sobresale)
    b = belly
    body = path(("m", -214, 0), ("c", -150, -165, -20, -232, 78, -205), ("c", 150, -186, 196, -120, 226, up),
                ("c", 224, up + 16, 212, up + 20, 200, up + 14), ("c", 130, up + 10, 46, 2, 22, 52),
                ("c", 46, 92, 130, lo - 8, 214, lo - 4), ("c", 232, lo - 8, 252, lo - 4, 250, lo + 16),
                ("c", 240 + 150 * (b - 1), lo + 74 * b, 150 + 190 * (b - 1), 232 * b, 20, 240 * b),
                ("c", -90 - 190 * (b - 1), 246 * b, -176 - 150 * (b - 1), 130 * b, -214, 46), "z")
    c.drawPath(body, fill(0xFFFFFFFF, shader=radial(60, -40, 420, [(0, col("#5a3c5c")), (.45, skin), (1, skin_d)])))
    c.save()
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    for sx, sy, sr, q in SPOTS:
        c.drawCircle(sx, sy * (b if sy > 60 else 1), sr, fill(col("#120a19" if q < .6 else "#7d5a78", .33), 2))
    if xray is not None:  # la presa, dentro de la barriga
        c.save()
        c.translate(-20 + 6 * wob(t, .8), 128 * b)
        c.drawOval(skia.Rect.MakeLTRB(-172, -84, 178, 92), fill(col("#7a2a3c", .55 * xray), 22))
        c.rotate(8 * wob(t, .7))
        big_fish(c, 0, 0, .43, t * .5, alpha=.75 * xray, ghost=True)
        c.restore()
    # luz del señuelo sobre la piel, sombra abajo
    c.drawPaint(fill(0xFFFFFFFF, blend=PLUS, shader=radial(bx, by, 520, [
        (0, col("#38c9bd", .85 * light)), (.45, col("#1d7f86", .42 * light)), (1, col("#1d7f86", 0))])))
    c.drawOval(skia.Rect.MakeLTRB(-260, 150 * b, 240, 330 * b), fill(col("#000308", .55), 40))
    c.restore()
    c.drawPath(body, stroke(col("#6ff0e2", .10 + .38 * light), 2.6, 1.2, PLUS))
    # arrugas y agalla
    for k in range(3):
        c.drawPath(path(("m", -62 - k * 24, -60 + k * 10), ("q", -98 - k * 24, 20, -60 - k * 22, 92)),
                   stroke(col("#0d0713", .55), 5 - k))
    c.drawPath(path(("m", 40, -150), ("q", 104, -172, 160, -124)), stroke(col("#0d0713", .5), 6))
    teeth(True, False)
    teeth(False, False)
    # labios
    c.drawPath(path(("m", 22, 52), ("c", 46, 2, 130, up + 10, 226, up)), stroke(col("#6d4a66"), 7))
    c.drawPath(path(("m", 22, 52), ("c", 46, 92, 130, lo - 8, 248, lo + 2)), stroke(col("#6d4a66"), 8))

    # ojo
    ex, ey = 92, -98
    c.drawCircle(ex, ey, 37, fill(col("#0d0713")))
    c.drawCircle(ex, ey, 31, fill(0xFFFFFFFF, shader=radial(ex, ey, 33, [
        (0, col("#e9fff9")), (.65, col("#9be3d6")), (1, col("#2a7a80"))])))
    px, py = ex + 11 * clamp(look[0], -1, 1), ey + 11 * clamp(look[1], -1, 1)
    c.drawCircle(px, py, 15, fill(col("#04070c")))
    c.drawCircle(px + 5, py - 6, 5, fill(0xFFFFFFFF))
    c.save()
    c.clipPath(skia.Path().addCircle(ex, ey, 36), skia.ClipOp.kIntersect, True)
    lid = -36 + 14 * angry + 62 * clamp(blink)
    c.translate(ex, ey)
    c.rotate(17 * angry)
    c.drawRect(skia.Rect.MakeLTRB(-60, -70, 60, lid), fill(col("#33213a")))
    c.drawLine(-60, lid, 60, lid, stroke(col("#0d0713"), 5))
    c.restore()

    finray(-52, 78, 2.5, .95, 112, 6, 3.1)

    # caña y señuelo
    rod = path(("m", 84, -200), ("c", 96, -330, 190, -392, bx, by - 14))
    c.drawPath(rod, stroke(col("#1a1122"), 15))
    c.drawPath(rod, stroke(col("#6b4a66"), 9))
    c.drawPath(rod, stroke(col("#7ff5e8", .5 * light), 3, 1, PLUS))
    for k in range(3):
        a = 1.1 + k * .45
        c.drawPath(path(("m", bx, by + 16), ("q", bx + 30 * math.cos(a), by + 48, bx + 46 * math.cos(a) + 8 * wob(t, .9, k),
                                                 by + 74 + 6 * k)), stroke(col("#8ff7ea", .25 + .5 * light), 3))
    pulse = light * (.92 + .08 * wob(t, 1.4))
    glow(c, bx, by, 330, LURE, .62 * pulse)
    glow(c, bx, by, 120, "#d9fff8", .8 * pulse)
    c.drawCircle(bx, by, 25, fill(0xFFFFFFFF, shader=radial(bx - 5, by - 6, 30, [
        (0, col("#ffffff" if light > .4 else "#5a8f8c")), (.6, col("#8ffbee" if light > .4 else "#2f5a5c")),
        (1, col("#2bb7b0" if light > .4 else "#17383c"))])))
    m44 = c.getTotalMatrix()
    pt = m44.mapXY(bx, by)
    c.restore()
    base = c.getTotalMatrix()
    inv = skia.Matrix()
    return tuple(inv.mapXY(pt.x(), pt.y())) if base.invert(inv) else (pt.x(), pt.y())


def lantern(c, x, y, s, t, face=1, lit=0.5, ph=0.0, tilt=0.0):
    """Pez linterna pequeño con puntos luminosos."""
    c.save()
    c.translate(x, y)
    c.scale(s * face, s)
    c.rotate(tilt)
    w = 9 * wob(t, 3.2, ph)
    c.drawPath(path(("m", -52, 0), ("q", -78, -10 + w, -100, -34 + w), ("q", -88, w, -100, 34 + w), ("q", -78, 10 + w, -52, 0), "z"),
               fill(col("#5d9db0", .8)))
    body = path(("m", 66, 2), ("c", 44, -40, -20, -38, -60, 0), ("c", -20, 32, 40, 36, 66, 2), "z")
    c.drawPath(path(("m", 6, -30), ("q", -14, -58, -34, -48), ("l", -24, -22), "z"), fill(col("#5d9db0", .8)))
    c.drawPath(body, fill(0xFFFFFFFF, shader=linear(-36, 32, [col("#1d3d55"), col("#6fb6c6"), col("#2a5a70")])))
    c.drawPath(body, fill(col("#8ffbee", .28 * lit), blend=PLUS))
    c.drawPath(body, stroke(col("#c9fff8", .2 + .5 * lit), 2))
    for k in range(6):
        c.drawCircle(30 - k * 15, 17 + 2 * math.sin(k), 3, fill(col("#bff7ff", .95), 1, PLUS))
    c.drawCircle(38, -8, 13, fill(col("#e9fbff")))
    c.drawCircle(41, -8, 8, fill(col("#05080f")))
    c.drawCircle(44, -11, 2.6, fill(0xFFFFFFFF))
    c.restore()


def big_fish(c, x, y, s, t, face=1, lit=.5, alpha=1.0, ghost=False, scared=0.0):
    """Pez grande y alargado, el doble que la protagonista."""
    c.save()
    c.translate(x, y)
    c.scale(s * face, s)
    k = 10 * wob(t, .9)
    if ghost:
        c.saveLayerAlpha(None, int(255 * alpha))
    dark, mid, pale = ("#5e1f30", "#a2465a", "#e08a92") if ghost else ("#0d2536", "#2f6175", "#7fb8bf")
    tail = path(("m", -300, 0), ("c", -350, -20 + k, -400, -110 + k, -450, -140 + k), ("c", -418, -40 + k, -418, 40 + k, -450, 140 + k),
                ("c", -400, 110 + k, -350, 20 + k, -300, 0), "z")
    c.drawPath(tail, fill(col(dark)))
    for a in range(-3, 4):
        c.drawLine(-318, a * 3, -436, a * 38 + k, stroke(col(mid, .6), 4))
    c.drawPath(path(("m", 60, -112), ("c", 10, -205, -90, -210, -150, -168), ("l", -170, -70), "z"), fill(col(dark)))
    c.drawPath(path(("m", -40, 108), ("c", -80, 180, -140, 180, -170, 140), ("l", -160, 70), "z"), fill(col(dark)))
    body = path(("m", 352, 6), ("c", 300, -110, 60, -150, -130, -100), ("c", -220, -76, -280, -34, -318, 0),
                ("c", -270, 50, -150, 112, 20, 122), ("c", 190, 130, 310, 90, 352, 6), "z")
    c.drawPath(body, fill(0xFFFFFFFF, shader=linear(-130, 130, [col(dark), col(mid), col(pale if ghost else "#1c4356")])))
    c.save()
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    for i in range(11):
        for j in range(5):
            c.drawArc(skia.Rect.MakeXYWH(-250 + i * 40 + (j % 2) * 20, -90 + j * 40, 44, 44), 100, 160, False, stroke(col(pale, .16), 3))
    if not ghost:
        c.drawPaint(fill(0xFFFFFFFF, blend=PLUS, shader=radial(330, -60, 520, [(0, col("#48d8cc", .34 * lit)), (1, col("#48d8cc", 0))])))
    c.restore()
    c.drawPath(body, stroke(col(pale, .35), 3))
    c.drawPath(path(("m", 350, 12), ("q", 300, 34 - 10 * scared, 262, 30)), stroke(col("#04101a", .8), 6))
    c.drawPath(path(("m", 186, -92), ("q", 140, 0, 186, 100)), stroke(col("#04101a", .5), 6))
    r = 32 + 9 * scared
    c.drawCircle(256, -34, r, fill(col("#eafffb")))
    c.drawCircle(262, -34, 17 - 4 * scared, fill(col("#04070c")))
    c.drawCircle(268, -41, 6, fill(0xFFFFFFFF))
    if ghost:
        c.restore()
    c.restore()


def male(c, x, y, s, t, face=1, lit=.6, tilt=0.0, bite=0.0, happy=0.0, fade=0.0, swim=1.0):
    """Macho diminuto: ojos enormes, sin señuelo."""
    c.save()
    c.translate(x, y)
    c.scale(s * face, s)
    c.rotate(tilt)
    w = 12 * swim * wob(t, 3.6)
    c.drawPath(path(("m", -66, 0), ("q", -96, -16 + w, -122, -40 + w), ("q", -106, w, -122, 40 + w), ("q", -96, 16 + w, -66, 0), "z"),
               fill(col("#5b4468")))
    c.drawPath(path(("m", -4, -42), ("q", -30, -74, -54, -58), ("l", -44, -26), "z"), fill(col("#5b4468")))
    body = path(("m", 76, 6 - 8 * bite), ("c", 60, -52, -20, -58, -72, 0), ("c", -30, 48, 40, 50, 76, 14 + 8 * bite), "z")
    c.drawPath(body, fill(0xFFFFFFFF, shader=linear(-50, 48, [col("#6d5278"), col("#3a2947")])))
    c.drawPath(body, fill(col("#49d5ca", .25 * lit), blend=PLUS))
    c.drawPath(body, stroke(col("#8ff5ea", .25 + .3 * lit), 2.5))
    c.drawPath(path(("m", -24, 10), ("q", -46, 26, -58, 14 + w * .5), ("q", -44, 6, -24, 2), "z"), fill(col("#7d6189")))
    c.drawCircle(26, -13, 24, fill(col("#f1fffb")))
    if happy > .5:
        c.drawCircle(26, -13, 24, fill(col("#5b4468")))
        c.drawPath(path(("m", 10, -10), ("q", 26, -28, 42, -10)), stroke(col("#140d1d"), 5))
    else:
        c.drawCircle(33, -13, 14, fill(col("#05070d")))
        c.drawCircle(38, -19, 5, fill(0xFFFFFFFF))
    c.restore()


def heart(c, x, y, s, a, hex_="#ff7d9c"):
    p = path(("m", 0, 34), ("c", -64, -10, -40, -54, 0, -22), ("c", 40, -54, 64, -10, 0, 34), "z")
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.drawPath(p, fill(col(hex_, a * .6), 16, PLUS))
    c.drawPath(p, fill(col(hex_, a)))
    c.restore()


def bubbles(c, x, y, t, t0, n=12, seed=1, size=1.0):
    r = random.Random(seed)
    for _ in range(n):
        dx, v, rr, d = r.uniform(-90, 90), r.uniform(170, 420), r.uniform(5, 18) * size, r.uniform(0, .35)
        k = t - t0 - d
        if k > 0:
            a = clamp(1 - k / 1.8)
            c.drawCircle(x + dx * (1 + k) + 14 * wob(k, 1.3, dx), y - v * k, rr, stroke(col("#c9fff8", .75 * a), 3))


def zoom(c, k, x=W / 2, y=H / 2, dx=0.0, dy=0.0):
    c.translate(x + dx, y + dy)
    c.scale(k, k)
    c.translate(-x, -y)


def shake(t, t0, amp=16, dur=.45):
    k = clamp(1 - (t - t0) / dur) if t >= t0 else 0
    return amp * k * math.sin(t * 95), amp * k * math.cos(t * 83)


def blinks(t, *at):
    return max([clamp(1 - abs(t - a) / .1) for a in at] or [0])


# ── escenas ────────────────────────────────────────────────────────────────
def scene_intro(c, t, d):
    """Caída desde el azul hasta la oscuridad; se enciende la luz y aparece la cara."""
    k = ease(t, 0, 1.5)
    top = skia.ColorSetRGB(*(int(lerp(a, b, k)) for a, b in ((10, 3), (110, 26), (150, 38))))
    on = clamp(ease(t, .15, .45) - .6 * ease(t, .45, .55) + .6 * ease(t, .6, .75))
    zoom(c, 1 + .16 * ease(t, .4, d), 560, 860)
    water(c, t, on, (800, 520), (0, 900 * k), "#%06x" % (top & 0xFFFFFF), rocks=k > .97)
    for i in range(16):  # estelas de la caída
        x, s = (i * 197) % W, 1 - k
        y = (i * 331 - t * 2600) % (H + 400) - 200
        c.drawLine(x, y, x, y + 260 * s, stroke(col("#bff4ff", .22 * s), 4, 2, PLUS))
    l = angler(c, 500, 950, 1.62, t, .22 + .16 * ease(t, 1.6, 2.4) * (.6 + .4 * wob(t, .5)), light=on,
               look=(.8, .1), blink=blinks(t, 2.7))
    front(c, t, l, on)
    m = int(lerp(0, 1000, k))
    text(c, f"-{m:,} m", W / 2, 1420, 92, col("#e9fffb", .95 * (1 - ease(t, d - 1, d - .6))), 12)


def scene_hungry(c, t, d):
    """Sin luz y con la barriga vacía; peces que se escapan."""
    dim = .13 + .06 * wob(t, .8)
    water(c, t, .32, (780, 520), (t * 30, 0))
    for i in range(7):
        x = (i * 260 + t * (150 + i * 17)) % 1700 - 300
        lantern(c, x, 560 + (i * 173) % 820, .55 + .12 * (i % 3), t, 1, .1, i)
    l = angler(c, 480 + 14 * wob(t, .25), 910, 1.42, t, .12, .78 + .03 * wob(t, 1.2), dim,
               look=(wob(t, .33), .25 * wob(t, .5)), blink=blinks(t, 1.5, 3.9), angry=.35)
    g = clamp(wob(t, .55)) ** 3  # rugido de tripas
    for k in range(3):
        c.drawArc(skia.Rect.MakeXYWH(330 - k * 26, 1090 - k * 20, 190 + k * 52, 130 + k * 40), 30, 120, False,
                  stroke(col("#ffd36e", .6 * g / (k + 1)), 6))
    front(c, t, l, .25, (t * 30, 0), .72)


def scene_lure(c, t, d):
    """Zoom a las bacterias que brillan dentro del señuelo y, después, los peces acuden."""
    a = d * .52
    if t < a:
        k = ease(t, 0, a * .55)
        water(c, t, .7, (540, 820), rocks=False)
        R = lerp(60, 430, k)
        glow(c, 540, 860, R * 2.3, LURE, .75)
        c.drawCircle(540, 860, R, fill(0xFFFFFFFF, shader=radial(500, 800, R * 1.15, [
            (0, col("#1a6d70")), (.7, col("#0b3b44")), (1, col("#6ff5e8"))])))
        c.save()
        c.clipPath(skia.Path().addCircle(540, 860, R * .97), skia.ClipOp.kIntersect, True)
        for bx, by, ph, sp in BUGS:
            if bx * bx + by * by > 1:
                continue
            x = 540 + R * (.86 * bx + .07 * wob(t, .5 * sp, ph))
            y = 860 + R * (.86 * by + .07 * wob(t, .43 * sp, ph + 2))
            pl = .55 + .45 * wob(t, .9 * sp, ph)
            c.save()
            c.translate(x, y)
            c.rotate(math.degrees(ph) + 24 * wob(t, .6 * sp, ph))
            z = R / 430 * sp
            c.scale(z, z)
            r = skia.Rect.MakeXYWH(-34, -13, 68, 26)
            c.drawRoundRect(r, 13, 13, fill(col("#7dfff0", .8 * pl), 16, PLUS))
            c.drawRoundRect(r, 13, 13, fill(col("#c8fff6" if pl > .5 else "#58cfc6")))
            tail = path(("m", -34, 0), ("c", -54, 14 * wob(t, 3, ph), -70, -14 * wob(t, 3, ph), -90, 8 * wob(t, 3, ph)))
            c.drawPath(tail, stroke(col("#8ffbee", .7), 4))
            c.restore()
        c.restore()
        c.drawCircle(540, 860, R, stroke(col("#d9fff8", .9), 9))
        c.drawCircle(540, 860, R, stroke(col("#8ffbee", .5), 26, 14, PLUS))
        front(c, t, (540, 860), 1)
        return
    u = t - a
    e = d - a
    snap = e - .62
    c.save()
    zoom(c, 1 + .1 * ease(u, 0, e), 640, 800, *shake(u, snap + .08))
    lit = back(u, 0, .4)
    water(c, t, lit, (720, 480))
    mouth = lerp(.3, .75, ease(u, snap - .5, snap)) * (1 - ease(u, snap, snap + .1)) + .06
    l = angler(c, 400 + 60 * ease(u, snap - .06, snap + .08), 930, 1.42, t, mouth, light=lit, look=(1, -.3),
               blink=0, angry=1)
    for i in range(6):
        k = ease(u, .1 + i * .07, snap + i * .05)
        x = lerp(1240 + i * 60, (880, 830, 960, 900, 800, 990)[i], k)
        y = lerp(500 + i * 170, (420, 700, 560, 820, 560, 700)[i], k)
        if i == 1:
            x, y = lerp(x, 690, ease(u, snap - .3, snap)), lerp(y, 950, ease(u, snap - .3, snap))
            if u > snap + .05:
                continue
        elif u > snap:
            x += 900 * (u - snap)
        lantern(c, x, y, .82, t, -1 if u <= snap else 1, .9 * k, i)
    bubbles(c, 720, 930, u, snap + .05, 14)
    c.restore()
    front(c, t, l, 1)


def scene_giant(c, t, d):
    """Un pez del doble de tamaño entra despacio en el círculo de luz."""
    k = ease(t, 0, min(2.6, d * .5))
    zoom(c, lerp(1.12, 1.0, k), 540, 860)
    water(c, t, .85, (430, 560), (t * 16, 0))
    x = lerp(1560, 745, k) + 12 * wob(t, .3)
    big_fish(c, x + 25, 700 + 14 * wob(t, .27, 1), 1.02, t, -1, .25 + .6 * k)
    l = angler(c, 250, 1130, .86, t, .1 + .1 * ease(t, 2, 3), light=1, look=(.9, -.7), blink=blinks(t, 2.4), angry=.4)
    front(c, t, l, .9)


def scene_swallow(c, t, d):
    """Ataque, trago imposible y barriga enorme."""
    hit = .62
    gulp = ease(t, hit, hit + .8)
    full = back(t, hit + .6, hit + 1.35, 2.6)
    c.save()
    zoom(c, 1 + .06 * ease(t, 1.4, d), 540, 900, *shake(t, hit, 24))
    water(c, t, .95, (640, 480), (300 * ease(t, .2, hit), 0))
    s = lerp(.86, 1.42, ease(t, .1, hit + .9))
    x = lerp(250, 430, ease(t, .15, hit + .1))
    y = lerp(1130, 900, ease(t, 0, hit + .2))
    mouth = lerp(.15, 1.3, ease(t, .1, hit - .05)) * (1 - ease(t, hit + .62, hit + .84)) + .05
    b = 1 + (.62 * full if t > hit + .55 else 0) + .035 * wob(t, 1.7) * clamp(full)
    # la presa, en coordenadas de la boca
    px, py = lerp(770, x + 330 * s, ease(t, 0, hit)), lerp(700, y + 45 * s, ease(t, 0, hit))
    lx, ly = lerp((px - x) / s, -95, gulp), lerp((py - y) / s, 60, gulp)
    ls = lerp(1.02 / s, .27, ease(t, hit - .1, hit + .75))

    def prey():
        if gulp < .97:
            big_fish(c, lx, ly, ls, t * 2.5, -1, .55, scared=1)

    l = angler(c, x, y, s, t, mouth, b, 1, look=(.9, 0), blink=blinks(t, hit + 1.55, hit + 1.8, d - .8),
               xray=ease(t, hit + .8, hit + 1.4), angry=lerp(1, .1, clamp(full)), prey=prey)
    bubbles(c, 760, 900, t, hit + .6, 22, 4, 1.4)
    bubbles(c, 760, 860, t, hit + 1.7, 6, 8, 1.6)
    c.restore()
    front(c, t, l, 1)


def scene_bite(c, t, d):
    """Algo diminuto sale de la oscuridad y muerde."""
    hit = d * .42
    c.save()
    k = ease(t, hit - .1, hit + .5)
    zoom(c, lerp(1.0, 1.35, k), 500, 1180, *shake(t, hit, 20))
    water(c, t, .85, (760, 480))
    l = angler(c, 520, 860, 1.42, t, .1 + .5 * clamp(1 - abs(t - hit - .15) / .3), 1.18, 1,
               look=(lerp(.5, -.9, ease(t, hit, hit + .2)), lerp(0, 1, ease(t, hit, hit + .2))),
               angry=lerp(.2, 1, k), tilt=-7 * clamp(1 - abs(t - hit - .12) / .3))
    m = ease(t, hit * .35, hit)
    x = lerp(-160, 336, m)
    y = lerp(1560, 1192, m) + 40 * wob(t, 1.6) * (1 - m)
    if m < 1:
        for i in range(6):
            c.drawLine(x - 60 - i * 8, y - 40 + i * 16, x - 170 - i * 14, y - 20 + i * 24, stroke(col("#bff4ff", .3), 4, 2))
    male(c, x, y, 1.05, t * (1 + m), 1, .7, tilt=-32, bite=1)
    c.restore()
    if t > hit:
        a = 1 - ease(t, hit + .5, hit + .9)
        text(c, "!", 235, 640 - 20 * back(t, hit, hit + .25), 210 * back(t, hit, hit + .25) + 1, col("#ffe500", a), 16)
    front(c, t, l, .9)


def scene_male(c, t, d):
    """Primer plano: ella lo mira, él no se suelta."""
    zoom(c, 1 + .05 * ease(t, 0, d), 420, 1050)
    water(c, t, .9, (860, 300), rocks=False)
    c.save()  # la acción cabe entre los botones y los subtítulos
    c.translate(0, -175)
    zoom(c, .8, 330, 1205)
    tug = 5 * wob(t, 5) * clamp(wob(t, .5))
    l = angler(c, 640, 800, 1.95, t, .12, 1.1, 1, look=(-1, 1), blink=blinks(t, 1.7, 1.95, 4.2), angry=.25, swim=.7)
    male(c, 330 + tug, 1205, 1.85, t, 1, .9, tilt=-26 + tug, bite=.9)
    if t > 1:
        for i in range(2):
            u = (t * .55 + i * .5) % 1
            heart(c, 170 + 26 * wob(u, 1, i), 1040 - 210 * u, .5 + .35 * u, .85 * math.sin(math.pi * u))
    c.restore()
    front(c, t, (330 + .8 * (l[0] - 330), 1030 + .8 * (l[1] - 1205)), .9)


def scene_fuse(c, t, d):
    """Corte anatómico: los vasos sanguíneos se unen y la sangre circula entre los dos."""
    k = ease(t, .7, d * .5)
    zoom(c, lerp(1, 1.12, ease(t, .4, d)), 470, 1010)
    water(c, t, .75, (900, 300), rocks=False)
    c.save()  # la acción cabe entre los botones y los subtítulos
    c.translate(0, -165)
    zoom(c, .8, 352, 1168)
    l = angler(c, 700, 780, 1.95, t, .1, 1.12, .8, look=(-1, .9), blink=blinks(t, 1.2, 4.6), angry=0, swim=.6)
    male(c, 352 + 16 * k, 1168, 1.85, t, 1, .8, tilt=-24, bite=.3, happy=1 if k > .6 else 0, swim=1 - .7 * k)
    # zona fundida
    c.drawOval(skia.Rect.MakeXYWH(440, 1040, 150, 150), fill(col("#5a3c5c", .75 * k), 22))
    veins = [((300, 1200), (420, 1180), (470, 1040), (760, 960)), ((270, 1160), (420, 1100), (520, 1130), (820, 1060)),
             ((330, 1235), (460, 1230), (560, 1160), (700, 1130))]
    for i, (p0, p1, p2, p3) in enumerate(veins):
        g = ease(t, .8 + i * .25, 1.9 + i * .25)
        if g <= 0:
            continue
        p = path(("m", *p0), ("c", *p1, *p2, *p3))
        pm = skia.PathMeasure(p, False)
        part = skia.Path()
        pm.getSegment(0, pm.getLength() * g, part, True)
        c.drawPath(part, stroke(col("#ff3b5c", .5 * g), 30, 14, PLUS))
        c.drawPath(part, stroke(col("#7a1226"), 17))
        c.drawPath(part, stroke(col("#e23a55"), 10))
        for j in range(7):
            u = (j / 7 + t * .32 * (1 if i % 2 else -1)) % 1
            if u < g:
                q, _ = pm.getPosTan(pm.getLength() * u)
                c.drawCircle(q.x(), q.y(), 8.5, fill(col("#ffd0d6")))
    if k > .5:
        beat = 1 + .16 * max(0, wob(t, 1.2)) ** 4
        heart(c, 512, 1010, 1.25 * beat * back(t, d * .4, d * .4 + .4), .95)
    c.restore()
    front(c, t, (352 + .8 * (l[0] - 352), 1003 + .8 * (l[1] - 1168)), .8)


def scene_together(c, t, d):
    """Plano general: los dos se alejan juntos."""
    k = ease(t, 0, d)
    x, y, s = lerp(470, 600, k), lerp(880, 820, k), lerp(1.35, .92, k)
    water(c, t, .85, (x + 330 * s, y - 330 * s), (t * 55, 0))
    for i in range(5):
        lantern(c, (1300 - t * 120 - i * 210) % 1500 - 200, 1230 + 75 * i % 300, .42, t, -1, .15, i)
    male(c, x - 165 * s, y + 238 * s, .74 * s, t, 1, .8, tilt=-24, happy=1)
    l = angler(c, x, y, s, t, .12, 1.12, 1, look=(.6, 0), blink=blinks(t, 1.4, d - .9), angry=0)
    male(c, x - 165 * s, y + 238 * s, .74 * s, t, 1, .8, tilt=-24, happy=1)
    for i in range(3):
        u = (t * .4 + i / 3) % 1
        heart(c, x - 120 * s + 30 * wob(u, 1, i * 2), y + 120 * s - 330 * u, .35 + .3 * u, .7 * math.sin(math.pi * u))
    front(c, t, l, .9, (t * 55, 0))


def scene_score(c, t, d):
    """Tres luces, tres respuestas: ¿cuántas has encendido?"""
    water(c, t, .9, (820, 700))
    l = angler(c, 470, 1040, 1.5, t, .3 + .12 * wob(t, .8), light=1, look=(.2, .5), blink=blinks(t, 1.1, 2.3), angry=.4)
    for i in range(3):
        k = back(t, .15 + i * .3, .5 + i * .3)
        if t < .15 + i * .3:
            continue
        x, y = 270 + i * 270, 330 + 10 * wob(t, .5, i)
        glow(c, x, y, 190 * k, "#ffe500", .65)
        c.drawCircle(x, y, 74 * k, fill(col("#ffe500")))
        c.drawCircle(x, y, 74 * k, stroke(col("#fff7a8"), 7))
        text(c, str(i + 1), x, y + 34 * k, 96 * max(k, .01), col("#1a1030"))
    front(c, t, l, .9)


# ── sonido: (momento, efecto) de cada escena ───────────────────────────────
def sounds(name, d):
    a = d * .52
    return {
        "intro": [(.15, "power")],
        "hungry": [(1.2, "growl")],
        "lure": [(.1, "power"), (a, "power"), (d - .57, "chomp")],
        "swallow": [(.55, "chomp"), (1.2, "gulp"), (2.2, "bubble")],
        "bite": [(d * .42, "chomp")],
        "fuse": [(d * .4 + k * .83, "heart") for k in range(int((d * .6) / .83))],
        "together": [(.4 + k * .83, "heart") for k in range(3)],
        "score": [(.15 + i * .3, "bubble") for i in range(3)],
    }.get(name, [])
