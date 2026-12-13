"""Lens, atmosphere, visor glass droplets, flight telemetry HUD, and title typography.

Operates on float32 BGR display-referred frames (1920x1080).
"""

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.config import find_font
from src.core.timeline import *

W, H = 1920, 1080
Y, X = np.indices((H, W), dtype="f")
U, V = (X - 960) / 960, (Y - 540) / 540
R = U**2 + V**2
cv.setNumThreads(4)


def clip(a):
    return np.clip(a, 0, 1)


def haze(t):
    rng = np.random.default_rng(51)
    field = np.zeros((H, W), "f")
    for i in range(8):
        w, h = 10 << i, 6 << i
        noise = rng.standard_normal((h, w), dtype="f")
        field += 0.72**i * cv.remap(
            noise,
            (X + 29 * t) * (w / W),
            (Y + 15 * t) * (h / H),
            cv.INTER_CUBIC,
            borderMode=cv.BORDER_WRAP,
        )
    return field


def mix(im, color, a):
    im += (np.asarray(color, "f") - im) * clip(a)[:, :, None]


def atmosphere(im, t, n):
    (x, y, z), yaw, pitch, roll, lens = pose(t)
    focal = lens * W / 36
    horizon = 540 + focal * tan(radians(pitch)) - (X - 960) * tan(radians(roll))
    d = Y - horizon
    if t < 23.75 and not 11.5 < t < 12.8:
        fog = np.exp(-abs(d + 9 + n * 8) / 54) * (0.26 + 0.07 * n)
        if t > 14:
            fog *= clip((abs(U) - 0.07) * 3) * 0.84
        mix(im, [195, 188, 172], fog)
    if t < 11.4 or 12.9 < t < 14.1:
        l = 96 - y
        if l > 1:
            depth = l * cos(radians(pitch)) + (4.4 - z) * sin(radians(pitch))
            cy = 540 + focal * tan(radians(pitch) - atan((4.4 - z) / l))
            cx = 960 - (1.44 + x) * focal / depth + (cy - 540) * tan(radians(roll))
            h = (horizon - Y) * l / focal
            smoke = clip(0.49 + 0.19 * n) * np.exp(
                -((X - cx - (2 + 0.6 * h) * focal / l) / (focal / l * (1.2 + 0.24 * abs(h)))) ** 2
            )
            mix(im, [27, 26, 25], smoke * clip(h * 0.85) * clip(1 - h / 15) * smooth(2, 7, l))
            q = np.hypot(X - cx, Y - cy)
            flash = 0.58 + 0.42 * max(0, cos(6 * t)) ** 4
            halo = flash * (np.exp(-q / 26) * 0.85 + np.exp(-q / 6) * 2.2)
            im += halo[:, :, None] * np.array([4, 10, 224], "f")
            pathlight = (
                np.exp(-abs(X - cx + n * 7) / 12)
                * np.exp(-abs(d - 58) / 67)
                * clip(d / 28)
            )
            im[:, :, 2] += flash * pathlight * clip(0.4 + n * 0.33) * 175
    if 1 < t < 23 and not 11.2 < t < 14.7:
        rng = np.random.default_rng(int(t * 15))
        spray = np.zeros_like(X)
        for _ in range(950):
            side = rng.choice([-1, 1])
            a = rng.uniform(0, 1)
            sx = 960 + side * (230 + 780 * a)
            sy = 1090 - abs(rng.normal()) * a * 175
            cv.line(
                spray,
                (int(sx), int(sy)),
                (int(sx + side * 5 * a), int(sy - 9 * a)),
                rng.uniform(0.1, 0.95),
                int(1 + rng.exponential(0.95)),
            )
        mix(im, [249, 239, 232], cv.GaussianBlur(spray, (0, 0), 1.1))
    if 26.4 <= t < 27.45:
        base = 680 + 90 * np.sin(U * 6 + t * 4) + 54 * n
        spray = clip((Y - base) * 0.012) * np.exp(-((Y - 752) / 239) ** 2) * clip(0.67 + n * 0.27)
        mix(im, [252, 250, 242], spray * (1 - smooth(26.95, 27.45, t)))
    if 27 < t < 32.9:
        veil = smooth(27, 27.28, t) * (1 - smooth(32.44, 32.9, t))
        mix(im, [216, 216, 197], clip((abs(U) - 0.22) * 0.85) * clip(n * 0.32 - 0.07) * 0.61 * veil)
    if t < 5 or t > 32.7:
        q = smooth(32.7, 33.36, t) if t > 30 else 1 - smooth(2, 5, t)
        a = X - (1430 if t < 5 else 1410 + 45 * (t - 33))
        b = Y - (-99 if t < 5 else -321)
        r = np.hypot(a, b)
        radius = 286 if t < 5 else 614
        veil = clip(0.73 + n * 0.16) * q * clip((-d - 65) / 104)
        mix(im, [82, 63, 49], clip((radius - r) * 0.66) * veil * (0.38 if t < 5 else 0.84))
        ring = np.exp(-abs(r - radius) / 6) + 0.38 * np.exp(-abs(r - radius) / 36)
        streak = abs(b - (-a * 0.22 + radius * 0.71))
        ring += (np.exp(-streak / 2.1) + 0.29 * np.exp(-streak / 14)) * clip(
            (abs(a) - radius * 0.41) * 0.02
        )
        im += np.array([67, 85, 99], "f") * (ring * veil)[:, :, None]


