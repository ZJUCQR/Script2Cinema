"""Bake deterministic tileable cold-ocean spindrift, foam mask, and storm sky maps."""

from pathlib import Path
import sys
import cv2 as cv
import numpy as np

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import MAPS_DIR, ensure_dirs

cv.setNumThreads(8)
W, H = 4096, 1536


def _sat(x):
    return np.clip(x, 0, 1)


def bake():
    ensure_dirs(MAPS_DIR)
    rng = np.random.default_rng(721)

    # Pre-allocate reusable remap coordinate buffers (10x faster than repeated meshgrid).
    ux = np.arange(W, dtype=np.float32) / W
    vy = np.arange(H, dtype=np.float32) / H
    mx = np.empty((H, W), dtype=np.float32)
    my = np.empty((H, W), dtype=np.float32)

    def noise(nx, ny, octaves=6, fall=0.56):
        acc = np.zeros((H, W), dtype=np.float32)
        for i in range(octaves):
            w, h = min(W, nx << i), min(H, ny << i)
            r = rng.standard_normal((h, w), dtype=np.float32)
            mx[:] = (ux * w)[None, :]
            my[:] = (vy * h)[:, None]
            acc += (fall**i) * cv.remap(r, mx, my, cv.INTER_CUBIC, borderMode=cv.BORDER_WRAP)
        return acc

    x = (ux * W)[None, :]
    y = (vy * H)[:, None]
    t = 1.0 - vy[:, None]  # 0 at foot of wave, 1 at curling lip

    cloud = noise(10, 4, 8, 0.64)
    turbulent = noise(56, 22, 6, 0.70)
    u_warp = (x + 28 * noise(10, 4, 5, 0.55) + 7 * noise(48, 16, 6, 0.57) + 2.2 * turbulent).astype(np.float32)
    v_warp = (y + 56 * cloud + 14 * turbulent).astype(np.float32)

    def flow(nx, ny):
        return cv.remap(noise(nx, ny, 5, 0.66), u_warp, v_warp, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)

    # Vertical cascading ocean curtains & fine foam lacing
    streams = flow(96, 5)
    lace = flow(340, 14)
    sheets = flow(28, 4)
    grain = noise(320, 120, 4, 0.78)

    # Physical cold-ocean foam density (0 = dark wet seawater, 1 = dense aerated breaking foam)
    face_veins = _sat((0.52 * streams + 0.34 * lace + 0.40 * sheets + 0.22 * turbulent + 0.14 * grain - 1.52) * 0.85)
    # Violent churning whitewater foot (ragged rising tongues)
    foot_foam = _sat((0.155 - t) * 7.5 + 0.42 * cloud + 0.34 * turbulent + 0.16 * grain)
    # Overhanging breaking lip & blowing spindrift
    crest_foam = _sat((t - 0.82) * 10.5 + 0.46 * cloud + 0.35 * turbulent + 0.18 * grain)
    # Fine lace ribbons pulled vertically up the concave face
    ribbons = _sat((0.46 * streams + 0.42 * lace - 1.15) * 1.1) * _sat(t * 2.2) * _sat((1.0 - t) * 5.0)
    foam = np.maximum.reduce([face_veins, foot_foam, crest_foam, ribbons * 0.72])
    foam = _sat(foam)

    # Cold deep North-Atlantic / Miller's Planet ocean palette (NO cartoon neon turquoise!)
    # Dark heavy abyssal slate-navy base with subtle muted glacial teal ONLY in thin sunlit upper crest
    crest_thin = _sat((t - 0.62) * 2.6 + 0.09 * sheets + 0.04 * streams) ** 1.8
    swells = 1.0 + 0.14 * sheets + 0.08 * lace + 0.05 * turbulent
    r_ch = (6.0 + 14.0 * crest_thin) * swells
    g_ch = (13.5 + 42.0 * crest_thin) * swells
    b_ch = (18.5 + 48.0 * crest_thin) * swells

    # Cold desaturated stormy seafoam (dirty silver-white, shaded by local turbulence)
    foam_var = 0.74 + 0.09 * turbulent + 0.06 * grain + 0.08 * cloud
    r_out = r_ch * (1.0 - foam) + foam * 188.0 * foam_var
    g_out = g_ch * (1.0 - foam) + foam * 198.0 * foam_var
    b_out = b_ch * (1.0 - foam) + foam * 204.0 * foam_var

    cv.imwrite(
        str(MAPS_DIR / "surge.jpg"),
        np.clip(np.stack([b_out, g_out, r_out], 2), 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 96],
    )
    cv.imwrite(
        str(MAPS_DIR / "foam.jpg"),
        np.clip(foam * 255.0, 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 95],
    )

    # Brooding high-latitude marine storm overcast + subtle Gargantua dark disk & faint ring
    sky = noise(8, 5, 8, 0.63) + 0.42 * turbulent
    e = (t - 0.5) * np.pi
    az = (ux[None, :] - 0.5) * 2 * np.pi
    # Cold silver cloud-break off to the side
    glow = np.exp(-((az + 0.94) ** 2 + (e - 0.44) ** 2) * 3.5)
    s = _sat(0.42 + 0.15 * sky + 0.46 * glow + 0.14 * np.exp(-abs(e) * 6.5))
    # Subtle pale overcast Gargantua silhouette
    p = az + 0.95
    q = e - 0.64
    rad = np.hypot(p * 0.85, q)
    disk = _sat((0.46 - rad) * 500)
    s += _sat(0.36 - 0.18 * sky) * (
        disk * (-0.24 + 0.24 * np.exp(-abs(rad - 0.46) * 70))
        + 0.48 * np.exp(-abs(q - 0.27 * p) * 110) * _sat((1.05 - abs(p)) * 6)
    )
    s = _sat(s)
    # Cool moody storm slate-silver gradient
    sky_b = 64.0 + s * 158.0
    sky_g = 56.0 + s * 156.0
    sky_r = 48.0 + s * 150.0
    cv.imwrite(
        str(MAPS_DIR / "sky.jpg"),
        np.clip(np.stack([sky_b, sky_g, sky_r], 2), 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 96],
    )
    print(f"Generated procedural ocean/storm maps in {MAPS_DIR}")


if __name__ == "__main__":
    bake()
