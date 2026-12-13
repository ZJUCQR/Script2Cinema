"""Display-referred finish after Cycles AgX."""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from src.core.timeline import ease

cv2.setNumThreads(1)
y, x = np.ogrid[-540:540, -960:960]
falloff = (1.04 - 0.105 * ((x / 960) ** 2 + (y / 540) ** 2)).astype("f")[:, :, None]


def title():
    layer = Image.new("L", (1920, 1080))
    pen = ImageDraw.Draw(layer)
    for text, size, k, base in [
        ("PAVILION 02", 66, 29, 272),
        ("CONCRETE  ·  WATER  ·  LIGHT", 20, 7, 344),
    ]:
        font = ImageFont.truetype("DejaVuSans-ExtraLight.ttf", size)
        left = 960 - (sum(font.getlength(c) for c in text) + k * (len(text) - 1)) / 2
        for c in text:
            pen.text((left, base), c, 255, font, anchor="lm")
            left += font.getlength(c) + k
    return np.asarray(layer, dtype="f")[:, :, None] / 255


def finish(img, f):
    t = (f - 1) / 30
    a = img.astype("f")
    gray = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    a = cv2.addWeighted(a, 1.12, cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR), -0.12, 0)
    hot = cv2.resize(
        np.maximum(gray - 151, 0), (480, 270), interpolation=cv2.INTER_AREA
    )
    halo = (
        cv2.GaussianBlur(hot, (0, 0), 3) * 0.16
        + cv2.GaussianBlur(hot, (0, 0), 14) * 0.19
    )
    a += cv2.resize(halo, (1920, 1080))[:, :, None] * np.array([0.71, 0.87, 1], "f")
    a *= falloff
    if t > 32.6:
        fade = ease(t, 32.6, 33.6)
        mask = title() * fade
        shadow = cv2.GaussianBlur(mask[:, :, 0], (0, 0), 5.0)[:, :, None] * 0.55
        a *= 1.0 - shadow
        a += (np.array([224, 238, 248], "f") - a) * mask
    a += np.random.default_rng(f).standard_normal((1080, 1920, 1), dtype="f") * 1.14
    a *= 1 - ease(t, 35.6, 1079 / 30)
    return np.clip(a + 0.5, 0, 255).astype("uint8")
