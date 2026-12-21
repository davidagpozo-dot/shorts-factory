"""Efecto 2.5D / parallax: separa el sujeto del fondo con IA (rembg) y mueve cada capa a distinta velocidad.

- El fondo se rellena donde estaba el sujeto (inpainting) y se desenfoca un poco (profundidad de campo).
- El sujeto lleva una sombra suave, se acerca más rápido que el fondo y se desplaza en sentido contrario.
- Si la IA no encuentra un sujeto claro, devuelve None y se usa el movimiento normal.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

import cv2
import numpy as np

_SESSION = None


def _session(model: str):
    global _SESSION
    if _SESSION is None:
        from rembg import new_session
        _SESSION = new_session(model)
    return _SESSION


def make_layers(canvas_path: Path, model: str = "isnet-general-use") -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Devuelve (fondo BGR, sujeto BGR, alfa 0..1) del mismo tamaño que el lienzo, o None."""
    from rembg import remove

    img = cv2.imread(str(canvas_path))
    if img is None:
        return None
    h, w = img.shape[:2]
    small = cv2.resize(img, (w * 1024 // h, 1024), interpolation=cv2.INTER_AREA)
    mask_small = remove(cv2.cvtColor(small, cv2.COLOR_BGR2RGB), session=_session(model), only_mask=True)
    mask_small = np.asarray(mask_small, dtype=np.float32) / 255.0
    if mask_small.ndim == 3:
        mask_small = mask_small[..., 0]

    cover = float((mask_small > 0.5).mean())
    if not 0.03 <= cover <= 0.65:  # sin sujeto claro (paisaje, textura...) o el "sujeto" es toda la foto
        return None
    # si el sujeto toca casi todo el borde, la separación no tiene sentido
    border = np.concatenate([mask_small[0], mask_small[-1], mask_small[:, 0], mask_small[:, -1]])
    if (border > 0.5).mean() > 0.5:
        return None

    alpha = cv2.resize(mask_small, (w, h), interpolation=cv2.INTER_LINEAR)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.2)  # bordes suaves

    # fondo: borrar el sujeto (máscara dilatada) e inpainting a baja resolución
    hole = (cv2.dilate((mask_small > 0.25).astype(np.uint8), np.ones((15, 15), np.uint8), iterations=3) * 255)
    bg_small = cv2.inpaint(small, hole, 9, cv2.INPAINT_TELEA)
    bg_small = cv2.GaussianBlur(bg_small, (0, 0), 3.5)
    bg = cv2.resize(bg_small, (w, h), interpolation=cv2.INTER_CUBIC)
    # mezcla: fuera del hueco se conserva el fondo original (ligeramente desenfocado)
    hole_big = cv2.resize(hole, (w, h)).astype(np.float32) / 255.0
    hole_big = cv2.GaussianBlur(hole_big, (0, 0), 12)[..., None]
    orig_soft = cv2.GaussianBlur(img, (0, 0), 2.0)
    bg = (orig_soft * (1 - hole_big) + bg * hole_big).astype(np.uint8)
    return bg, img, alpha


def _affine(scale: float, cx: float, cy: float, out_w: int, out_h: int, src_w: int, src_h: int) -> np.ndarray:
    """Matriz que muestra el lienzo a 'scale' de zoom con el centro de vista en (cx, cy) (coordenadas 0..1)."""
    base = out_w / src_w  # el lienzo es 2x
    s = base * scale
    tx = out_w / 2 - s * cx * src_w
    ty = out_h / 2 - s * cy * src_h
    return np.float32([[s, 0, tx], [0, s, ty]])


def render_parallax(layers, frames: int, fps: int, out: Path, W: int, H: int,
                    punches: list[float] | None = None, variant: int = 0) -> Path:
    bg, fg, alpha = layers
    sh, sw = bg.shape[:2]
    punches = punches or []
    # sombra del sujeto: alfa desenfocado y desplazado hacia abajo
    shadow = cv2.GaussianBlur(alpha, (0, 0), 25)
    shadow = np.roll(shadow, int(sh * 0.012), axis=0) * 0.55

    # direcciones según la variante: el fondo va hacia un lado y el sujeto hacia el contrario
    ang = [0, math.pi, math.pi / 2, -math.pi / 2, math.pi / 4, 3 * math.pi / 4][variant % 6]
    dx, dy = math.cos(ang) * 0.035, math.sin(ang) * 0.025

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    try:
        for f in range(frames):
            t = f / fps
            p = f / max(frames - 1, 1)
            e = p * p * (3 - 2 * p)
            bump = sum(math.exp(-(t - tk) * 7) for tk in punches if t >= tk)
            shake_x = 0.004 * bump * math.sin(f * 2.1)
            shake_y = 0.004 * bump * math.cos(f * 2.7)
            # fondo: zoom lento, se mueve en una dirección
            mb = _affine(1.06 + 0.05 * e, 0.5 + dx * (e - 0.5), 0.5 + dy * (e - 0.5), W, H, sw, sh)
            # sujeto: se acerca más rápido y va en sentido contrario (+ golpe de zoom en palabras clave)
            mf = _affine(1.04 + 0.14 * e + 0.08 * bump, 0.5 - dx * (e - 0.5) + shake_x,
                         0.5 - dy * (e - 0.5) + shake_y, W, H, sw, sh)
            b = cv2.warpAffine(bg, mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            fr = cv2.warpAffine(fg, mf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            a = cv2.warpAffine(alpha, mf, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            s = cv2.warpAffine(shadow, mf, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            b = b.astype(np.float32) * (1 - s)
            frame = b * (1 - a) + fr.astype(np.float32) * a
            proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError("ffmpeg falló al codificar el parallax")
    return out
