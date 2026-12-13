"""Deterministic stereo audio synthesis for Tidal Horizon (48 kHz, zero external samples)."""

from pathlib import Path
import sys
import wave
import numpy as np

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import AUDIO_FILE, OUTPUT_DIR, ensure_dirs
from src.core.timeline import PULSE

RATE = 48000
TAU = 2 * np.pi


def score(rate=RATE):
    t = np.arange(36 * rate) / rate
    rng = np.random.default_rng(19)
    mix = np.zeros((t.size, 2))

    def add(signal, pan=0):
        mix[:, 0] += signal * np.sqrt(1 - pan)
        mix[:, 1] += signal * np.sqrt(1 + pan)

    def env(*keys):
        return np.interp(t, *zip(*keys))

    def band(lo, hi):
        freq = np.fft.rfftfreq(t.size, 1 / rate)
        mask = (freq >= lo) & (freq < hi)
        spectrum = np.zeros(freq.size, complex)
        spectrum[mask] = rng.normal(size=mask.sum()) + 1j * rng.normal(size=mask.sum())
        a = np.fft.irfft(spectrum)
        return a / a.std()

    def note(start, length, freq, level, decay, pan=0, attack=0.002):
        i = round(start * rate)
        j = min(len(t), i + round(length * rate))
        x = np.arange(j - i) / rate
        v = (
            level
            * np.sin(TAU * freq * x)
            * np.exp(-decay * x)
            * np.minimum(1, x / attack)
            * np.minimum(1, (length - x) * 24)
        )
        mix[i:j] += v[:, None] * np.sqrt([1 - pan, 1 + pan])

    # Body conduction, two valve transients per integrated cardiac cycle.
    bpm = env(*PULSE)
    phase = (np.cumsum(bpm) - bpm) / (60 * rate)
    stress = (bpm - 84) / 94
    for delay, level, hz in [(0, 0.49, 50), (0.275, 0.29, 69)]:
        x = ((phase - delay) % 1) * 60 / bpm
        add(
            level
            * (0.7 + 0.5 * stress)
            * np.sin(TAU * (hz * x + 0.68 * (1 - np.exp(-56 * x))))
            * np.exp(-23 * x)
            * np.minimum(1, x * 400)
        )
    breath = phase / 4
    inhale = np.maximum(0, np.sin(TAU * breath)) ** 1.6
    exhale = np.maximum(0, -np.sin(TAU * breath)) ** 1.2
    add((0.55 + stress) * (0.066 * band(350, 1110) * inhale + 0.09 * band(152, 565) * exhale), -0.11)
    for side in (-1, 1):
        add(0.017 * band(1000, 2050) * (inhale + exhale), side * 0.66)

    tide = env((0, 0.08), (5, 0.23), (11, 0.48), (13.6, 0.86), (16, 0.58), (23, 1.13), (26, 1.53))
    add(tide * (0.21 * band(28, 70) + 0.082 * np.sin(TAU * 32.7 * t + 0.82 * np.sin(t))))
    for side in (-1, 1):
        add(tide * (0.067 * band(90, 370) + 0.027 * band(470, 2200)), side * 0.79)

    # Plant at the trough of each 14 or 18 rad/s camera stride.
    for start, end, speed in [(0, 10, 14), (10, 11.78, 18), (14.78, 23.65, 18)]:
        x = ((t * speed - 1.5 * np.pi) % TAU) / speed
        pan = 0.47 * np.cos((t - x) * speed / 2 - 0.75 * np.pi)
        gain = env((0, 0.3), (2, 0.72), (10, 0.87), (15, 1), (23, 1.48)) * (
            (t >= start) & (t < end)
        )
        splash = 0.155 * band(680, 5200) * np.exp(-19 * x) + 0.117 * band(127, 615) * np.exp(
            -11 * x
        )
        add(splash * np.minimum(1, x * 150) * gain, pan)

    for start, freq in [(12.05, 1130), (12.19, 1695), (12.46, 2260)]:
        note(start, 1.1, freq, 0.23, 6, -0.21)
        note(start, 0.42, 2.65 * freq, 0.084, 15, 0.2)
    add(band(220, 890) * env((23.86, 0), (24.02, 0.11), (24.46, 0.17), (24.54, 0)))
    for f in (42, 78, 144, 386, 781):
        note(24.54, 1.23, f, 0.37, 4 + f * 0.032)
    add(0.48 * band(100, 2400) * env((24.52, 0), (24.54, 1), (24.59, 0.09), (24.85, 0)))

    mix *= env((25.94, 1), (26, 0))[:, None]

    # Flue ranks and brighter brass partials swell through the ascent.
    lift = env(
        (26.4, 0),
        (26.43, 1.46),
        (26.68, 1),
        (29, 0.87),
        (31.96, 0.69),
        (32.88, 0.12),
        (33.52, 0),
    )
    add(lift * (0.41 * band(29, 98) + 0.28 * np.sin(TAU * 44 * t + 3 * np.sin(13 * t))))
    for side in (-1, 1):
        add(
            lift
            * (
                0.19 * band(108, 614)
                + 0.092 * band(720, 4600)
                + 0.028 * band(4600, 9100)
            ),
            side * 0.81,
        )
    organ = env(
        (0, 0),
        (5, 0.06),
        (13, 0.21),
        (19, 0.16),
        (25.98, 0.35),
        (26, 0),
        (26.4, 0),
        (26.7, 0.76),
        (31.92, 1.18),
        (33.4, 0.48),
        (35, 0.102),
        (36, 0),
    )
    brass = env((26.4, 0), (27.6, 0.43), (29.7, 0.31), (32.25, 1), (33.5, 0))
    for i, f in enumerate((36.708, 73.416, 110, 146.832, 220, 329.628, 349.228, 523.25)):
        side = (-1) ** i * 0.54
        amp = 0.34 / (1 + i * 0.26)
        phi = TAU * f * t + 0.022 * np.sin(TAU * 4.4 * t + i)
        rank = (
            np.sin(phi)
            + 0.32 * np.sin(phi * 2)
            + 0.15 * np.sin(phi * 3)
            + 0.083 * np.sin(phi * 4)
        )
        add(amp * organ * rank, side)
        add(0.51 * amp * organ * np.sin(phi * 1.002 + i), -side)
        if i in (2, 3, 4, 6):
            add(
                0.165 * brass * sum(np.sin(k * phi + 0.07 * k * np.sin(31 * t)) / k for k in range(1, 10)),
                side,
            )

    # Dry 1.25s escapement tick followed by asymmetric metallic reflections.
    for stamp in np.arange(0, 36, 1.25):
        for f, g, d in [(783, 0.34, 17), (1544, 0.49, 33), (3290, 0.24, 61), (4521, 0.13, 79)]:
            note(stamp, 0.76, f, g, d, attack=0.00035)
            for lag, pan in [(0.043, -0.64), (0.082, 0.7)]:
                note(stamp + lag, 0.9, f * 0.998, g * 0.16, d * 0.48, pan)
        if stamp == 35:
            note(stamp, 1, 659.25, 0.16, 3)

    mix *= env((25.94, 1), (26, 0), (26.4, 0), (26.414, 1), (35.84, 1), (36, 0))[:, None]
    mix = np.tanh(mix * 0.84)
    return mix * (0.85 / np.abs(mix).max())


def write(path=AUDIO_FILE):
    ensure_dirs(OUTPUT_DIR)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = score()
    pcm = np.rint(audio * 32767).astype("<i2")
    assert np.isfinite(audio).all() and not pcm[26 * RATE : int(26.4 * RATE)].any()
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, len(pcm), "NONE", "not compressed"))
        w.writeframes(pcm.tobytes())
    print("Stereo peak", np.abs(pcm).max() / 32767, "rms", np.mean(audio**2, axis=0) ** 0.5)


if __name__ == "__main__":
    write()
