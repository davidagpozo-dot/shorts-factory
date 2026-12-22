"""Compone la sintonía original del outro (sin muestras de terceros). Uso: python3 branding/make_outro_music.py"""
import subprocess
import wave
from pathlib import Path

import numpy as np

SR, BPM = 44100, 120
BEAT = 60 / BPM
N = int(SR * 9)
mix = np.zeros((N, 2))
rng = np.random.default_rng(7)


def hz(midi: float) -> float:
    return 440 * 2 ** ((midi - 69) / 12)


def add(sig: np.ndarray, at: float, gain: float, pan: float = 0.0) -> None:
    i = int(at * SR)
    sig = sig[: max(N - i, 0)]
    mix[i:i + len(sig), 0] += sig * gain * (1 - pan) / 2 ** 0.5
    mix[i:i + len(sig), 1] += sig * gain * (1 + pan) / 2 ** 0.5


def tone(midi: float, dur: float, harmonics: list[float], decay: float, attack: float = 0.004) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * hz(midi) * (k + 1) * t) for k, a in enumerate(harmonics))
    return s * np.exp(-t * decay) * np.minimum(t / attack, 1) * np.minimum((dur - t) / 0.02, 1)


def kick() -> np.ndarray:
    t = np.arange(int(0.22 * SR)) / SR
    return np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 28)))) * np.exp(-t * 16)


def noise(dur: float, decay: float) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    return np.diff(rng.standard_normal(len(t) + 1)) * np.exp(-t * decay)


# Do – Sol – La menor – Fa, y acorde final de Do
CHORDS = [(36, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]
MELODY = [(0, 76), (.5, 79), (1, 84), (1.5, 79), (2, 74), (2.5, 79), (3, 83), (3.5, 79),
          (4, 76), (4.5, 81), (5, 84), (5.5, 81), (6, 77), (6.5, 81), (7, 84), (7.5, 86)]
for rep in range(2):
    for c, (bass, notes) in enumerate(CHORDS):
        t0 = (rep * 8 + c * 2) * BEAT
        for b in (0, .75, 1.5):
            add(tone(bass, .3, [1, .5, .2], 5), t0 + b * BEAT, .30)
        for b in (.5, 1.5):  # contratiempo
            for k, n in enumerate(notes):
                add(tone(n, .22, [1, .35, .15], 9), t0 + b * BEAT, .10, (k - 1) * .4)
        for b in range(2):
            add(kick(), t0 + b * BEAT, .55)
            add(noise(.04, 90), t0 + (b + .5) * BEAT, .07, .3)
        add(noise(.12, 32), t0 + BEAT, .13)
    for b, n in MELODY:
        add(tone(n, .5, [1, 0, .22, 0, .06], 7), (rep * 8 + b) * BEAT, .17, .15)

mix = np.tanh(mix * 1.15)
mix *= 0.8 / np.abs(mix).max()
out = Path(__file__).parent
with wave.open(str(out / "_m.wav"), "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "_m.wav"), "-b:a", "192k",
                str(out / "outro-music.mp3")], check=True)
(out / "_m.wav").unlink()
