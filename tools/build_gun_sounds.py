"""Makes the guns' sounds from scratch (noise and sine waves). Needs ffmpeg.

Run: uv run --with numpy python3 tools/build_gun_sounds.py
"""
import json
import subprocess
from pathlib import Path

import numpy as np

PACK = Path(__file__).resolve().parent.parent / "resourcepack/assets/mobnet"
OUT = PACK / "sounds/gun"
SR = 44100
rng = np.random.default_rng(26)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def noise(sec, low, high):
    """Noise between two pitches (Hz)."""
    n = int(SR * sec)
    spec = np.fft.rfft(rng.normal(size=n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    x = np.fft.irfft(spec, n)
    return x / np.abs(x).max()


def shot(sec, crack, body, thump, decay, tail):
    x = t(sec)
    s = 1.0 * noise(sec, 1500, crack) * np.exp(-x * 90)
    s += 0.9 * noise(sec, 150, body) * np.exp(-x * decay)
    s += 0.9 * np.sin(2 * np.pi * (thump * x + 60 * (1 - np.exp(-x * 40)) / 40)) * np.exp(-x * decay * .7)
    s += tail * noise(sec, 80, 900) * np.exp(-x * 7) * np.minimum(x * 30, 1)
    return np.tanh(2.2 * s)


def clicks(sec, *hits):
    """Mechanical clicks: (time, pitch, loudness)."""
    x = t(sec)
    s = np.zeros_like(x)
    for at, pitch, loud in hits:
        y = np.maximum(x - at, 0)
        on = x >= at
        s += on * loud * (noise(sec, pitch * .6, pitch * 3) * np.exp(-y * 140) + .4 * np.sin(2 * np.pi * pitch * y) * np.exp(-y * 90))
    return np.tanh(1.5 * s)


SOUNDS = {
    "pistol": shot(.55, 9000, 2600, 120, 26, .16),
    "smg": shot(.4, 10000, 3000, 140, 34, .12),
    "rifle": shot(.8, 9000, 2200, 95, 20, .24),
    "shotgun": shot(1.0, 7000, 1500, 62, 13, .34),
    "marksman": shot(1.3, 8000, 1800, 70, 14, .42),
    "lmg": shot(.75, 8000, 1900, 80, 19, .24),
    "suppressed": .6 * noise(.3, 300, 1700) * np.exp(-t(.3) * 32) + .3 * clicks(.3, (.03, 1800, .8)),
    "empty": clicks(.12, (.005, 2600, 1)),
    "click": clicks(.2, (.005, 1500, 1), (.07, 2300, .8)),
    "reload_out": clicks(.45, (.01, 1300, .8), (.12, 700, 1), (.3, 950, .5)),
    "reload_in": clicks(.6, (.01, 800, 1), (.09, 1500, .8), (.34, 1900, .9), (.45, 1200, 1)),
    "snow": .8 * noise(.35, 90, 900) * np.exp(-t(.35) * 22) + .7 * np.sin(2 * np.pi * (260 * t(.35) - 260 * t(.35) ** 2)) * np.exp(-t(.35) * 26),
}

OUT.mkdir(parents=True, exist_ok=True)
index = {}
for name, s in SOUNDS.items():
    s = s * .9 / np.abs(s).max()
    fade = min(len(s), 1500)
    s[-fade:] *= np.linspace(1, 0, fade)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "3", "-bitexact", str(OUT / f"{name}.ogg")],
                   input=(s * 32767).astype("<i2").tobytes(), check=True)
    index[f"gun.{name}"] = {"sounds": [f"mobnet:gun/{name}"]}
(PACK / "sounds.json").write_text(json.dumps(index, indent=2) + "\n")
print(f"wrote {len(index)} sounds")
