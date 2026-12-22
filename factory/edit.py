"""Paso 5: montaje con ffmpeg.

- Cada escena: foto con movimiento de cámara variado (zoom, paneo, diagonal) con suavizado,
  "golpes" de zoom con temblor sincronizados con las palabras clave, y relleno desenfocado
  para fotos horizontales (no se recortan).
- Transiciones entre escenas (xfade) con un "whoosh" sintetizado.
- Subtítulos palabra a palabra, palabras clave en rojo, cifras grandes animadas ("stat"),
  tarjeta de gancho al inicio y barra de progreso.
"""
from __future__ import annotations

import random
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
PALETTE = ["0x0f2027:0x2c5364", "0x232526:0x414345", "0x1a2a6c:0xb21f1f", "0x141e30:0x243b55", "0x3a1c71:0xd76d77"]
MOTIONS = ["zoom_in", "pan_lr", "zoom_out", "pan_up", "diag", "pan_rl", "pan_down"]
TRANSITIONS = ["slideleft", "smoothup", "zoomin", "slideup", "hblur", "smoothleft", "circleopen", "wipeup"]
TRANS_DUR = 0.3
EMPHASIS = {"never", "only", "every", "biggest", "largest", "smallest", "fastest", "hotter", "deadly", "secret",
            "impossible", "million", "billion", "thousand", "hundred", "zero", "actually", "clone", "blue",
            "three", "nobody", "forever", "instantly", "invisible", "giant", "tiny"}


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cmd], check=True, cwd=cwd)


# ── Planificación de efectos ───────────────────────────────────────────────
def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def plan_effects(scenes: list[dict], words: list[dict], durs: list[float]) -> dict:
    """Decide qué palabras llevan golpe de zoom y dónde aparecen las cifras grandes."""
    starts = [sum(durs[:i]) for i in range(len(durs))]
    emphasis_idx: set[int] = set()
    punches: list[list[float]] = [[] for _ in scenes]   # tiempos relativos a cada escena
    stats: list[dict] = []
    for si, scene in enumerate(scenes):
        s0, s1 = starts[si], starts[si] + durs[si]
        idxs = [i for i, w in enumerate(words) if s0 - 0.01 <= w["start"] < s1]
        wanted = scene.get("emphasis") or []
        wanted = [wanted] if isinstance(wanted, str) else wanted
        wanted = {_norm(x) for x in wanted if x}
        picked = [i for i in idxs if _norm(words[i]["word"]) in wanted]
        if not picked:  # heurística: cifras o palabras potentes
            picked = [i for i in idxs if re.search(r"\d", words[i]["word"]) or _norm(words[i]["word"]) in EMPHASIS]
        for i in picked[:2]:
            emphasis_idx.add(i)
            punches[si].append(max(words[i]["start"] - s0, 0.0))
        stat = (scene.get("stat") or "").strip()
        if stat and si > 0:  # la escena 0 lleva la tarjeta de gancho
            stats.append({"text": stat.upper()[:16], "start": s0 + 0.15, "end": s1 - 0.05})
    # historia interactiva: scene["choice"] = {"a", "b", "answer"}; la escena siguiente revela la respuesta
    choices = []
    for si, scene in enumerate(scenes):
        c = scene.get("choice")
        if not c:
            continue
        end = starts[si] + durs[si]
        choices.append({**c, "start": starts[si] + 0.2, "end": end, "pause": float(scene.get("pause") or 0),
                        "reveal_end": end + (min(durs[si + 1], 2.6) if si + 1 < len(durs) else 0)})
    return {"starts": starts, "emphasis": emphasis_idx, "punches": punches, "stats": stats, "choices": choices}


