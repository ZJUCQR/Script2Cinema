"""Procedural 48 kHz stereo soundtrack generator (1,600 samples per frame at 30 fps)."""

from pathlib import Path
import sys
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import AUDIO_FILE, ensure_dirs

RATE = 48000


def score():
    rng = np.random.default_rng(401)
    t = np.arange(34 * RATE) / RATE
    mix = np.zeros((len(t), 2))
    tau = 2 * np.pi

    def band(n, low, high):
        freq = np.fft.rfftfreq(n, 1 / RATE)
        mask = (1 - np.exp(-((freq / low) ** 4))) * np.exp(-((freq / high) ** 4))
        a = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * mask, n)
        return a / max(1e-9, a.std())

    def span(f, seconds):
        i = (f - 1) * 1600
        n = min(len(t) - i, round(seconds * RATE))
        return mix[i : i + n], t[:n]

    def air(f, seconds, low, high, level, attack, pan=0):
        out, u = span(f, seconds)
        env = np.interp(u, [0, seconds * attack, seconds], [0, 1, 0]) ** 2
        center = band(len(u), low, high)
        for j in (0, 1):
            out[:, j] += (
                level
                * env
                * (center * 0.65 + band(len(u), low, high) * 0.55)
                * np.sqrt(1 + (2 * j - 1) * pan)
            )

    def brass(f, seconds, root, level, attack):
        out, u = span(f, seconds)
        env = (
            np.minimum(1, u / attack)
            * np.clip((seconds - u) / (0.44 * seconds), 0, 1) ** 1.55
        )
        # Slow beating reeds, parallel fifths, and a shared low fundamental.
        for j in (0, 1):
            signal = np.zeros_like(u)
            for ratio, gain in [
                (1, 1),
                (1.5, 0.58),
                (2, 0.55),
                (3, 0.25),
                (4.01, 0.14),
            ]:
                phase = (
                    tau
                    * root
                    * ratio
                    * (
                        u
                        + 0.00042 * np.sin(tau * 0.53 * u + j)
                        + 0.002 * (1 - np.exp(-16 * u))
                    )
                )
                signal += gain * (
                    np.sin(phase) + 0.32 * np.sin(phase * 2) + 0.14 * np.sin(phase * 5)
                )
            out[:, j] += level * env * np.tanh(signal * 1.2)

    def cue(frame, length, hz, amount, pan=0, drop=0, noise_amt=0, reverse=False):
        i = (frame - 1) * 1600
        n = min(len(t) - i, int(length * RATE))
        u = t[:n]
        phase = 2 * np.pi * (hz * u + drop * (1 - np.exp(-u * 16)) / 16)
        signal = (
            np.sin(phase) + 0.26 * np.sin(phase * 2.003) + 0.1 * np.sin(phase * 3.01)
        )
        signal += rng.standard_normal(n) * noise_amt
        signal *= amount * np.exp(-6 * u / length) * np.minimum(1, u * 500)
        if reverse:
            signal = signal[::-1]
        mix[i : i + n] += signal[:, None] * np.sqrt([1 - pan, 1 + pan])

    for f in (1, 70, 91, 271, 444, 532, 649, 735, 784, 829, 871, 915, 985):
        weight = 1.15 if f in (70, 532, 735, 985) else 0.55
        cue(f, 2.7, 36.71, weight * 0.81, drop=123, noise_amt=0.006)
        cue(f, 0.42, 73.42, weight * 0.32, drop=432, noise_amt=0.18)

    # Pitched water transients with a rising bubble resonance.
    for f in (5, 13, 21, 30, 46, 58, 66, 70):
        out, u = span(f, 0.38)
        pan = rng.uniform(-0.75, 0.75) if f != 70 else 0
        amp = 0.29 if f == 70 else 0.055
        bubble = np.sin(
            tau * (rng.uniform(600, 1180) * u - 36 * (1 - np.exp(-15 * u)))
        )
        out += (amp * bubble * np.exp(-24 * u) * np.minimum(1, u * 1600))[
            :, None
        ] * np.sqrt([1 - pan, 1 + pan])
        air(f, 0.16, 1700, 7900, amp * 0.62, 0.014, pan)
    air(70, 0.67, 280, 4800, 0.18, 0.012)

    for f in range(90, 244, 14):
        cue(f, 1.74, 293.66 * 2 ** ((f - 90) / 84), 0.042, np.sin(f * 0.12), drop=76)
    for f in (
        30,
        52,
        70,
        98,
        123,
        151,
        177,
        207,
        242,
        388,
        412,
        439,
        453,
        469,
        915,
        951,
        985,
    ):
        for j, hz in enumerate((587.33, 880, 1108.73, 1760)):
            cue(f + j, 1.82, hz, 0.068, (-1) ** j * 0.7, drop=8)
    for f in (70, 271, 437, 532, 650, 720, 915, 985):
        cue(f - 46, 46 / 30, 56, 0.17, drop=890, noise_amt=0.17, reverse=True)
        air(f - 29, 1.19, 100, 2350, 0.099, 0.81)

    # Continuous Shepard-style octave hand-off through the pullback.
    out, u = span(271, 8.7)
    for octave in range(-4, 7):
        hz = 55 * 2 ** (octave + u / 1.96)
        envelope = (
            np.exp(-0.64 * np.log2(hz / 520) ** 2) * np.sin(np.pi * u / 8.7) ** 0.55
        )
        out += (0.059 * envelope * np.sin(tau * hz * 1.96 / np.log(2)))[:, None]
    for f in range(302, 513, 17):
        cue(f, 0.23, 1174, 0.045, np.sin(f), drop=260)
        cue(f + 2, 0.15, 1760, 0.032, -np.sin(f))
    for f in (437, 441, 444, 445, 446, 448, 453, 462):
        cue(f, 0.089, 147, 0.22, drop=390, noise_amt=0.32)
        air(f, 0.064, 950, 6200, 0.15, 0.06, rng.uniform(-0.7, 0.7))
    air(520, 0.86, 160, 3500, 0.21, 0.46, -0.56)
    air(529, 0.71, 440, 8400, 0.21, 0.17, 0.59)

    for f in (546, 588, 632, 678):
        brass(f, 3.8, 55 if f != 632 else 49, 0.19, 0.82)
        air(f, 1.8, 150, 670, 0.1, 0.32, rng.uniform(-0.9, 0.9))
    air(648, 2.2, 32, 135, 0.28, 0.022)

    # Shared crystalline glass timbre across window breakthrough and EMP eruption.
    for f in (532, 735):
        for _ in range(84):
            cue(
                f + int(rng.exponential(5)),
                rng.uniform(0.18, 1.6),
                rng.uniform(1700, 5400),
                rng.uniform(0.009, 0.035),
                rng.uniform(-1, 1),
                drop=rng.uniform(10, 175),
            )
    brass(735, 6.27, 36.71, 0.48, 0.073)
    cue(735, 5.2, 32.7, 0.76, drop=42)
    air(735, 2.15, 50, 690, 0.24, 0.014)
    for i, h in enumerate([146.83, 220, 293.66, 349.23, 440, 659.25, 880]):
        brass(735 + 5 * i, 6.1, h, 0.082, 0.8 + i * 0.21)
        cue(904 + i * 6, 4.8, h * 2, 0.055, np.sin(i))
    brass(985, 1.2, 55, 0.36, 0.022)

    for f in list(range(545, 717, 10)) + list(range(735, 907, 8)):
        cue(f, 0.71, 55, 0.26, drop=42)
        cue(f + 3, 0.13, 340, 0.051, pan=rng.uniform(-0.9, 0.9), noise_amt=1)
    for i in range(2):
        rain = band(len(t), 800, 10000)
        mix[:, i] += rain * np.interp(
            t,
            [0, 3, 9, 17, 19, 24, 26, 31],
            [0.025, 0.002, 0.001, 0.009, 0.027, 0.023, 0.014, 0],
        )
    for delay, amount in ((0.073, 0.14), (0.118, 0.12), (0.247, 0.08), (0.387, 0.056)):
        k = int(delay * RATE)
        mix[k:] += mix[:-k, ::-1] * amount

    # Dead-silence beat starts on frame 720 and releases on frame 735.
    gate = np.interp(
        np.arange(len(t)),
        [
            0,
            180,
            718 * 1600,
            719 * 1600,
            734 * 1600 - 1,
            734 * 1600,
            len(t) - 20400,
            len(t) - 1,
        ],
        [0, 1, 1, 0, 0, 1, 1, 0],
    )
    mix = np.tanh(mix * 0.96) * gate[:, None]
    return np.rint(mix * (0.85 * 32767 / np.abs(mix).max())).astype("<i2")


def main():
    ensure_dirs(AUDIO_FILE.parent)
    with wave.open(str(AUDIO_FILE), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", ""))
        w.writeframes(score().tobytes())
    print(f"Wrote stereo soundtrack to {AUDIO_FILE}")


if __name__ == "__main__":
    main()
