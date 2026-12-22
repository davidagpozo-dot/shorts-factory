"""Recorta una imagen con paneles verticales separados por líneas blancas en imágenes 1080x1920.

Uso: python3 tools/split_panels.py imagen.jpg salida1.jpg salida2.jpg salida3.jpg
"""
import sys

import numpy as np
from PIL import Image, ImageFilter


def split(src: str, outs: list[str], pad: int = 3) -> None:
    im = Image.open(src).convert("RGB")
    white = (np.asarray(im).min(axis=2) > 225).mean(axis=0) > 0.95
    panels, start = [], None
    for x in range(im.width + 1):
        inside = x < im.width and not white[x]
        if inside and start is None:
            start = x
        elif not inside and start is not None:
            if x - start > im.width * 0.1:
                panels.append((start + (pad if start else 0), x - (pad if x < im.width else 0)))
            start = None
    if len(panels) != len(outs):
        sys.exit(f"Encontrados {len(panels)} paneles, esperaba {len(outs)}: {panels}")
    for (left, right), out in zip(panels, outs):
        w, h = right - left, im.height
        tw, th = min(w, round(h * 9 / 16)), min(h, round(w * 16 / 9))
        x, y = left + (w - tw) // 2, (h - th) // 2
        panel = im.crop((x, y, x + tw, y + th)).resize((1080, 1920), Image.LANCZOS)
        panel.filter(ImageFilter.UnsharpMask(2.2, 70, 2)).save(out, quality=92)
        print(out, (tw, th))


if __name__ == "__main__":
    split(sys.argv[1], sys.argv[2:])
