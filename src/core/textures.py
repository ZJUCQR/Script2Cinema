"""Procedural texture generator for bokeh, storm sky, building facades, and studio HUD."""

import math
from pathlib import Path
import random
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import PLATES_DIR, TEXTURES_DIR, ensure_dirs, find_font


def _noise(w, h, n, m):
    return cv2.resize(
        np.random.randn(m, n).astype("f"), (w, h), interpolation=cv2.INTER_CUBIC
    )


def _save(path, array):
    Image.fromarray(np.clip(array, 0, 255).astype("uint8")).save(path)


def generate_textures():
    ensure_dirs(TEXTURES_DIR)
    random.seed(40)
    np.random.seed(8)
    r = random.random

    # 1. Anamorphic nocturnal bokeh backdrop
    w, h = 3072, 1728
    y, x = np.mgrid[-1 : 1 : complex(h), -1 : 1 : complex(w)].astype("f")
    canvas = np.zeros((h, w, 3), "f") + np.array([3, 10, 18], "f")
    palette = [
        (0, 180, 255),
        (10, 255, 255),
        (255, 108, 13),
        (255, 39, 4),
        (255, 5, 92),
        (255, 190, 65),
        (74, 95, 255),
    ]
    for _ in range(55):
        u, v = random.uniform(-1, 1), random.uniform(-1, 1)
        canvas += (
            np.exp(-((x - u) ** 2 * 3 + (y - v) ** 2) * random.uniform(12, 90))[
                :, :, None
            ]
            * np.array(random.choice(palette))
            * r()
            * 0.095
        )
    for _ in range(1050):
        u, v = random.randrange(w), random.randrange(h)
        s = int(6 + r() ** 3 * 76)
        t = int(s * 1.32)
        if u < s or u + s > w or v < t or v + t > h:
            continue
        d = np.sqrt((np.arange(-s, s) / s) ** 2 + (np.arange(-t, t)[:, None] / t) ** 2)
        disk = np.clip((0.93 - d) * 13, 0, 1) * (
            0.55 + 0.39 * d**3 + 0.36 * np.exp(-(((d - 0.84) * 25) ** 2))
        )
        canvas[v - t : v + t, u - s : u + s] += (
            disk[:, :, None] * np.array(random.choice(palette)) * r() ** 2 * 1.7
        )
    _save(TEXTURES_DIR / "bokeh.png", cv2.GaussianBlur(canvas, (0, 0), 3))
    del canvas

    # 2. Storm cloud plate
    cloud = sum(_noise(w, h, 7 * 2**i, 6 * 2**i) * 0.61**i for i in range(8))
    _save(
        TEXTURES_DIR / "storm.png",
        ((0.5 + 0.5 * y + 0.19 * cloud) ** 2 * np.clip(1.35 - y, 0, 1))[:, :, None]
        * [54, 104, 141]
        + [4, 7, 17],
    )

    # 3. Nocturnal architectural facade atlas
    im = Image.new("RGB", (1024, 2048), (4, 12, 22))
    draw = ImageDraw.Draw(im)
    for j in range(128):
        hue = random.choice([(178, 207, 224), (255, 179, 106), (245, 242, 232)])
        density = 0.06 + r() ** 2 * 0.54
        occupied = False
        for i in range(64):
            u, v = i * 16, j * 16
            if i % 4 == 0:
                occupied = r() < density
            level = (
                0.36 + 0.64 * r()
                if occupied and r() < 0.87
                else 0.028 + 0.052 * r()
            )
            color = tuple(int(k * level) for k in hue)
            draw.rectangle((u, v, u + 13, v + 11), color)
            draw.line((u, v + 2, u + 13, v + 2), tuple(int(k * 0.38) for k in color))
            for _ in range(random.randrange(4)):
                p = u + random.randrange(12)
                draw.rectangle(
                    (p, v + random.randrange(4, 10), p + 2, v + 11), (7, 17, 25)
                )
    im.save(TEXTURES_DIR / "facade.png")

    # 4. Curved ultrawide workstation HUD composited over the Act I viewport plate
    viewport_path = PLATES_DIR / "viewport.png"
    if viewport_path.is_file():
        generate_hud(viewport_path)


def generate_hud(viewport_path):
    r = random.random
    mono_font = find_font("mono")
    im = Image.new("RGB", (2400, 1000), (3, 11, 20))
    draw = ImageDraw.Draw(im)
    im.paste(
        Image.open(viewport_path).convert("RGB").resize((1778, 1000)),
        (311, 0),
    )

    def text(x, y, content, size=21, color="#86dbf3"):
        draw.text((x, y), content, color, font=ImageFont.truetype(mono_font, size))

    for x in (12, 2095):
        for j in range(0, 960, 40):
            draw.line((x, j, x + 285, j), "#183547")
        for j in range(26):
            text(x + 12, 66 + j * 32, f"{j:02d}   {random.randrange(2**32):08X}", 17)
            draw.rectangle(
                (x + 164, 70 + j * 32, x + 170 + int(r() * 95), 78 + j * 32),
                "#e95224" if j % 7 == 0 else "#25607e",
            )
    draw.rectangle((0, 0, 2400, 59), "#0c2330")
    text(
        30,
        10,
        "N   /   REALITY ENGINE       +      PARTICLE FIELD     //     WORLD SPACE                                           REC     04:09:00",
        28,
    )
    draw.rectangle((360, 82, 1570, 161), "#450d0c")
    text(388, 94, "LAYER 04 // RECURSIVE DESYNC DETECTED", 50, "#ff6322")
    for i in range(430):
        v = int(r() * 62 * (0.6 + 0.4 * math.sin(i / 9)))
        draw.line((331 + 4 * i, 917 - v, 331 + 4 * i, 917 + v), "#ff7027")
    im.save(TEXTURES_DIR / "hud.png")


if __name__ == "__main__":
    generate_textures()
    print(f"Generated procedural textures in {TEXTURES_DIR}")
