"""Efectos de sonido sintetizados (sin muestras de terceros) para las escenas animadas."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 44100
_rng = np.random.default_rng(4)


def _t(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def _low(x: np.ndarray, hz: float) -> np.ndarray:
    """Filtro paso bajo suave por FFT."""
    f = np.fft.rfft(x)
    f *= 1 / (1 + (np.fft.rfftfreq(len(x), 1 / SR) / hz) ** 4)
    return np.fft.irfft(f, len(x))


def _sweep(f0: float, f1: float, d: float) -> np.ndarray:
    t = _t(d)
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t / d)) / SR)


def _env(d: float, a: float, decay: float) -> np.ndarray:
    t = _t(d)
    return np.minimum(t / a, 1) * np.exp(-t * decay) * np.minimum((d - t) / .02, 1)


def make(kind: str) -> np.ndarray:
    if kind == "power":  # se enciende la luz
        d = .9
        return (_sweep(180, 720, d) * .5 + _sweep(360, 1440, d) * .25) * np.sin(np.pi * _t(d) / d) ** 2 * .3
    if kind == "growl":  # tripas
        d = 1.1
        t = _t(d)
        return np.sin(2 * np.pi * (62 * t + 1.6 * np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * t / d) ** 2 * .55
    if kind == "chomp":
        d = .32
        click = _rng.standard_normal(int(d * SR)) * _env(d, .001, 60) * .25
        return click + _sweep(190, 48, d) * _env(d, .002, 13) * .6
    if kind == "gulp":
        d = .55
        return _low(_sweep(130, 420, d) * _env(d, .05, 5) * .8 + _sweep(320, 70, d) * _env(d, .12, 7) * .8, 900)
    if kind == "bubble":
        out = np.zeros(int(.5 * SR))
        for k in range(4):
            b = _sweep(420 + 130 * k, 1100 + 190 * k, .08) * _env(.08, .005, 26) * .32
            i = int(k * .09 * SR)
            out[i:i + len(b)] += b
        return out
    if kind == "heart":
        one = _sweep(82, 44, .2) * _env(.2, .006, 15)
        out = np.zeros(int(.6 * SR))
        out[:len(one)] += one * .85
        out[int(.22 * SR):int(.22 * SR) + len(one)] += one * .6
        return out
    if kind == "pluck":
        d = .22
        return (_sweep(523, 520, d) + .4 * _sweep(1046, 1040, d)) * _env(d, .003, 20) * .26
    if kind == "pop":  # sale un cubo
        d = .16
        return _sweep(210, 640, d) * _env(d, .003, 18) * .7
    if kind == "squirt":
        d = .6
        n = _rng.standard_normal(int(d * SR))
        return (_low(n, 3800) - _low(n, 700)) * _env(d, .03, 4) * (.75 + .25 * np.sin(2 * np.pi * 23 * _t(d))) * .28
    if kind == "freeze":
        d = 1.0
        t, x = _t(d), np.zeros(int(d * SR))
        for k in range(9):
            f = 2100 + 330 * ((k * 5) % 9)
            x += np.where(t > k * .09, np.sin(2 * np.pi * f * t) * np.exp(-np.maximum(t - k * .09, 0) * 13), 0) * .07
        return x
    if kind == "crack":
        d = .5
        n = _rng.standard_normal(int(d * SR))
        hits = sum(np.where(_t(d) > a, np.exp(-np.maximum(_t(d) - a, 0) * 55), 0) for a in (0, .05, .13, .21))
        return (n - _low(n, 1400)) * hits * .16
    if kind == "tick":
        d = .09
        return _sweep(1050, 950, d) * _env(d, .001, 45) * .6
    if kind == "ding":
        d = .7
        return (_sweep(1047, 1046, d) + .6 * _sweep(1568, 1567, d)) * _env(d, .003, 7) * .2
    raise ValueError(kind)


def ambience(d: float) -> np.ndarray:
    """Fondo submarino: rumor grave que respira y algún eco lejano."""
    t = _t(d)
    n = _low(_rng.standard_normal(len(t)), 150)
    n /= np.abs(n).max()
    x = n * (.7 + .3 * np.sin(2 * np.pi * .11 * t)) * .16
    x += .028 * (np.sin(2 * np.pi * 55 * t) + .6 * np.sin(2 * np.pi * 82.6 * t)) * (.6 + .4 * np.sin(2 * np.pi * .07 * t))
    for at in np.arange(3.0, d - 3, 11.0):
        p = _sweep(660, 610, 2.4) * _env(2.4, .02, 2.2) * .035
        i = int(at * SR)
        x[i:i + len(p)] += p[:len(x) - i]
    return x * np.minimum(t / .5, 1) * np.minimum((d - t) / .8, 1)


def quiz_bed(d: float) -> np.ndarray:
    """Base de concurso muy suave: bajo punteado y platillo, a 100 pulsos por minuto."""
    x, step = np.zeros(int(d * SR) + SR), .3
    notes = (110, 0, 110, 131, 0, 110, 147, 131, 98, 0, 98, 123, 0, 98, 131, 123)
    hat = _rng.standard_normal(int(.05 * SR))
    hat = (hat - _low(hat, 5000)) * _env(.05, .001, 90) * .035
    for k in range(int(d / step)):
        i, f = int(k * step * SR), notes[k % len(notes)]
        if f:
            n = (_sweep(f, f * .995, .28) + .35 * _sweep(2 * f, 2 * f * .995, .28)) * _env(.28, .004, 11) * .12
            x[i:i + len(n)] += n
        if k % 2:
            x[i:i + len(hat)] += hat
    t = _t(d)
    return x[:len(t)] * np.minimum(t / .3, 1) * np.minimum((d - t) / .8, 1)


def save(x: np.ndarray, out: Path) -> Path:
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(x, -.98, .98) * 32767).astype("<i2").tobytes())
    return out


def events(anims: list[str | None], starts: list[float], durs: list[float], workdir: Path) -> list[tuple[float, Path]]:
    """Eventos (segundo, wav) de todas las escenas animadas, más el ambiente mientras dura la animación."""
    import importlib
    out, cache = [], {}
    idx = [i for i, a in enumerate(anims) if a]
    if not idx:
        return out
    end = starts[idx[-1]] + durs[idx[-1]]
    first = importlib.import_module(f"factory.anims.{anims[idx[0]].split(':')[0]}")
    bed = quiz_bed if getattr(first, "AMBIENCE", "sea") == "quiz" else ambience
    out.append((starts[idx[0]], save(bed(end - starts[idx[0]]), workdir / "anim_ambience.wav")))
    for i in idx:
        mod, scene = anims[i].split(":")
        fn = getattr(importlib.import_module(f"factory.anims.{mod}"), "sounds", None)
        for at, kind in (fn(scene, durs[i]) if fn else []):
            if kind not in cache:
                cache[kind] = save(make(kind), workdir / f"anim_{kind}.wav")
            out.append((starts[i] + at, cache[kind]))
    return out
