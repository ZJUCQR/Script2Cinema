"""Deterministic 48 kHz stereo cinema soundtrack for Event Horizon (zero external samples)."""

from pathlib import Path
import sys
import wave
import numpy as np

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import AUDIO_FILE, OUTPUT_DIR, ensure_dirs

RATE = 48000
TAU = 2.0 * np.pi


def score(rate=RATE):
    t = np.arange(36 * rate) / rate
    rng = np.random.default_rng(2049)
    mix = np.zeros((t.size, 2))

    def add(signal, pan=0.0):
        mix[:, 0] += signal * np.sqrt(1.0 - pan)
        mix[:, 1] += signal * np.sqrt(1.0 + pan)

    def env(*keys):
        return np.interp(t, *zip(*keys))

    def band(lo, hi):
        freq = np.fft.rfftfreq(t.size, 1.0 / rate)
        mask = (freq >= lo) & (freq < hi)
        spec = np.zeros(freq.size, complex)
        spec[mask] = rng.normal(size=mask.sum()) + 1j * rng.normal(size=mask.sum())
        a = np.fft.irfft(spec)
        return a / max(1e-9, a.std())

    def tone(start, length, freq, level, decay, pan=0.0, attack=0.004, bend=0.0):
        i = round(start * rate)
        j = min(len(t), i + round(length * rate))
        if j <= i:
            return
        x = np.arange(j - i) / rate
        ph = TAU * (freq * x + 0.5 * bend * x * x)
        v = (
            level
            * np.sin(ph)
            * np.exp(-decay * x)
            * np.minimum(1.0, x / attack)
            * np.minimum(1.0, (length - x) * 20.0)
        )
        mix[i:j] += v[:, None] * np.sqrt([1.0 - pan, 1.0 + pan])

    # -------------------- ACT I (0..11s): DEEP COSMIC SUB-DRONE & RCS DETACHMENT --------------------
    cosmic = env((0, 0.0), (1.2, 0.52), (5.5, 0.65), (11.0, 0.85), (23.5, 1.35), (23.6, 0.0))
    add(cosmic * (0.28 * np.sin(TAU * 36.71 * t + 0.4 * np.sin(0.6 * t)) + 0.14 * np.sin(TAU * 73.42 * t)))
    add(cosmic * 0.16 * band(28, 72))

    # Shimmering celestial high harmonic shimmer during Act I orbital flyby
    shimmer = env((0, 0.0), (1.8, 0.24), (5.5, 0.30), (10.5, 0.12), (11.2, 0.0))
    for i, hz in enumerate((293.66, 440.0, 587.33, 880.0)):
        add(shimmer * (0.06 / (1 + 0.3 * i)) * np.sin(TAU * hz * t + 0.2 * np.sin(t * (0.7 + i))), (-1) ** i * 0.55)

    # Crisp cold-gas RCS maneuvering bursts & mechanical latch clunk at detachment (5.5..8.4s)
    for f0 in (62, 138, 390, 920):
        tone(5.52, 0.65, f0, 0.24, 5.5 + f0 * 0.015)
    for burst in (5.65, 6.45, 7.35, 8.10):
        b_env = env((burst - 0.02, 0), (burst, 0.24), (burst + 0.35, 0.16), (burst + 0.55, 0))
        add(b_env * band(1400, 7200), 0.45 * np.sin(burst * 3.0))

    # -------------------- ACT II (11..23.6s): TIDAL CRISIS, KLAXON, DEBRIS & SHEPARD SIREN --------------------
    # Roaring plasma turbulence & hull vibration escalating toward Event Horizon
    plasma_roar = env((10.8, 0.0), (11.5, 0.32), (15.5, 0.72), (17.5, 1.05), (21.5, 1.32), (23.55, 1.65), (23.6, 0.0))
    add(plasma_roar * (0.28 * band(32, 110) + 0.16 * np.sin(TAU * 48.0 * t + 2.4 * np.sin(14.0 * t))))
    for side in (-1, 1):
        add(plasma_roar * (0.14 * band(140, 780) + 0.065 * band(950, 4200)), side * 0.76)

    # Metallic structural hull stress groans & sharp rivets popping inside cockpit
    for stamp, hz, pan in [
        (11.6, 118, -0.45),
        (13.1, 94, 0.52),
        (14.7, 132, -0.60),
        (16.1, 86, 0.38),
        (21.8, 104, -0.50),
        (22.7, 82, 0.55),
    ]:
        tone(stamp, 1.15, hz, 0.28, 3.2, pan=pan, attack=0.04, bend=-18.0)
        tone(stamp + 0.06, 0.45, hz * 3.1, 0.10, 9.0, pan=-pan, attack=0.008)

    # Urgent dual-tone cockpit master caution klaxon (speeds up as tidal shear climbs!)
    klaxon_times = [11.8, 12.7, 13.6, 14.4, 15.1, 15.75, 16.35, 16.9, 21.6, 22.05, 22.45, 22.8, 23.1, 23.35]
    for kt in klaxon_times:
        tone(kt, 0.16, 880.0, 0.15, 4.0, pan=-0.18, attack=0.003)
        tone(kt + 0.14, 0.16, 1174.66, 0.13, 4.5, pan=0.18, attack=0.003)

    # Stereo-panning hypersonic debris whooshes whipping past windshield!
    whoosh_noise = band(180, 3400)
    for wt, side_dir in [(12.3, 1), (13.85, -1), (15.15, 1), (16.45, -1), (18.9, 1), (20.4, -1), (22.3, 1)]:
        dt_w = t - wt
        w_env = np.exp(-((dt_w / 0.19) ** 2)) * 0.42
        pan_w = np.clip(side_dir * dt_w * 3.8, -0.92, 0.92)
        mix[:, 0] += whoosh_noise * w_env * np.sqrt(1.0 - pan_w)
        mix[:, 1] += whoosh_noise * w_env * np.sqrt(1.0 + pan_w)

    # Relativistic Shepard gravitational pitch-riser climbing into horizon breach (15.0..23.58s)
    riser_env = env((14.8, 0.0), (16.5, 0.22), (21.5, 0.55), (23.54, 0.92), (23.60, 0.0))
    u_r = np.clip((t - 14.8) / 8.8, 0.0, 1.0)
    for octave in range(-2, 5):
        hz = 73.42 * (2.0 ** (octave + u_r * 2.2))
        bell = np.exp(-0.55 * (np.log2(hz / 420.0) ** 2))
        add(0.11 * riser_env * bell * np.sin(TAU * hz * t * 0.35), 0.35 * np.sin(octave + t))

    # -------------------- EXACT 0.70s VACUUM SILENCE AT EVENT HORIZON CROSSING (23.60..24.30s) --------------------
    mix *= env((23.56, 1.0), (23.60, 0.0))[:, None]

    # -------------------- ACT III (24.30..36.0s): SUB-DROP, CATHEDRAL PIPE ORGAN & COSMIC CHORD --------------------
    # Massive deep gravitational sub-drop bloom at 24.30s!
    tone(24.30, 3.2, 62.0, 0.62, 1.15, attack=0.005, bend=-11.5)
    add(env((24.29, 0.0), (24.32, 0.52), (24.9, 0.18), (26.2, 0.0)) * band(28, 180))

    # Glorious Hans-Zimmer-style cathedral pipe organ swelling in D-major / D5 cosmic harmony!
    organ = env(
        (24.30, 0.0),
        (24.55, 0.68),
        (27.5, 0.92),
        (31.2, 1.22),
        (33.6, 0.78),
        (35.2, 0.22),
        (36.0, 0.0),
    )
    # D1, D2, A2, D3, F#3, A3, D4, E4 (radiant open Dadd9 cathedral voicing)
    ranks = (36.708, 73.416, 110.0, 146.832, 185.0, 220.0, 293.665, 329.628)
    for i, f in enumerate(ranks):
        side = ((-1) ** i) * 0.56
        amp = 0.32 / (1.0 + i * 0.24)
        phi = TAU * f * t + 0.018 * np.sin(TAU * 3.8 * t + i)
        pipe = np.sin(phi) + 0.30 * np.sin(2 * phi) + 0.14 * np.sin(3 * phi) + 0.07 * np.sin(4 * phi)
        add(amp * organ * pipe, side)
        add(0.48 * amp * organ * np.sin(phi * 1.0018 + i), -side)

    # Shimmering crystalline timeline arpeggio pulsing across the 5D Tesseract!
    arp_notes = (587.33, 659.25, 739.99, 880.0, 1174.66, 880.0, 739.99, 659.25)
    for k, stamp in enumerate(np.arange(24.55, 34.4, 0.36)):
        hz = arp_notes[k % len(arp_notes)]
        pan = 0.65 * np.sin(k * 0.9)
        tone(stamp, 1.35, hz, 0.105, 2.6, pan=pan, attack=0.008)
        tone(stamp + 0.05, 1.10, hz * 2.0, 0.032, 4.2, pan=-pan, attack=0.012)

    # Final hard silence gate for exact 23.60..24.30s bit-zero vacuum + smooth outro fade
    gate = env((23.56, 1.0), (23.60, 0.0), (24.30, 0.0), (24.312, 1.0), (35.80, 1.0), (36.0, 0.0))
    mix *= gate[:, None]
    mix = np.tanh(mix * 0.84)
    return mix * (0.85 / np.abs(mix).max())


def write(path=AUDIO_FILE):
    ensure_dirs(OUTPUT_DIR)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = score()
    pcm = np.rint(audio * 32767).astype("<i2")
    assert np.isfinite(audio).all() and not pcm[int(23.6 * RATE) : int(24.3 * RATE)].any()
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, len(pcm), "NONE", "not compressed"))
        w.writeframes(pcm.tobytes())
    print("Stereo peak", np.abs(pcm).max() / 32767, "rms", np.mean(audio**2, axis=0) ** 0.5)


if __name__ == "__main__":
    write()