def bloom(im, t):
    hot = clip((im - 208) / 46) ** 3
    hot *= clip((im.max(2) - im.min(2) + 4) / 53)[:, :, None]
    if t >= 26.4:
        ion = clip((im[:, :, 0] - 238) * 0.16) * clip((im[:, :, 0] - im[:, :, 2] - 5) / 18)
        hot += ion[:, :, None] * np.array([3, 1.6, 0.5], "f")
    for k, gain in [(4, 47), (17, 32), (55, 26)]:
        small = cv.resize(hot, (480, 270), interpolation=cv.INTER_AREA)
        im += gain * cv.resize(cv.GaussianBlur(small, (0, 0), k / 4), (W, H))


def glass(im, t, n):
    rain = smooth(4, 17, t)
    rng = np.random.default_rng(366)
    fog = clip((R - 0.72) * 0.36) * clip(0.6 + 0.22 * n) * (0.42 + 0.38 * sin(t * 4))
    mix(im, [202, 198, 190], fog)
    depth = np.zeros_like(X)
    for _ in range(int(195 + rain * 515)):
        gx = rng.integers(W)
        gy = int((rng.integers(H) + t * rng.uniform(0, 12)) % H)
        r = int(min(7, 1 + rng.exponential(1.95)))
        angle = rng.uniform(-14, 14)
        if max(abs(U[gy, gx]), abs(V[gy, gx])) < 0.76:
            continue
        cv.ellipse(depth, (gx, gy), (r, round(r * 1.26)), angle, 0, 360, float(r), -1)
    depth = cv.GaussianBlur(depth, (0, 0), 1.3)
    dx = cv.Sobel(depth, -1, 1, 0)
    dy = cv.Sobel(depth, -1, 0, 1)
    droplets = cv.remap(im, X - 0.65 * dx, Y - 0.76 * dy, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
    droplets += np.clip(dy * 2, -14, 42)[:, :, None]
    mix(im, droplets, clip(depth * 0.42) * 0.38)
    rim = U**4 + V**4 * 0.51
    im *= 1 - 0.88 * clip((rim - 1.013) * 34)[:, :, None]
    im += np.exp(-abs(rim - 1.021) * 95)[:, :, None] * 42


def hud(im, t):
    layer = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(layer)
    white = (222, 247, 251, 224)
    red = (255, 56, 46, 249)

    def text(x, y, s, size=18, color=white, anchor="lm", style="mono"):
        font = ImageFont.truetype(find_font(style), size)
        draw.text(
            (x, y), s, color, font, anchor=anchor, stroke_width=1, stroke_fill=(5, 12, 18, 129)
        )

    if t >= 33.5:
        im *= 1 - 0.967 * smooth(33.5, 34.61, t)
        if t >= 34.15:
            text(960, 513, "T I D A L    H O R I Z O N", 83, (239, 244, 245, 255), "mm", "extralight")
            text(960, 629, "1 HR = 7 YRS", 21, (159, 186, 201, 255), "mm")
    elif t < 26.4:
        text(144, 78, "PLANET: MILLER  //  GRAVITY: 1.3G", 17)
        text(144, 104, "TIME DILATION: 1 HR = 7 YRS", 17)
        text(960, 82, "00:%05.2f" % (36 - t), 43, red if t >= 24 else white, "mm")
        pulse = bpm(t)
        col = white if pulse < 160 else red
        text(144, 961, str(pulse), 35, col)
        text(222, 966, "BPM", 17, col)
        pts = []
        for i in range(224):
            a = (i / 105 - beats(t) + 0.33 - 223 / 105) % 1
            wave = sum(
                h * exp(-((a - c) / w) ** 2)
                for c, h, w in [
                    (0.15, 4, 0.04),
                    (0.29, -8, 0.019),
                    (0.33, 31, 0.019),
                    (0.37, -14, 0.025),
                    (0.61, 7, 0.065),
                ]
            )
            pts.append((286 + i, round(963 - wave)))
        draw.line(pts, fill=col, width=2)
        y = pose(t)[0][1]
        if t < 12.48:
            s = "BLACK BOX  ·  %02dm" % max(1, round(95 - y))
        elif t < 14.9:
            s = "DATA CORE SECURED  //  RETURN TO LANDER"
        elif t < 23.7:
            s = "RANGER  ·  %02dm" % max(0, round(y - 7))
        elif t < 24.8:
            s = "SEALING RAMP"
        else:
            s = "RAMP LOCKED  //  MAIN ENGINES ARMED"
        cy = 823 if 11.3 < t < 13 or t > 22.4 else 688
        text(960, cy, s, 19, white, "mm")
        for a in range(0, 360, 90):
            draw.arc((942, 522, 978, 558), a - 14, a + 14, white, width=2)
    overlay = np.asarray(layer)
    mix(im, overlay[:, :, :3][:, :, ::-1], overlay[:, :, 3].astype("f") / 255)


def finish_frame(raw, f):
    im = raw.astype("f")
    t = (f - 1) / 30
    n = haze(t)
    atmosphere(im, t, n)
    bloom(im, t)
    if t < 26.4:
        glass(im, t, n)
    im = (im - 109) * 1.064 + 107
    im *= 1 - (0.132 if t < 26.4 else 0.075) * R[:, :, None] ** 1.35
    im += np.random.default_rng(f).standard_normal(R.shape, dtype="f")[:, :, None] * 1.72
    im = np.clip(im, 2, 255)
    hud(im, t)
    return np.clip(im, 0, 255).astype("uint8")
