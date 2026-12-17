"""Miniatura vertical 1080x1920 para el Short: imagen del tema + texto gancho grande."""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
YELLOW, WHITE = (255, 229, 0), (255, 255, 255)
W, H = 1080, 1920


def _font(size: int) -> ImageFont.FreeTypeFont:
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def _fit(draw: ImageDraw.ImageDraw, text: str, max_size: int, max_w: int) -> ImageFont.FreeTypeFont:
    size = max_size
    while size > 40 and draw.textlength(text, font=_font(size)) > max_w:
        size -= 4
    return _font(size)


def frame_from_video(video: Path, out: Path, t: float = 0.0) -> Path:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(video),
                    "-frames:v", "1", str(out)], check=True)
    return out


def make_thumbnail(bg: Path | None, lines: list[str], out: Path, highlight: int | None = None) -> Path:
    """lines: 2-4 líneas cortas en mayúsculas. highlight: índice de la línea en amarillo (por defecto la última)."""
    highlight = len(lines) - 1 if highlight is None else highlight
    if bg and Path(bg).exists():
        img = Image.open(bg).convert("RGB")
        scale = max(W / img.width, H / img.height)
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        left, top = (img.width - W) // 2, (img.height - H) // 2
        img = img.crop((left, top, left + W, top + H))
        img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.25)).enhance(1.1)
    else:
        img = Image.new("RGB", (W, H), (20, 24, 40))

    # degradado oscuro arriba para que el texto se lea siempre
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(0, 900):
        sd.line([(0, y), (W, y)], fill=int(215 * (1 - y / 900) ** 1.3))
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, shade)

    draw = ImageDraw.Draw(img)
    y = 150
    for i, line in enumerate(lines):
        big = i == highlight
        font = _fit(draw, line, 210 if big else 120, W - 110)
        tw = draw.textlength(line, font=font)
        x = (W - tw) / 2
        stroke = 14 if big else 10
        # sombra suave
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).text((x + 10, y + 14), line, font=font, fill=(0, 0, 0, 200),
                                    stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        img.paste(shadow.filter(ImageFilter.GaussianBlur(10)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(10)))
        draw = ImageDraw.Draw(img)
        draw.text((x, y), line, font=font, fill=YELLOW if big else WHITE, stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += int(font.size * 1.12)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=92)
    return out
