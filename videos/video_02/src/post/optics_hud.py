"""Lens, storm atmosphere, wind-whipped spray, visor droplets, crisis HUD, and title typography.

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
            (X + 42 * t) * (w / W),
            (Y + 18 * t) * (h / H),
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
    eclipse = smooth(7.5, 23.5, t) * (1.0 - smooth(30.4, 32.8, t))

    # Cold coastal storm mist hugging the horizon & blending the wave base into atmosphere
    if t < 24.85 and not 11.5 < t < 12.8:
        fog_band = np.exp(-abs(d + 12 + n * 16) / (68 + 38 * eclipse)) * (0.28 + 0.09 * n)
        if 14.5 < t < 17.3 or 19.7 < t < 23.2:
            fog_band *= clip((abs(U) - 0.05) * 2.5) * 0.85
        mist_tone = [165 - 88 * eclipse, 162 - 84 * eclipse, 152 - 78 * eclipse]
        mix(im, mist_tone, fog_band)

    # Wreckage smoke column & red distress beacon glare when facing wreckage
    looking_at_wreck = abs(yaw) < 42 and (t < 11.4 or 12.9 < t < 14.2 or 17.6 < t < 19.3)
    if looking_at_wreck:
        l = 96 - y
        if l > 2:
            depth = l * cos(radians(pitch)) + (4.4 - z) * sin(radians(pitch))
            if depth > 2:
                cy = 540 + focal * tan(radians(pitch) - atan((4.4 - z) / l))
                cx = 960 - (1.44 + x) * focal / depth + (cy - 540) * tan(radians(roll))
                h = (horizon - Y) * l / focal
                smoke = clip(0.52 + 0.20 * n) * np.exp(
                    -((X - cx - (2.4 + 0.65 * h) * focal / l) / (focal / l * (1.3 + 0.28 * abs(h)))) ** 2
                )
                mix(im, [20, 21, 22], smoke * clip(h * 0.85) * clip(1 - h / 16) * smooth(2, 7, l))
                q = np.hypot(X - cx, Y - cy)
                flash = 0.58 + 0.42 * max(0, cos(6 * t)) ** 4
                halo = flash * (np.exp(-q / 28) * 0.90 + np.exp(-q / 6.5) * 2.3)
                im += halo[:, :, None] * np.array([4, 10, 224], "f")
                pathlight = (
                    np.exp(-abs(X - cx + n * 7) / 13)
                    * np.exp(-abs(d - 58) / 67)
                    * clip(d / 28)
                )
                im[:, :, 2] += flash * pathlight * clip(0.45 + n * 0.33) * 185

    # Organic wind-whipped storm spray streaks (outside cargo bay only, varied length/angle, soft blur!)
    if 1.8 < t < 23.4 and not 11.4 < t < 12.7:
        storm_lvl = smooth(3.0, 22.0, t)
        count = int(180 + 540 * storm_lvl)
        rng = np.random.default_rng(int(t * 24))
        spray = np.zeros_like(X)
        base_wx = (20.0 + 52.0 * storm_lvl) * (-1 if abs(yaw) > 90 else 1)
        base_wy = -5.0 - 14.0 * storm_lvl
        for _ in range(count):
            sx = rng.uniform(-100, W + 100)
            sy = rng.uniform(0, H)
            length = rng.uniform(0.25, 1.95)
            jitter = rng.uniform(-0.22, 0.22)
            wx = base_wx * length * (1.0 + jitter)
            wy = base_wy * length * (1.0 - jitter)
            edge_bias = 0.25 + 0.75 * max(abs((sx - 960) / 960), max(0.0, (sy - 480) / 600))
            alpha = rng.uniform(0.03, 0.20) * edge_bias * (0.4 + 0.75 * storm_lvl)
            cv.line(
                spray,
                (int(sx), int(sy)),
                (int(sx + wx), int(sy + wy)),
                alpha,
                1,
                cv.LINE_AA,
            )
        spray = cv.GaussianBlur(spray, (0, 0), 1.8)
        spray_col = [205 - 55 * eclipse, 204 - 52 * eclipse, 198 - 48 * eclipse]
        mix(im, spray_col, spray)

    # Subtle billowing mist rush at liftoff (leaves monster dark wave wall crisp behind the spacecraft!)
    if 26.4 <= t < 27.9:
        base = 740 + 70 * np.sin(U * 5.0 + t * 5.0) + 45 * n
        veil = clip((Y - base) * 0.011) * np.exp(-((Y - 830) / 220) ** 2) * clip(0.50 + n * 0.25)
        mix(im, [222, 234, 244], veil * 0.34 * (1.0 - smooth(26.9, 27.9, t)))

    # Clean high-altitude backlit rim glow as ship slices past the 1,000m crest (NO blotchy spots on ship!)
    if 29.8 < t < 33.2:
        crest_pass = smooth(29.8, 31.4, t) * (1.0 - smooth(32.1, 33.2, t))
        edge_mist = clip((abs(U) - 0.35) * 1.1) * 0.22 * crest_pass
        mix(im, [208, 220, 228], edge_mist)

    # Gargantua silhouette & pale gravitational lensing ring visible early and after orbital breakout
    if t < 4.5 or t > 32.4:
        q = smooth(32.4, 33.3, t) if t > 30 else 1.0 - smooth(1.8, 4.5, t)
        a = X - (1430 if t < 5 else 1400 + 42 * (t - 33))
        b = Y - (-99 if t < 5 else -315)
        r = np.hypot(a, b)
        radius = 286 if t < 5 else 610
        veil = clip(0.72 + n * 0.16) * q * clip((-d - 65) / 104)
        mix(im, [72, 58, 46], clip((radius - r) * 0.66) * veil * (0.36 if t < 5 else 0.86))
        ring = np.exp(-abs(r - radius) / 6) + 0.38 * np.exp(-abs(r - radius) / 36)
        streak = abs(b - (-a * 0.22 + radius * 0.71))
        ring += (np.exp(-streak / 2.1) + 0.29 * np.exp(-streak / 14)) * clip(
            (abs(a) - radius * 0.41) * 0.02
        )
        im += np.array([68, 86, 102], "f") * (ring * veil)[:, :, None]


def bloom(im, t):
    hot = clip((im - 205) / 48) ** 3
    hot *= clip((im.max(2) - im.min(2) + 6) / 52)[:, :, None]
    if t >= 26.4:
        ion = clip((im[:, :, 0] - 230) * 0.16) * clip((im[:, :, 0] - im[:, :, 2] - 4) / 18)
        hot += ion[:, :, None] * np.array([3.2, 1.8, 0.6], "f")
    for k, gain in [(4, 46), (17, 32), (55, 24)]:
        small = cv.resize(hot, (480, 270), interpolation=cv.INTER_AREA)
        im += gain * cv.resize(cv.GaussianBlur(small, (0, 0), k / 4), (W, H))


def glass(im, t, n):
    rain = smooth(3.5, 21.0, t)
    rng = np.random.default_rng(366)
    # Foggy breathing condensation around helmet visor edge rising with panic!
    breath_fog = clip((R - 0.68) * 0.40) * clip(0.55 + 0.24 * n) * (0.35 + 0.48 * rain * (0.5 + 0.5 * sin(t * 5.2)))
    mix(im, [178, 184, 188], breath_fog)

    depth = np.zeros_like(X)
    for _ in range(int(180 + rain * 580)):
        gx = rng.integers(W)
        gy = int((rng.integers(H) + t * rng.uniform(4, 24)) % H)
        r = int(min(7, 1 + rng.exponential(1.85)))
        angle = rng.uniform(-16, 16)
        if max(abs(U[gy, gx]), abs(V[gy, gx])) < 0.72:
            continue
        cv.ellipse(depth, (gx, gy), (r, round(r * 1.35)), angle, 0, 360, float(r), -1)
    depth = cv.GaussianBlur(depth, (0, 0), 1.3)
    dx = cv.Sobel(depth, -1, 1, 0)
    dy = cv.Sobel(depth, -1, 0, 1)
    droplets = cv.remap(im, X - 0.68 * dx, Y - 0.80 * dy, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
    droplets += np.clip(dy * 2.2, -16, 44)[:, :, None]
    mix(im, droplets, clip(depth * 0.45) * 0.42)

    rim = U**4 + V**4 * 0.51
    im *= 1 - 0.90 * clip((rim - 1.015) * 34)[:, :, None]
    im += np.exp(-abs(rim - 1.022) * 95)[:, :, None] * 34


def hud(im, t):
    layer = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(layer)
    white = (220, 245, 250, 218)
    amber = (255, 182, 68, 238)
    red = (255, 52, 42, 250)

    def text(x, y, s, size=18, color=white, anchor="lm", style="mono"):
        font = ImageFont.truetype(find_font(style), size)
        draw.text(
            (x, y), s, color, font, anchor=anchor, stroke_width=1, stroke_fill=(4, 10, 16, 145)
        )

    if t >= 33.5:
        im *= 1 - 0.967 * smooth(33.5, 34.65, t)
        if t >= 34.15:
            text(960, 513, "T I D A L    H O R I Z O N", 83, (239, 244, 245, 255), "mm", "extralight")
            text(960, 629, "1 HR = 7 YRS", 21, (159, 186, 201, 255), "mm")
    elif t < 26.4:
        text(144, 78, "PLANET: MILLER  //  GRAVITY: 1.3G", 17)
        text(144, 104, "TIME DILATION: 1 HR = 7 YRS", 17)
        t_col = red if t >= 17.4 else white
        text(960, 82, "00:%05.2f" % (36 - t), 43, t_col, "mm")

        pulse = bpm(t)
        col = white if pulse < 150 else red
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
        wave_dist = max(15, round(surge(t) - y - 55))
        blink = int(t * 6) % 2 == 0
        if t < 12.48:
            s, scol = "BLACK BOX  ·  %02dm" % max(1, round(95 - y)), white
        elif t < 14.9:
            s, scol = "DATA CORE SECURED  //  ABORT TO LANDER", amber
        elif 17.4 <= t < 19.65:
            s, scol = (
                "WARNING  //  WAVE WALL  %03dm" % wave_dist,
                red if blink else amber,
            )
        elif t < 23.4:
            s, scol = "RANGER  ·  %02dm  //  WAVE %03dm" % (max(0, round(y - 7)), wave_dist), amber if t > 19.6 else white
        elif t < 24.85:
            s, scol = "SEALING AIRLOCK  //  BRACE FOR IMPACT", red if blink else amber
        else:
            s, scol = "RAMP LOCKED  //  MAIN ENGINES ARMED", red if t > 25.8 else amber
        cy = 823 if 11.3 < t < 13 or t > 22.4 else 688
        text(960, cy, s, 19, scol, "mm")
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

    # Impact impulse screen-space shock shake at airlock slam (24.54s) and ignition (26.4s)
    shock = 0.0
    if 24.52 <= t <= 24.88:
        shock = 11.0 * exp(-12.0 * (t - 24.52))
    elif 26.40 <= t <= 27.15:
        shock = 14.0 * exp(-5.0 * (t - 26.40))
    if shock > 0.3:
        rng_s = np.random.default_rng(f * 37)
        sx = float(rng_s.uniform(-shock, shock))
        sy = float(rng_s.uniform(-shock, shock))
        im = cv.warpAffine(im, np.float32([[1, 0, sx], [0, 1, sy]]), (W, H), borderMode=cv.BORDER_REFLECT)

    if t < 26.4:
        glass(im, t, n)

    # Cold cinematic storm grade: crisp dark shadows, cool marine highlights
    im = (im - 106.0) * 1.095 + 102.0
    im[:, :, 0] *= 1.035  # subtle cool steel-blue lift
    im[:, :, 2] *= 0.975  # restrain warm muddiness outside practical lights
    im *= 1 - (0.165 if t < 26.4 else 0.090) * R[:, :, None] ** 1.35
    im += np.random.default_rng(f).standard_normal(R.shape, dtype="f")[:, :, None] * 1.85
    im = np.clip(im, 2, 255)
    hud(im, t)
    return np.clip(im, 0, 255).astype("uint8")
