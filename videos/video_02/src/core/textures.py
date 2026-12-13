"""Bake deterministic tileable tsunami flow fields and overcast alien sky maps."""

from pathlib import Path
import sys
import cv2 as cv
import numpy as np

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import MAPS_DIR, ensure_dirs

cv.setNumThreads(4)
W, H = 6144, 2048


def _sat(x):
    return np.clip(x, 0, 1)


def bake():
    ensure_dirs(MAPS_DIR)
    rng = np.random.default_rng(721)

    def noise(nx, ny, octaves=6, fall=0.55):
        a = np.zeros((H, W), np.float32)
        for i in range(octaves):
            w, h = min(W, nx << i), min(H, ny << i)
            r = rng.standard_normal((h, w), dtype=np.float32)
            x, y = np.meshgrid(
                np.arange(W, dtype="f") * (w / W), np.arange(H, dtype="f") * (h / H)
            )
            a += fall**i * cv.remap(r, x, y, cv.INTER_CUBIC, borderMode=cv.BORDER_WRAP)
        return a

    x, y = np.meshgrid(np.arange(W, dtype="f"), np.arange(H, dtype="f"))
    t = 1 - y / H
    cloud = noise(14, 5, 9, 0.65)
    turbulent = noise(80, 29, 7, 0.72)
    u = x + 35 * noise(13, 4) + 8 * noise(65, 20, 7, 0.57) + 2 * turbulent
    v = y + 75 * cloud + 18 * turbulent

    def flow(nx, ny):
        return cv.remap(
            noise(nx, ny, 6, 0.68), u, v, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP
        )

    streams = flow(140, 6)
    lace = flow(600, 17)
    sheets = flow(38, 4)
    grain = noise(460, 150, 5, 0.8)
    light = _sat((t - 0.5) * 1.9 + 0.072 * sheets + 0.034 * streams + 0.016 * lace) ** 2
    veins = _sat(0.36 + 0.18 * streams + 0.07 * lace + 0.1 * cloud)
    foam = _sat(
        (0.54 * streams + 0.31 * lace + 0.45 * sheets + 0.24 * turbulent + 0.17 * grain - 1.58)
        * 0.74
    )
    foam = np.maximum(
        foam, _sat((t - 0.865) * 15 + 0.47 * cloud + 0.36 * turbulent + 0.18 * grain)
    )
    foam = np.maximum(
        foam, _sat((0.16 - t) * 8 + 0.46 * cloud + 0.33 * turbulent + 0.15 * grain)
    )
    rgb = []
    for base, top, white in zip((9, 29, 37), (25, 188, 188), (217, 234, 238)):
        c = (base + top * light + veins**2 * 46) * (
            1 + 0.11 * sheets + 0.06 * lace + 0.04 * turbulent
        )
        rgb.append(
            c * (1 - foam)
            + foam * white * (0.79 + 0.065 * turbulent + 0.05 * grain + 0.07 * cloud)
        )
    cv.imwrite(
        str(MAPS_DIR / "surge.jpg"),
        np.clip(np.stack(rgb[::-1], 2), 0, 255).astype("uint8"),
        [cv.IMWRITE_JPEG_QUALITY, 98],
    )

    sky = noise(9, 6, 9, 0.62) + 0.45 * turbulent
    e = (t - 0.5) * np.pi
    az = (x / W - 0.5) * 2 * np.pi
    glow = np.exp(-((az + 0.94) ** 2 + (e - 0.46) ** 2) * 4)
    s = _sat(0.58 + 0.13 * sky + 0.6 * glow + 0.16 * np.exp(-abs(e) * 7))
    p = az + 0.95
    q = e - 0.64
    r = np.hypot(p * 0.85, q)
    disk = _sat((0.49 - r) * 600)
    s += _sat(0.42 - 0.2 * sky) * (
        disk * (-0.28 + 0.28 * np.exp(-abs(r - 0.49) * 75))
        + 0.65 * np.exp(-abs(q - 0.27 * p) * 115) * _sat((1.1 - abs(p)) * 6)
    )
    cv.imwrite(
        str(MAPS_DIR / "sky.jpg"),
        np.clip(np.stack([104 + s * 148, 83 + s * 167, 61 + s * 189], 2), 0, 255).astype(
            "uint8"
        ),
        [cv.IMWRITE_JPEG_QUALITY, 97],
    )
    print(f"Generated procedural maps in {MAPS_DIR}")


if __name__ == "__main__":
    bake()