# ── Escenas ────────────────────────────────────────────────────────────────
def _prepare_photo(src: Path, dst: Path, W: int, H: int) -> Path:
    """Lienzo 2x en 9:16. Si la foto es horizontal, se muestra casi entera sobre una copia desenfocada."""
    W2, H2 = W * 2, H * 2
    img = Image.open(src).convert("RGB")
    cover = max(W2 / img.width, H2 / img.height)
    bg = img.resize((int(img.width * cover) + 1, int(img.height * cover) + 1), Image.LANCZOS)
    bg = bg.crop(((bg.width - W2) // 2, (bg.height - H2) // 2, (bg.width - W2) // 2 + W2, (bg.height - H2) // 2 + H2))
    if img.width / img.height <= 0.8:  # ya es vertical: ocupa todo
        canvas = bg
    else:
        canvas = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(40))).enhance(0.55)
        box_h = int(H2 * 0.78)  # la foto ocupa el 78% central de alto (recorta poco los lados)
        s = max(W2 / img.width, box_h / img.height)
        fg = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
        fg = fg.crop(((fg.width - W2) // 2 if fg.width > W2 else 0, 0,
                      ((fg.width - W2) // 2 if fg.width > W2 else 0) + min(fg.width, W2), fg.height))
        canvas.paste(fg, ((W2 - fg.width) // 2, (H2 - fg.height) // 2))
    canvas = ImageEnhance.Color(canvas).enhance(1.12)
    canvas.save(dst, "JPEG", quality=93)
    return dst


def _motion_exprs(motion: str, frames: int, fps: int, punches: list[float]) -> tuple[str, str, str]:
    p = f"min(on/{max(frames - 1, 1)},1)"
    e = f"({p}*{p}*(3-2*{p}))"  # ease in-out
    bump = "+".join(f"gte(on/{fps},{t:.3f})*exp(-(on/{fps}-{t:.3f})*7)" for t in punches) or "0"
    shake = f"(({bump})*18)"
    z = {
        "zoom_in": f"1.0+0.16*{e}", "zoom_out": f"1.16-0.16*{e}", "diag": f"1.08+0.10*{e}",
    }.get(motion, "1.18")
    z = f"({z})+0.10*({bump})"
    cx, cy = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    x = {"pan_lr": f"(iw-iw/zoom)*{e}", "pan_rl": f"(iw-iw/zoom)*(1-{e})", "diag": f"(iw-iw/zoom)*{e}"}.get(motion, cx)
    y = {"pan_up": f"(ih-ih/zoom)*(1-{e})", "pan_down": f"(ih-ih/zoom)*{e}", "diag": f"(ih-ih/zoom)*(1-{e})"}.get(motion, cy)
    x = f"{x}+{shake}*sin(on*2.1)"
    y = f"{y}+{shake}*cos(on*2.7)"
    return z, x, y


def render_scene(visual: dict, dur: float, out: Path, cfg: dict, idx: int = 0,
                 punches: list[float] | None = None, motion: str | None = None) -> Path:
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    grade = "eq=brightness=-0.04:saturation=1.08:contrast=1.05"
    frames = max(int(round(dur * fps)), 2)
    if visual["type"] == "video":
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps},{grade}"
        _run(["-stream_loop", "-1", "-i", str(visual["path"]), "-frames:v", str(frames), "-vf", vf, "-an", *ENC, str(out)])
    elif visual["type"] == "photo":
        canvas = _prepare_photo(Path(visual["path"]), out.with_suffix(".canvas.jpg"), W, H)
        if visual.get("flat"):  # diseño gráfico (outro): solo un zoom suave, sin separar capas
            motion = "zoom_in"
        elif cfg["video"].get("parallax", True):
            try:
                from .parallax import make_layers, render_parallax
                layers = make_layers(canvas, cfg["video"].get("parallax_model", "isnet-general-use"))
                if layers is not None:
                    render_parallax(layers, frames, fps, out, W, H, punches, variant=idx)
                    visual["fx"] = "parallax"
                    return out
            except Exception as exc:  # noqa: BLE001
                print(f"[parallax] escena {idx}: no disponible ({exc}); uso movimiento normal")
        motion = motion or MOTIONS[idx % len(MOTIONS)]
        z, x, y = _motion_exprs(motion, frames, fps, punches or [])
        vf = f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={fps},setsar=1,{grade}"
        _run(["-i", str(canvas), "-vf", vf, "-frames:v", str(frames), "-an", *ENC, str(out)])
    else:
        c0, c1 = random.choice(PALETTE).split(":")
        src = f"gradients=s={W}x{H}:c0={c0}:c1={c1}:speed=0.01:r={fps}:d={frames / fps:.3f}"
        _run(["-f", "lavfi", "-i", src, "-vf", "setsar=1", "-frames:v", str(frames), "-an", *ENC, str(out)])
    return out


# ── Subtítulos y gráficos (ASS) ────────────────────────────────────────────
def _ts(t: float) -> str:
    t = max(t, 0)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _choice_events(choices: list[dict], W: int, H: int) -> list[str]:
    """Tarjetas A/B en una fila arriba (sin tapar al animal), cuenta atrás en la pausa y revelación (verde = correcta)."""
    out = []
    gap, bh, top = 30, 170, int(H * 0.125)
    bw = (W - 60 * 2 - gap) // 2
    lefts = {"a": 60, "b": 60 + bw + gap}
    blue, green, grey = "&H8A3A1E&", "&H3C9E1F&", "&H303030&"  # BGR

    def fit(text: str) -> str:
        """Parte en dos líneas equilibradas y ajusta el tamaño para que quepa en la tarjeta."""
        ws = text.split()
        cuts = [(" ".join(ws[:k]), " ".join(ws[k:])) for k in range(1, len(ws))]
        # "A: HIDE" no se parte: la letra nunca se queda sola en su línea
        cuts = [c for c in cuts if len(c[0]) > 2]
        lines = min(cuts, key=lambda c: max(map(len, c))) if cuts and len(text) > 9 else (text,)
        size = min(72, int((bw - 40) / (0.66 * max(map(len, lines)))))
        return f"{{\\fs{size}}}" + "\\N".join(lines)

    def card(k: str, text: str, t0: float, t1: float, color: str, alpha: str, anim: str) -> None:
        x = lefts[k]
        out.append(f"Dialogue: 1,{_ts(t0)},{_ts(t1)},Box,,0,0,0,,{{\\pos({x},{top})\\1c{color}\\1a{alpha}{anim}\\p1}}"
                   f"m 0 0 l {bw} 0 {bw} {bh} 0 {bh}{{\\p0}}")
        out.append(f"Dialogue: 2,{_ts(t0)},{_ts(t1)},Card,,0,0,0,,{{\\pos({x + bw // 2},{top + bh // 2}){anim}}}{fit(text)}")

    for n, c in enumerate(choices, 1):
        for k in ("a", "b"):
            label = f"{k.upper()}: {c[k].upper()}"
            card(k, label, c["start"], c["end"], blue, "&H18&", "\\fad(150,0)")
            ok = c["answer"].lower() == k
            card(k, ("✓ " if ok else "✗ ") + c[k].upper(), c["end"], c["reveal_end"],
                 green if ok else grey, "&H10&" if ok else "&H50&", "\\fad(0,200)")
        out.append(f"Dialogue: 2,{_ts(c['start'])},{_ts(c['end'])},Card,,0,0,0,,"
                   f"{{\\pos({W // 2},{top - 55})\\fs62\\c&H00E5FF&}}CHOICE {n} OF {len(choices)}")
        if c["pause"] > 0:
            step = c["pause"] / 3
            for j, num in enumerate("321"):
                t = c["end"] - c["pause"] + j * step
                out.append(f"Dialogue: 3,{_ts(t)},{_ts(t + step)},Stat,,0,0,0,,{{\\pos({W // 2},{int(H * 0.50)})"
                           f"\\fscx190\\fscy190\\t(0,200,\\fscx130\\fscy130)}}{num}")
    return out


def build_captions(words: list[dict], total: float, out: Path, cfg: dict,
                   plan: dict | None = None, hook: list[str] | None = None) -> Path:
    v = cfg["video"]
    W, H, n = v["width"], v["height"], v["caption_words"]
    plan = plan or {"emphasis": set(), "stats": []}
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{v['font']},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,5,80,80,0,1
Style: Stat,{v['font']},170,&H0000E5FF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,10,5,5,60,60,0,1
Style: Card,{v['font']},74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,0,5,40,40,0,1
Style: Box,{v['font']},20,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H96000000,0,0,0,0,100,100,0,0,1,5,0,7,0,0,0,1
Style: Hook,{v['font']},104,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,1,9,4,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    clean = lambda w: w.replace("{", "").replace("}", "").upper()  # noqa: E731
    RED, YEL, WHI = "{\\c&H3B3BFF&}", "{\\c&H00E5FF&}", "{\\c&HFFFFFF&}"
    lines = []
    idx = list(range(len(words)))
    # cada escena agrupa sus propias palabras: así no se mezclan dos frases ni se adelanta la respuesta
    starts = plan.get("starts") or [0.0]
    by_scene: dict[int, list[int]] = {}
    for i in idx:
        by_scene.setdefault(sum(words[i]["start"] >= s - 0.01 for s in starts), []).append(i)
    groups = []
    for g in by_scene.values():
        cur: list[int] = []
        for i in g:
            cur.append(i)
            if len(cur) == n or words[i]["word"][-1:] in ".!?":  # nunca mezclar dos frases
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
    for gi, g in enumerate(groups):
        g_end = min(words[g[-1]]["end"] + 0.6, total)
        if gi + 1 < len(groups):
            g_end = min(g_end, words[groups[gi + 1][0]]["start"])
        for wi, k in enumerate(g):
            start = words[k]["start"]
            end = words[g[wi + 1]]["start"] if wi + 1 < len(g) else g_end
            parts = []
            for j in g:
                txt = clean(words[j]["word"])
                if j in plan["emphasis"]:
                    big = "{\\fscx118\\fscy118}" if j == k else ""
                    parts.append(f"{RED}{big}{txt}{{\\fscx100\\fscy100}}{WHI}")
                elif j == k:
                    parts.append(f"{YEL}{txt}{WHI}")
                else:
                    parts.append(txt)
            pop = "{\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
            lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{{\\pos({W // 2},{int(H * 0.62)})}}"
                         f"{pop}{' '.join(parts)}")
    for st in plan["stats"]:  # cifra grande que entra con rebote y sale con fundido
        anim = "{\\fad(0,180)\\fscx20\\fscy20\\t(0,160,\\fscx115\\fscy115)\\t(160,260,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 1,{_ts(st['start'])},{_ts(st['end'])},Stat,,0,0,0,,"
                     f"{{\\pos({W // 2},{int(H * 0.27)})}}{anim}{clean(st['text'])}")
    lines += _choice_events(plan.get("choices", []), W, H)
    if hook:
        hook = [clean(h) for h in hook if h][:3]
        txt = "\\N".join(f"{YEL}{h}{WHI}" if i == len(hook) - 1 else h for i, h in enumerate(hook))
        anim = "{\\fad(0,250)\\fscx40\\fscy40\\t(0,140,\\fscx108\\fscy108)\\t(140,240,\\fscx100\\fscy100)}"
        lines.append(f"Dialogue: 2,{_ts(0)},{_ts(min(1.9, total))},Hook,,0,0,0,,{{\\pos({W // 2},{int(H * 0.25)})}}{anim}{txt}")
    out.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return out


# ── Efectos de sonido sintetizados (sin licencias) ─────────────────────────
def _make_sfx(workdir: Path) -> dict:
    whoosh, pop = workdir / "sfx_whoosh.wav", workdir / "sfx_pop.wav"
    if not whoosh.exists():
        _run(["-f", "lavfi", "-i", "anoisesrc=d=0.55:c=pink:a=0.9:r=44100",
              "-af", "highpass=f=250,lowpass=f=4500,afade=t=in:st=0:d=0.22:curve=exp,"
                     "afade=t=out:st=0.22:d=0.33:curve=exp,volume=0.55", str(whoosh)])
        _run(["-f", "lavfi", "-i", "sine=f=880:d=0.12:r=44100", "-f", "lavfi", "-i", "sine=f=1320:d=0.12:r=44100",
              "-filter_complex", "[0][1]amix=inputs=2,afade=t=out:st=0.01:d=0.11:curve=exp,volume=0.5", str(pop)])
    tick, ding = workdir / "sfx_tick.wav", workdir / "sfx_ding.wav"
    _run(["-f", "lavfi", "-i", "sine=f=1000:d=0.07:r=44100", "-af", "afade=t=out:st=0.01:d=0.06,volume=1.2", str(tick)])
    _run(["-f", "lavfi", "-i", "sine=f=1047:d=0.6:r=44100", "-f", "lavfi", "-i", "sine=f=1568:d=0.6:r=44100",
          "-filter_complex", "[0][1]amix=inputs=2,afade=t=out:st=0.05:d=0.55:curve=exp,volume=1.3", str(ding)])
    return {"whoosh": whoosh, "pop": pop, "tick": tick, "ding": ding}


def _sfx_track(events: list[tuple[float, Path]], total: float, out: Path) -> Path | None:
    if not events:
        return None
    inputs, chains = [], []
    for i, (t, f) in enumerate(events):
        inputs += ["-i", str(f.resolve())]
        ms = max(int(t * 1000), 0)
        chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={ms}:all=1[s{i}]")
    mix = "".join(f"[s{i}]" for i in range(len(events)))
    filt = ";".join(chains) + f";{mix}amix=inputs={len(events)}:normalize=0:duration=longest,apad[a]"
    _run([*inputs, "-filter_complex", filt, "-map", "[a]", "-t", f"{total:.3f}", str(out.resolve())])
    return out


# ── Montaje final ──────────────────────────────────────────────────────────
def assemble(scene_clips: list[Path], voice: Path, words: list[dict], durs: list[float],
             workdir: Path, out: Path, cfg: dict, plan: dict | None = None,
             hook: list[str] | None = None, seed: str = "") -> Path:
    """scene_clips[i] debe durar durs[i] + TRANS_DUR (salvo el último) para que las transiciones no desincronicen."""
    fps, total = cfg["video"]["fps"], sum(durs)
    rnd = random.Random(seed)
    plan = plan or plan_effects([{} for _ in durs], words, durs)

    # 1) escenas encadenadas con transiciones
    inputs, chain, starts = [], "", plan["starts"]
    for p in scene_clips:
        inputs += ["-i", str(p.resolve())]
    if len(scene_clips) == 1:
        chain = "[0:v]null[vx]"
    else:
        prev = "[0:v]"
        for k in range(1, len(scene_clips)):
            tr = rnd.choice(TRANSITIONS)
            label = f"[x{k}]" if k < len(scene_clips) - 1 else "[vx]"
            chain += f"{prev}[{k}:v]xfade=transition={tr}:duration={TRANS_DUR}:offset={starts[k]:.3f}{label};"
            prev = label
        chain = chain.rstrip(";")
    _run([*inputs, "-filter_complex", chain, "-map", "[vx]", "-r", str(fps), *ENC, "scenes.mp4"], cwd=workdir)

    # 2) subtítulos, cifras, gancho y efectos de sonido
    build_captions(words, total, workdir / "captions.ass", cfg, plan, hook)
    sfx = _make_sfx(workdir)
    events = [(max(s - 0.12, 0), sfx["whoosh"]) for s in starts[1:]] + [(st["start"], sfx["pop"]) for st in plan["stats"]]
    for c in plan.get("choices", []):
        events += [(c["end"] - c["pause"] + j * c["pause"] / 3, sfx["tick"]) for j in range(3) if c["pause"]]
        events.append((c["end"], sfx["ding"]))
    if hook:
        events.append((0.0, sfx["pop"]))
    events += plan.get("extra_sfx", [])
    sfx_track = _sfx_track(events, total, workdir / "sfx.wav")

    music_files = [p for p in Path("music").glob("*") if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".ogg"}]
    ins = ["-i", "scenes.mp4", "-i", str(voice.resolve())]
    mix = ["[1:a]"]
    if sfx_track:
        ins += ["-i", str(sfx_track.resolve())]
        mix.append(f"[{len(ins) // 2 - 1}:a]")
    afilter = ""
    if music_files:
        ins += ["-stream_loop", "-1", "-i", str(rnd.choice(music_files).resolve())]
        mi = len([x for x in ins if x == "-i"]) - 1
        vol = cfg["video"]["music_volume"]
        afilter = f"[{mi}:a]volume={vol},afade=t=out:st={max(total - 1.5, 0):.2f}:d=1.5[m];"
        mix.append("[m]")
    song = plan.get("outro_music")
    if song:  # el golpe de la canción cae al terminar la voz; nunca empieza antes que la escena de outro
        begin = max(song["voice_end"] + 0.1 - song["drop"], song["scene_start"])
        skip = max(song["drop"] - (song["voice_end"] + 0.1 - begin), 0)
        ins += ["-i", str(Path(song["path"]).resolve())]
        afilter += (f"[{ins.count('-i') - 1}:a]atrim=start={skip:.3f},asetpts=PTS-STARTPTS,volume={song['volume']},"
                    f"afade=t=in:d=0.2,afade=t=out:st={max(total - begin - 0.8, 0):.3f}:d=0.8,"
                    f"adelay={int(begin * 1000)}:all=1[om];")
        mix.append("[om]")
    afilter += f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.89:level=false[a]"
    bar = f"drawbox=x=0:y=0:w='iw*t/{total:.3f}':h=12:color=0xFFE500@0.95:t=fill"
    filt = f"[0:v]ass=captions.ass,{bar},format=yuv420p[v];{afilter}"
    _run([*ins, "-filter_complex", filt, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
          *ENC, "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out.resolve())],
         cwd=workdir)
    print(f"[edit] vídeo final: {out} ({total:.1f}s, {len(scene_clips)} escenas, {len(plan['stats'])} cifras)")
    return out
