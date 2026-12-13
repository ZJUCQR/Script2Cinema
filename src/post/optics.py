"""Screen-space optical finishing: bloom, anamorphic streaks, glass breakthrough, glitch, and typography."""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.config import find_font

cv2.setNumThreads(3)
Y, X = np.mgrid[-540:540, -960:960].astype("f")


def blur(a, s):
    k = max(1, int(s / 4))
    b = cv2.resize(a, (1920 // k, 1080 // k), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(b, (0, 0), s / k), (1920, 1080))


def flare(a, x, y, c, p):
    dx = X - x
    dy = Y - y
    t = (
        np.exp(-abs(dx) / 459 - abs(dy) / 3) * 1.37
        + np.exp(-abs(dx) / 416 - abs(dy) / 17) * 0.32
        + np.exp(-np.sqrt(dx * dx + dy * dy) / 54) * 1.72
    )
    a += t[:, :, None] * np.array(c, "f") * p


def lettering(a, text, size, spacing, y, strength, sweep):
    font = ImageFont.truetype(find_font("extralight"), size)
    im = Image.new("L", (1920, 1080))
    d = ImageDraw.Draw(im)
    x = (1920 - sum(font.getlength(c) for c in text) - spacing * (len(text) - 1)) / 2
    for c in text:
        d.text((x, y), c, font=font, anchor="lm", fill=255, stroke_width=1)
        x += font.getlength(c) + spacing
    m = np.asarray(im).astype("f") / 255
    glow = blur(m, 12) + blur(m, 45) * 1.55
    ink = np.stack([np.roll(m, -1, 1), m, np.roll(m, 1, 1)], axis=2)
    a += strength * (ink * [1, 0.97, 0.89] + glow[:, :, None] * [0.76, 0.44, 0.17])
    flare(
        a,
        sweep,
        y - 540,
        (0.9, 0.61, 0.34),
        strength * 0.46 * np.exp(-((sweep / 624) ** 4)),
    )


def finish(img, f):
    a = img.astype("f") / 255
    if 541 <= f <= 560:
        # Recover the backlit penthouse plate until the camera clears the crown.
        u = (f - 541) / 19
        a *= 0.65 + 0.35 * u * u * (3 - 2 * u)
    if 521 <= f <= 540:
        t = float(np.exp(-(((f - 532) / 5) ** 2)))
        a = cv2.remap(
            a,
            X + 960 + t * 2.7 * np.sin(0.035 * X + 0.012 * Y),
            Y + 540 + t * 0.9 * np.cos(0.03 * X),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT,
        )
        trail = np.zeros_like(a)
        for i in range(1, 11):
            scale = 1 - 0.004 * i * t
            trail += cv2.remap(
                a, (X - 68) * scale + 1028, (Y + 49) * scale + 491, cv2.INTER_LINEAR
            )
        a = a * 0.57 + trail * 0.043
        flare(a, -322, 33, (0.18, 0.52, 1), 0.42 * t)
        a += (0.24 * t * np.exp(-abs(X + 0.42 * Y - 440) / 6 - abs(Y) / 369))[
            :, :, None
        ]
    gray = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)[:, :, None]
    a = np.clip(gray + (a - gray) * (1.04 if 541 <= f <= 905 else 1.35), 0, 1)
    a = np.maximum(0, (a - 0.026) * 1.075)
    highlight = a * np.clip((np.max(a, axis=2) - 0.66) * 3, 0, 1)[:, :, None]
    b = (
        blur(highlight, 7) * 0.24
        + blur(highlight, 32) * 0.27
        + blur(highlight, 104) * 0.31
    )
    streak = cv2.resize(highlight, (240, 540), interpolation=cv2.INTER_AREA)
    streak = cv2.GaussianBlur(streak, (0, 0), 19, sigmaY=1.15)
    a += b + cv2.resize(streak, (1920, 1080)) * 0.22
    a *= np.clip(1.06 - 0.22 * ((X / 960) ** 2 + (Y / 540) ** 2), 0.53, 1)[:, :, None]
    for at, d, x, y, c in [
        (71, 7, 214, 64, (1, 0.92, 0.59)),
        (450, 10, -450, -81, (0.12, 0.23, 1)),
        (532, 5, 253, -57, (1, 0.82, 0.41)),
        (540, 1.7, 0, 0, (0.32, 0.74, 1)),
        (735, 5, 0, -111, (1, 0.93, 0.75)),
    ]:
        if abs(f - at) < 3 * d:
            flare(a, x, y, c, np.exp(-(((f - at) / d) ** 2)))
    if 436 <= f <= 466:
        p = np.exp(-(((f - 444) / 6) ** 2)) + np.exp(-(((f - 462) / 3) ** 2))
        for y in (269, 620, 666, 870):
            a[y : y + 17] = np.roll(a[y : y + 17], int(21 * p), axis=1)
        a[:, :, 2] = np.roll(a[:, :, 2], int(p * 6), axis=1)
    if 928 < f < 979:
        lettering(
            a, "LAYER 04", 36, 14, 943, min(1, (f - 928) / 10, (979 - f) / 9), -1350
        )
    if f >= 977:
        a *= 1 - 0.83 * min(1, (f - 977) / 8)
        if f >= 985:
            lettering(
                a,
                "LAYER N",
                157,
                64,
                534,
                min(1, (1021 - f) / 6),
                -894 + (f - 985) * 59,
            )
    a += np.random.default_rng(f).normal(0, 0.005, (1080, 1920, 1)).astype("f")
    return np.clip(a * 255, 0, 255).astype("uint8")
