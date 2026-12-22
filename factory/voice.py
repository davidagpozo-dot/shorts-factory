"""Paso 3: voz en off gratis con Microsoft Edge TTS + tiempos de cada palabra para subtítulos."""
from __future__ import annotations

import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts


def audio_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


async def _synth(text: str, out: Path, cfg: dict) -> list[dict]:
    v = cfg["voice"]
    comm = edge_tts.Communicate(text, v["voice"], rate=v["rate"], pitch=v["pitch"], boundary="WordBoundary")
    words = []
    with open(out, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append({"word": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
    return words


def narrate(scenes: list[dict], workdir: Path, cfg: dict) -> tuple[Path, list[dict], list[float]]:
    """Narra con la voz elegida; si el servicio la tiene caída, rehace TODO con la siguiente (una sola voz por vídeo)."""
    voices = [cfg["voice"]["voice"], *cfg["voice"].get("backup_voices", [])]
    for i, voice in enumerate(voices):
        try:
            return _narrate(scenes, workdir, {**cfg, "voice": {**cfg["voice"], "voice": voice}})
        except Exception as exc:  # noqa: BLE001
            print(f"[voice] {voice} no disponible: {str(exc)[:200]}")
            if i == len(voices) - 1:
                raise
    raise RuntimeError("sin voces configuradas")


def _restore_punctuation(words: list[dict], text: str) -> list[dict]:
    """Edge TTS devuelve las palabras sin signos: recupera los del guion para cortar bien los subtítulos."""
    norm = lambda x: "".join(ch for ch in x.lower() if ch.isalnum())  # noqa: E731
    tokens = [t for t in text.split() if norm(t)]
    if [norm(w["word"]) for w in words] != [norm(t) for t in tokens]:
        return words
    return [{**w, "word": t} for w, t in zip(words, tokens)]


def _narrate(scenes: list[dict], workdir: Path, cfg: dict) -> tuple[Path, list[dict], list[float]]:
    """Sintetiza cada escena por separado (así sabemos exactamente cuánto dura cada clip).

    Devuelve: audio completo, lista de palabras con tiempos absolutos, duración por escena.
    """
    workdir.mkdir(parents=True, exist_ok=True)
    gap = 0.12  # pequeña pausa entre escenas para que respire
    parts, pads, all_words, durations, t = [], [], [], [], 0.0
    for i, scene in enumerate(scenes):
        mp3 = workdir / f"vo_{i:02d}.mp3"
        for attempt in range(4):
            try:
                words = _restore_punctuation(asyncio.run(_synth(scene["text"], mp3, cfg)), scene["text"])
                break
            except Exception:  # noqa: BLE001
                if attempt == 3:
                    raise
                time.sleep(5 * 2 ** attempt)  # 5, 10, 20 s: el servicio suele recuperarse
        # "pause": silencio extra tras la frase (cuenta atrás de las decisiones A/B)
        pad = gap + float(scene.get("pause") or 0)
        pads.append(pad)
        d = audio_duration(mp3) + pad
        all_words += [{**w, "start": w["start"] + t, "end": w["end"] + t} for w in words]
        durations.append(d)
        parts.append(mp3)
        t += d
    voice = workdir / "voice.m4a"
    concat_audio(parts, pads, voice)
    print(f"[voice] {t:.1f}s de narración, {len(all_words)} palabras")
    return voice, all_words, durations


def concat_audio(parts: list[Path], gap: float | list[float], out: Path) -> None:
    gaps = gap if isinstance(gap, list) else [gap] * len(parts)
    inputs, filters = [], []
    for i, p in enumerate(parts):
        inputs += ["-i", str(p)]
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur={gaps[i]}[a{i}]")
    filt = ";".join(filters) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + \
        f"concat=n={len(parts)}:v=0:a=1[out]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", filt,
                    "-map", "[out]", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
