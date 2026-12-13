"""Bake deterministic deep-space starfield and luminous MHD relativistic accretion plasma maps."""

from pathlib import Path
import sys
import cv2 as cv
import numpy as np

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import MAPS_DIR, ensure_dirs

cv.setNumThreads(8)


def _sat(x):
    return np.clip(x, 0.0, 1.0)


def _fbm(rng, w, h, nx, ny, octaves=6, fall=0.58):
    ux = np.arange(w, dtype=np.float32) / w
    vy = np.arange(h, dtype=np.float32) / h
    mx = np.empty((h, w), dtype=np.float32)
    my = np.empty((h, w), dtype=np.float32)
    acc = np.zeros((h, w), dtype=np.float32)
    for i in range(octaves):
        cw, ch = min(w, nx << i), min(h, ny << i)
        r = rng.standard_normal((ch, cw), dtype=np.float32)
        mx[:] = (ux * cw)[None, :]
        my[:] = (vy * ch)[:, None]
        acc += (fall**i) * cv.remap(r, mx, my, cv.INTER_CUBIC, borderMode=cv.BORDER_WRAP)
    return acc


def bake():
    ensure_dirs(MAPS_DIR)
    rng = np.random.default_rng(2049)

    # -------------------- 1. DEEP SPACE STARFIELD + SUBTLE MILKY WAY DUST (4096x2048) --------------------
    sw, sh = 4096, 2048
    stars = np.zeros((sh, sw, 3), dtype=np.float32)

    neb = _fbm(rng, sw, sh, 10, 5, 6, 0.62)
    vy = (np.arange(sh, dtype=np.float32) / sh - 0.5)[:, None]
    ux = (np.arange(sw, dtype=np.float32) / sw - 0.5)[None, :]
    band = np.exp(-((vy + 0.16 * np.sin(ux * 6.283)) / 0.13) ** 2)
    dust = _sat(neb * 0.30 + 0.34) * band
    stars[:, :, 0] += dust * 18.0
    stars[:, :, 1] += dust * 14.0
    stars[:, :, 2] += dust * 11.0

    # 30,000 crisp pinpoint stars with realistic O/B/A/F/G/K blackbody temperatures
    n_stars = 30000
    xs = rng.integers(0, sw, size=n_stars)
    ys = rng.integers(0, sh, size=n_stars)
    mag = rng.exponential(0.35, size=n_stars)
    bright = np.clip(mag**1.8 * 175.0, 28.0, 255.0)
    temp = rng.uniform(0.0, 1.0, size=n_stars)
    for x, y, b, tp in zip(xs, ys, bright, temp):
        if tp < 0.28:
            col = (b, b * 0.90, b * 0.78)
        elif tp < 0.74:
            col = (b * 0.95, b * 0.97, b)
        else:
            col = (b * 0.65, b * 0.85, b)
        rad = 1 if b < 190 else 2
        if rad == 1:
            stars[y, x] = np.maximum(stars[y, x], col)
        else:
            cv.circle(stars, (int(x), int(y)), 1, col, -1, cv.LINE_AA)
            if b > 235:
                cv.circle(stars, (int(x), int(y)), 3, (col[0] * 0.22, col[1] * 0.22, col[2] * 0.22), -1, cv.LINE_AA)

    cv.imwrite(
        str(MAPS_DIR / "stars.jpg"),
        np.clip(stars, 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 96],
    )

    # -------------------- 2. LUMINOUS INCANDESCENT KEPLERIAN PLASMA (4096x1024) --------------------
    # Polar texture: U = azimuth [0..1] (seamless wrap), V = radius [0 = inner ISCO, 1 = outer edge]
    # Silky gaseous superheated solar plasma ribbons (NEVER dry dark woodgrain or flat white clip!)
    pw, ph = 4096, 1024
    base_rings = _fbm(rng, pw, ph, 5, 22, 5, 0.60)
    filaments = _fbm(rng, pw, ph, 10, 64, 6, 0.62)
    micro = _fbm(rng, pw, ph, 32, 112, 4, 0.64)

    ux_p = np.arange(pw, dtype=np.float32)[None, :]
    vy_p = np.arange(ph, dtype=np.float32)[:, None]
    r_norm = vy_p / ph

    # Smooth differential Keplerian spiral twist
    twist = (1.0 / (r_norm + 0.14) - 0.86) * 480.0
    warp_x = (ux_p + twist + 90.0 * base_rings).astype(np.float32)
    warp_y = (vy_p + 18.0 * filaments).astype(np.float32)

    sheared_a = cv.remap(filaments, warp_x, warp_y, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)
    sheared_b = cv.remap(micro, warp_x * 1.35, warp_y, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)
    # Ultra-fast pure-NumPy periodic FFT Gaussian blur (0.08s, exact circular wrap in U, zero seam!)
    def _blur_wrap(arr, sx, sy):
        h_, w_ = arr.shape
        fx = np.fft.rfftfreq(w_).astype(np.float32)[None, :]
        fy = np.fft.fftfreq(h_).astype(np.float32)[:, None]
        g = np.exp(-2.0 * (np.pi**2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
        return np.fft.irfft2(np.fft.rfft2(arr) * g, s=(h_, w_)).astype(np.float32)

    sheared_a = _blur_wrap(sheared_a, 7.5, 1.6)
    sheared_b = _blur_wrap(sheared_b, 4.0, 1.2)

    # Physical Shakura-Sunyaev radial profile: hot blazing inner ISCO core -> gossamer wispy outer tendrils!
    inner_fade = _sat(r_norm / 0.025) ** 1.15
    outer_exp = np.exp(-2.85 * (r_norm**1.20))
    outer_edge = _sat((1.0 - r_norm) / 0.22) ** 1.85
    radial_env = inner_fade * outer_exp * outer_edge

    # Luminous plasma bands (keep gentle warm floor so lanes look like translucent glowing gas, not brown wood!)
    ring_wave = 0.50 + 0.50 * np.sin(r_norm * 38.0 + 1.8 * base_rings) * np.cos(r_norm * 14.0 - 0.9 * base_rings)
    rings_mod = 0.42 + 0.58 * (ring_wave**1.15)

    streak_raw = _sat(0.50 + 0.30 * sheared_a + 0.18 * sheared_b + 0.14 * base_rings)
    hot_streaks = streak_raw**1.85
    fine_wisps = _sat(0.52 + 0.32 * sheared_a + 0.16 * base_rings) ** 1.35

    # Soft gaseous density that peaks cleanly in the inner half and fades smoothly to transparent outer space
    density = _sat(radial_env * rings_mod * (0.48 + 1.15 * fine_wisps) * 1.25)
    # Inner core burns incandescent ivory-gold; outer tendrils cool smoothly to fiery amber-orange
    heat = _sat(
        inner_fade
        * outer_edge
        * (
            0.96 * np.exp(-1.95 * r_norm) * (0.52 + 0.65 * hot_streaks)
            + 0.32 * hot_streaks * rings_mod
        )
    )

    plasma_bgr = np.stack([
        _sat(density) * 255.0,
        _sat(hot_streaks * radial_env * 1.65) * 255.0,
        _sat(heat) * 255.0,
    ], axis=2)

    cv.imwrite(
        str(MAPS_DIR / "plasma.jpg"),
        np.clip(plasma_bgr, 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 97],
    )
    print(f"Generated relativistic starfield and luminous MHD solar plasma maps in {MAPS_DIR}")


if __name__ == "__main__":
    bake()
