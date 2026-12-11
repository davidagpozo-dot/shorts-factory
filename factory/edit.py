"""Paso 5: montaje con ffmpeg. Clips 9:16, subtítulos palabra a palabra, voz y música."""
from __future__ import annotations

import random
import subprocess
from pathlib import Path

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
PALETTE = ["0x0f2027:0x2c5364", "0x232526:0x414345", "0x1a2a6c:0xb21f1f", "0x141e30:0x243b55", "0x3a1c71:0xd76d77"]


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cmd], check=True, cwd=cwd)


def render_scene(visual: dict, dur: float, out: Path, cfg: dict) -> Path:
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    grade = "eq=brightness=-0.05:saturation=1.1"
    if visual["type"] == "video":
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps},{grade}"
        _run(["-stream_loop", "-1", "-i", str(visual["path"]), "-t", f"{dur:.3f}", "-vf", vf, "-an", *ENC, str(out)])
    elif visual["type"] == "photo":
        frames = int(dur * fps) + 1
        z_in = random.choice([True, False])
        zoom = "min(zoom+0.0009,1.18)" if z_in else "if(eq(on,0),1.18,max(zoom-0.0009,1))"
        vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='{zoom}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps},"
              f"setsar=1,{grade}")
        _run(["-loop", "1", "-i", str(visual["path"]), "-t", f"{dur:.3f}", "-vf", vf, "-an", *ENC, str(out)])
    else:
        c0, c1 = random.choice(PALETTE).split(":")
        src = f"gradients=s={W}x{H}:c0={c0}:c1={c1}:speed=0.01:r={fps}:d={dur:.3f}"
        _run(["-f", "lavfi", "-i", src, "-vf", "setsar=1", "-an", *ENC, str(out)])
    return out


def _ts(t: float) -> str:
    t = max(t, 0)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_captions(words: list[dict], total: float, out: Path, cfg: dict) -> Path:
    """Subtítulos estilo 'viral': bloques de N palabras, la palabra que suena en amarillo."""
    v = cfg["video"]
    n = v["caption_words"]
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {v['width']}
PlayResY: {v['height']}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{v['font']},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    clean = lambda w: w.replace("{", "").replace("}", "").upper()  # noqa: E731
    groups = [words[i:i + n] for i in range(0, len(words), n)]
    lines = []
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else min(g[-1]["end"] + 0.4, total)
        for wi, w in enumerate(g):
            start = w["start"]
            end = g[wi + 1]["start"] if wi + 1 < len(g) else g_end
            parts = [("{\\c&H00E5FF&}" + clean(x["word"]) + "{\\c&HFFFFFF&}") if j == wi else clean(x["word"])
                     for j, x in enumerate(g)]
            pop = "{\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
            lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{{\\pos({v['width']//2},{int(v['height']*0.62)})}}"
                         f"{pop}{' '.join(parts)}")
    out.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return out


def assemble(scene_clips: list[Path], voice: Path, words: list[dict], total: float,
             workdir: Path, out: Path, cfg: dict) -> Path:
    concat_list = workdir / "scenes.txt"
    concat_list.write_text("".join(f"file '{p.resolve()}'\n" for p in scene_clips))
    _run(["-f", "concat", "-safe", "0", "-i", str(concat_list.resolve()), "-c", "copy", "scenes.mp4"], cwd=workdir)
    build_captions(words, total, workdir / "captions.ass", cfg)

    music_files = [p for p in Path("music").glob("*") if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".ogg"}]
    inputs = ["-i", "scenes.mp4", "-i", str(voice.resolve())]
    if music_files:
        inputs += ["-stream_loop", "-1", "-i", str(random.choice(music_files).resolve())]
        vol = cfg["video"]["music_volume"]
        afilter = (f"[2:a]volume={vol},afade=t=out:st={max(total-1.5,0):.2f}:d=1.5[m];"
                   f"[1:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    else:
        afilter = "[1:a]anull[a]"
    filt = f"[0:v]ass=captions.ass,format=yuv420p[v];{afilter}"
    _run([*inputs, "-filter_complex", filt, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
          *ENC, "-r", str(cfg["video"]["fps"]), "-c:a", "aac", "-b:a", "192k",
          "-movflags", "+faststart", str(out.resolve())], cwd=workdir)
    print(f"[edit] vídeo final: {out} ({total:.1f}s)")
    return out
