"""Motor de animación 2D propio (skia): cada escena es una función draw(canvas, t, dur) dibujada fotograma a fotograma."""
from __future__ import annotations

import importlib
import math
import random
import subprocess
from pathlib import Path

import skia

W, H = 1080, 1920
TAU = math.tau
PLUS = skia.BlendMode.kPlus


# ── utilidades de tiempo ───────────────────────────────────────────────────
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def ease(t: float, t0: float, t1: float) -> float:
    """0→1 suave entre t0 y t1."""
    k = clamp((t - t0) / max(t1 - t0, 1e-6))
    return k * k * (3 - 2 * k)


def back(t: float, t0: float, t1: float, s: float = 1.9) -> float:
    """0→1 con rebote (se pasa un poco y vuelve)."""
    k = clamp((t - t0) / max(t1 - t0, 1e-6)) - 1
    return 1 + (s + 1) * k ** 3 + s * k * k


def wob(t: float, freq: float, phase: float = 0.0) -> float:
    return math.sin(TAU * freq * t + phase)


# ── utilidades de dibujo ───────────────────────────────────────────────────
def col(hex_: str, a: float = 1.0) -> int:
    v = int(hex_.lstrip("#"), 16)
    return skia.Color(v >> 16 & 255, v >> 8 & 255, v & 255, int(255 * clamp(a)))


def fill(color: int, blur: float = 0, blend=None, shader=None) -> skia.Paint:
    p = skia.Paint(Color=color, AntiAlias=True)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend is not None:
        p.setBlendMode(blend)
    if shader is not None:
        p.setShader(shader)
    return p


def stroke(color: int, width: float, blur: float = 0, blend=None) -> skia.Paint:
    p = fill(color, blur, blend)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(width)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def radial(x: float, y: float, r: float, stops: list[tuple[float, int]]):
    return skia.GradientShader.MakeRadial((x, y), max(r, 0.1), [c for _, c in stops], [s for s, _ in stops])


def linear(y0: float, y1: float, colors: list[int]):
    return skia.GradientShader.MakeLinear([(0, y0), (0, y1)], colors)


def glow(c: skia.Canvas, x: float, y: float, r: float, hex_: str, a: float) -> None:
    """Luz suave que se suma al fondo."""
    c.drawCircle(x, y, r, fill(0xFFFFFFFF, blend=PLUS, shader=radial(
        x, y, r, [(0, col(hex_, a)), (.25, col(hex_, a * .45)), (.6, col(hex_, a * .1)), (1, col(hex_, 0))])))


def path(*cmds) -> skia.Path:
    """path(('m',x,y), ('c',x1,y1,x2,y2,x,y), ('q',x1,y1,x,y), ('l',x,y), 'z')"""
    p = skia.Path()
    fn = {"m": p.moveTo, "l": p.lineTo, "c": p.cubicTo, "q": p.quadTo}
    for k in cmds:
        p.close() if k == "z" else fn[k[0]](*k[1:])
    return p


_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def text(c: skia.Canvas, s: str, x: float, y: float, size: float, color: int, outline: float = 0) -> None:
    face = next((skia.Typeface.MakeFromFile(f) for f in _FONTS if Path(f).exists()), None) or skia.Typeface("Arial")
    f = skia.Font(face, size)
    x -= f.measureText(s) / 2
    if outline:
        c.drawString(s, x, y, f, stroke(col("#000000", skia.ColorGetA(color) / 255), outline))
    c.drawString(s, x, y, f, fill(color))


def vignette(c: skia.Canvas, a: float = .55) -> None:
    c.drawPaint(fill(0xFFFFFFFF, shader=radial(W / 2, H * .47, 1480, [
        (0, col("#000000", 0)), (.5, col("#000000", 0)), (1, col("#000000", a))])))


class Snow:
    """Nieve marina en capas: las partículas cercanas son grandes, borrosas y se mueven más."""

    def __init__(self, n: int = 130, seed: int = 1):
        r = random.Random(seed)
        self.p = [(r.random(), r.random(), r.random() ** 2, r.random() * TAU) for _ in range(n)]

    def draw(self, c: skia.Canvas, t: float, lights: list[tuple[float, float, float]] = (), cam=(0, 0),
             near: bool = False, fall: float = 34, base: float = .10) -> None:
        for x, y, z, ph in self.p:
            if (z > .72) != near:
                continue
            depth = .25 + z * 1.6
            px = (x * (W + 200) + wob(t, .07, ph) * 26 * depth - cam[0] * depth) % (W + 200) - 100
            py = (y * (H + 200) + t * fall * depth - cam[1] * depth) % (H + 200) - 100
            a = base
            for lx, ly, lr in lights:
                a += .85 * clamp(1 - math.hypot(px - lx, py - ly) / max(lr, 1)) ** 2
            size = 1.4 + z * (16 if near else 4)
            c.drawCircle(px, py, size, fill(col("#a9e8ee", a * (.35 if near else .9)), 7 if near else 0, PLUS))


# ── salida a vídeo ─────────────────────────────────────────────────────────
def render(name: str, dur: float, out: Path, fps: int = 30, size: tuple[int, int] = (W, H)) -> Path:
    """name = 'modulo:escena' (p. ej. 'anglerfish:lure'). Dibuja la escena y la codifica con ffmpeg."""
    mod, fn = name.split(":")
    draw = getattr(importlib.import_module(f"factory.anims.{mod}"), f"scene_{fn}")
    surf = skia.Surface(*size)
    k = size[0] / W
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{size[0]}x{size[1]}",
         "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i in range(max(int(round(dur * fps)), 2)):
        c = surf.getCanvas()
        c.save()
        c.scale(k, k)
        c.clear(0xFF000000)
        draw(c, i / fps, dur)
        c.restore()
        ff.stdin.write(surf.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(f"ffmpeg falló al codificar {name}")
    return out


def still(name: str, t: float, dur: float, out: Path) -> None:
    mod, fn = name.split(":")
    draw = getattr(importlib.import_module(f"factory.anims.{mod}"), f"scene_{fn}")
    surf = skia.Surface(W, H)
    draw(surf.getCanvas(), t, dur)
    surf.makeImageSnapshot().save(str(out), skia.kPNG)


if __name__ == "__main__":  # python -m factory.anims.engine modulo:escena duración salida.mp4 fps
    import sys
    render(sys.argv[1], float(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
