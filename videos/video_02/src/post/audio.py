"""Dry acoustic events into a deterministic two-channel stone-room impulse."""

import wave
import numpy as np
from src.config import RATE, WAV, GATE, COUNT, FPS

TAU = 2 * np.pi


def score():
    rng = np.random.default_rng(2208)
    time = np.arange(COUNT * RATE // FPS) / RATE
    dry = np.zeros((len(time), 2))

    def send(start, signal, pan):
        i = round(start * RATE)
        stop = min(i + len(signal), GATE[0] if i < GATE[0] else len(time))
        out = dry[i:stop]
        out += signal[: len(out), None] * np.sqrt([1 - pan, 1 + pan])

    def band(n, lo, hi):
        f = np.fft.rfftfreq(n, 1 / RATE)
        env = (1 - np.exp(-((f / lo) ** 4))) * np.exp(-((f / hi) ** 4))
        noise = np.fft.irfft(env * np.fft.rfft(rng.standard_normal(n)), n)
        return noise / noise.std()

    def air(start, length, lo, hi, gain, pan):
        u = time[: round(length * RATE)]
        send(
            start, gain * band(len(u), lo, hi) * np.sin(np.pi * u / length) ** 1.5, pan
        )

    def strings(start, length, hz, gain, pan):
        u = time[: round(length * RATE)]
        for detune in (-0.0015, 0.0015):
            phase = TAU * hz * (1 + detune) * u + 0.12 * np.sin(
                TAU * 4.8 * u + rng.uniform(0, 6)
            )
            body = sum(
                a * np.sin(k * phase)
                for k, a in enumerate((1, 0.48, 0.31, 0.13, 0.08, 0.041), 1)
            )
            send(
                start,
                body * gain * np.sin(np.pi * u / length) ** 1.4,
                pan + detune * 116,
            )

    def felt(start, hz, level, pan):
        u = time[: RATE * 6]
        tone = 0
        for k, a in enumerate((1, 0.53, 0.24, 0.14, 0.06, 0.028), 1):
            phase = TAU * hz * u * k * np.sqrt(1 + 0.00024 * k * k)
            tone += (
                a
                * (np.sin(phase) + 0.6 * np.sin(phase * 1.0009))
                * np.exp(-(0.85 + 0.26 * k) * u)
            )
        tone += 0.18 * band(len(u), 200, 1250) * np.exp(-65 * u)
        send(start, level * tone * (1 - np.exp(-210 * u)), pan)

    for side in (-1, 1):
        for at, length in [(0, 23), (23.8, 12.2)]:
            air(at, length, 68, 391, 0.009, side * 0.82)
            air(at, length, 330, 2350, 0.002, side * 0.76)
    strings(0, 10, 65.406, 0.029, -0.21)
    strings(2, 10, 98, 0.019, 0.25)
    u = time[: RATE // 2]
    plip = np.sin(TAU * (1160 * u - 15 * (1 - np.exp(-42 * u)))) + 0.31 * np.sin(
        TAU * 1632 * u
    )
    send(
        7.8,
        0.34
        * (plip + 0.33 * band(len(u), 1300, 6100) * np.exp(-75 * u))
        * np.exp(-31 * u)
        * (1 - np.exp(-2300 * u)),
        0,
    )
    for start, duration, gain in [(9, 13.6, 0.046), (24.5, 7.5, 0.022)]:
        air(start, duration, 29, 71, gain, 0)
        for i in range(12):
            at = start + duration * i / 16
            pan = (-1) ** i * 0.69
            air(at, duration / 4, 110, 405, gain * 0.19, pan)
            air(at + 0.1, 1.15, 490, 2810, gain * 0.078, pan)
            for _ in range(6):
                send(
                    at + rng.uniform(0, 1),
                    gain
                    * 0.15
                    * np.sin(TAU * u * rng.uniform(410, 1030))
                    * np.exp(-44 * u)
                    * np.minimum(1, 480 * u),
                    pan,
                )
    for i, note in enumerate(
        [130.81, 196, 293.66, 164.81, 246.94, 329.63, 174.61, 261.63, 392, 293.66]
    ):
        felt(9.26 + i * 1.32, note, 0.062, (-1) ** i * 0.31)
    for j, note in enumerate((65.406, 98, 146.83, 196, 220, 246.94)):
        start = 11 + j * 1.58
        strings(start, (22.3 - start) * 2, note, 0.026 - j * 0.002, (-1) ** j * 0.43)

    # Paired, slightly split modes of a cast shell; faster damping in the crown.
    u = time[: 12 * RATE]
    for i, hz in enumerate(
        (130.813, 196, 293.665, 493.88, 617.4, 852.8, 1125.3, 1691.4, 2331.8)
    ):
        for side in (-1, 1):
            tone = np.sin(TAU * (hz + side * (0.24 + i * 0.085)) * u)
            send(
                23.8,
                0.108
                * tone
                * np.exp(-(0.37 + 0.082 * i * i) * u)
                * (1 - np.exp(-360 * u))
                / (1 + i * 0.37),
                side * 0.47,
            )
    for i, hz in enumerate((130.813, 196, 246.94, 293.665, 329.63, 392)):
        felt(26.5 + i * 1.12, hz, 0.046 - i * 0.004, (-1) ** i * 0.3)
    strings(26.5, 9.5, 65.406, 0.022, -0.31)
    strings(27.7, 8.3, 98, 0.014, 0.31)

    # Independent causal tails: the bell must never excite the room before 23.8.
    mix = dry.copy()
    u = time[: RATE * 4]
    for channel in range(2):
        ir = (
            band(len(u), 65, 4200) * np.exp(-2.22 * u) * np.clip((u - 0.036) * 16, 0, 1)
        )
        ir *= 0.32 / np.linalg.norm(ir)
        for ms, level in [(42, 0.18), (79, 0.13), (113, 0.115), (184, 0.082)]:
            ir[round((ms + channel * 5) * 0.001 * RATE)] += level
        n = 1 << (len(time) + len(ir) - 1).bit_length()
        kernel = np.fft.rfft(ir, n)
        for span in (slice(0, GATE[0]), slice(GATE[1], None)):
            mono = dry[span].mean(1)
            wet = np.fft.irfft(np.fft.rfft(mono, n) * kernel, n)
            mix[span, channel] += wet[: len(mono)]
    mix = np.tanh(mix * 1.46)
    mix *= np.interp(
        time, [0, 0.25, 22.92, 23, 23.8, 34.25, time[-1]], [0, 1, 1, 0, 1, 1, 0]
    )[:, None]
    mix[slice(*GATE)] = 0
    return np.rint(mix * (0.85 * 32767 / np.max(np.abs(mix)))).astype("<i2")


if __name__ == "__main__":
    WAV.parent.mkdir(parents=True, exist_ok=True)
    samples = score()
    with wave.open(str(WAV), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", ""))
        w.writeframes(samples.tobytes())
