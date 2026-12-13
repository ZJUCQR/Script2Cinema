"""IMAX anamorphic bloom, relativistic flares, cockpit crisis HUD, and title compositing.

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
    return np.clip(a, 0.0, 1.0)


def mix(im, color, a):
    im += (np.asarray(color, "f") - im) * clip(a)[:, :, None]


def anamorphic_bloom(im, t):
    """Restrained 65mm IMAX highlight halation + delicate horizontal anamorphic streak flare."""
    hot = clip((im - 208.0) / 47.0) ** 2.6
    small = cv.resize(hot, (480, 270), interpolation=cv.INTER_AREA)
    for k, gain in [(4.5, 18.0), (16.0, 14.0), (50.0, 11.0)]:
        im += gain * cv.resize(cv.GaussianBlur(small, (0, 0), k / 4.0), (W, H))

    flare_src = clip((im - 224.0) / 31.0) ** 3.2
    f_small = cv.resize(flare_src, (480, 270), interpolation=cv.INTER_AREA)
    streak = cv.GaussianBlur(f_small, (0, 0), sigmaX=48.0, sigmaY=1.1)
    streak_full = cv.resize(streak, (W, H))
    blueshift = smooth(22.4, 23.8, t) * (1.0 - smooth(24.25, 24.45, t))
    tint = np.array([0.80 + 0.55 * blueshift, 0.94, 1.15 - 0.35 * blueshift], dtype="f")
    im += 21.0 * streak_full * tint[None, None, :]


def chromatic_shear(im, amount):
    """Subtle optical radial RGB chromatic aberration under extreme tidal gravitational lensing."""
    if amount <= 0.0005:
        return im
    shift_r = 1.0 + amount
    shift_b = 1.0 - amount
    xr = (X - 960.0) * shift_r + 960.0
    yr = (Y - 540.0) * shift_r + 540.0
    xb = (X - 960.0) * shift_b + 960.0
    yb = (Y - 540.0) * shift_b + 540.0
    out = im.copy()
    out[:, :, 2] = cv.remap(im[:, :, 2], xr, yr, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
    out[:, :, 0] = cv.remap(im[:, :, 0], xb, yb, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
    return out


def cockpit_hud(im, t):
    layer = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(layer)
    cyan = (198, 242, 255, 215)
    amber = (255, 188, 72, 238)
    red = (255, 58, 44, 248)

    def text(x, y, s, size=18, color=cyan, anchor="lm", style="mono"):
        font = ImageFont.truetype(find_font(style), size)
        draw.text(
            (x, y), s, color, font, anchor=anchor, stroke_width=1, stroke_fill=(4, 8, 14, 175)
        )

    if t >= 33.4:
        im *= 1.0 - 0.965 * smooth(33.4, 34.45, t)
        if t >= 34.0:
            a = int(255 * smooth(34.0, 34.65, t) * (1.0 - smooth(35.55, 36.0, t)))
            text(960, 505, "E V E N T    H O R I Z O N", 78, (246, 238, 220, a), "mm", "extralight")
            text(960, 616, "R  =  2 G M  /  c²", 22, (215, 178, 112, a), "mm")
    elif 11.0 <= t < 17.5 or 21.5 <= t < 23.6:
        rs = pod_distance_rs(t)
        temp = hull_temp_k(t)
        gload = g_force(t)
        crit = t >= 14.5
        blink = int(t * 7.0) % 2 == 0
        main_col = red if (t >= 21.5 or (crit and blink)) else amber if crit else cyan

        text(108, 72, f"TARGET: GARGANTUA  //  DIST: {rs:4.2f} Rs", 17, cyan)
        text(108, 98, f"HULL TEMP: {temp:4d} K  //  LOAD: {gload:4.1f} G", 17, main_col)

        rem = max(0.0, 23.6 - t)
        text(960, 76, f"T - 00:{rem:05.2f}", 38, red if rem < 9.0 else amber, "mm")

        for a0 in range(0, 360, 90):
            draw.arc((936, 516, 984, 564), a0 - 15, a0 + 15, main_col, width=2)

        integ = max(4, round(100 - 94 * smooth(11.0, 23.5, t)))
        text(108, 962, f"HULL INTEGRITY  {integ:02d}%", 18, main_col)
        draw.rectangle((352, 954, 560, 970), outline=main_col, width=2)
        fill_w = max(4, round(204 * (integ / 100.0)))
        draw.rectangle((354, 956, 354 + fill_w, 968), fill=main_col)

        td = "INF" if t > 22.8 else f"{1.0 / max(0.015, 1.0 - 1.0 / max(1.01, rs)):5.1f}x"
        text(1812, 962, f"TIME DILATION  {td}", 18, amber if t < 21.5 else red, "rm")

        if t < 13.8:
            msg, mcol = "GRAVITATIONAL CAPTURE  //  ORBIT DECAYING", amber
        elif t < 17.5:
            msg, mcol = "WARNING  //  TIDAL SHEAR CRITICAL  //  DEBRIS FIELD", red if blink else amber
        else:
            msg, mcol = "EVENT HORIZON BREACH  //  TELEMETRY LOST", red if blink else (255, 220, 220, 250)
        text(960, 818, msg, 20, mcol, "mm")

    overlay = np.asarray(layer)
    mix(im, overlay[:, :, :3][:, :, ::-1], overlay[:, :, 3].astype("f") / 255.0)


def finish_frame(raw, f):
    im = raw.astype("f")
    t = (f - 1) / 30.0

    # Subtle realistic optical chromatic shear near Event Horizon breach (zero cartoon RGB split!)
    shear = 0.0045 * smooth(19.0, 23.55, t) * (1.0 - smooth(23.60, 23.66, t))
    if shear > 0.0005:
        im = chromatic_shear(im, shear)

    anamorphic_bloom(im, t)

    # Subtle radial plasma ember streaks across cockpit windshield during peak Act II dive
    if (14.2 <= t < 17.5) or (21.5 <= t < 23.6):
        lvl = smooth(14.2, 17.2, t) if t < 18 else 1.0
        rng = np.random.default_rng(f * 13)
        streak_im = np.zeros((H, W), dtype="f")
        for _ in range(int(14 + 28 * lvl)):
            x0 = rng.uniform(100, W - 100)
            y0 = rng.uniform(70, H - 150)
            dx = (x0 - 960.0) * rng.uniform(0.14, 0.34)
            dy = (y0 - 540.0) * rng.uniform(0.14, 0.34)
            cv.line(streak_im, (int(x0), int(y0)), (int(x0 + dx), int(y0 + dy)), rng.uniform(0.22, 0.8), 1, cv.LINE_AA)
        streak_im = cv.GaussianBlur(streak_im, (0, 0), 1.8)
        im += streak_im[:, :, None] * np.array([28.0, 110.0, 255.0], dtype="f") * (0.28 * lvl)

    # Blinding relativistic blue-white flash right at Event Horizon crossing (23.52..23.65s)
    if 23.48 <= t <= 23.72:
        flash = exp(-((t - 23.58) / 0.045) ** 2)
        im += flash * np.array([255.0, 240.0, 210.0], dtype="f")

    # Warm golden awakening flash entering the 5D Tesseract (24.30..24.75s)
    if 24.30 <= t <= 24.85:
        flash = exp(-((t - 24.32) / 0.14) ** 2)
        im += flash * np.array([85.0, 185.0, 255.0], dtype="f") * 0.72

    # Screen-space structural buffeting shake during intense cockpit shear
    if (15.0 <= t < 17.5) or (21.5 <= t < 23.6):
        amp = 3.2 * smooth(15.0, 17.4, t) if t < 18 else 5.8 * smooth(21.5, 23.5, t)
        rng_s = np.random.default_rng(f * 41)
        sx = float(rng_s.uniform(-amp, amp))
        sy = float(rng_s.uniform(-amp, amp))
        im = cv.warpAffine(im, np.float32([[1, 0, sx], [0, 1, sy]]), (W, H), borderMode=cv.BORDER_REFLECT)

    # Rich IMAX 70mm contrast, crisp deep blacks & fine organic film grain
    im = (im - 102.0) * 1.08 + 99.0
    vig = 0.18 if (11.0 <= t < 17.5 or 21.5 <= t < 23.6) else 0.10
    im *= 1.0 - vig * (R[:, :, None] ** 1.35)
    im += np.random.default_rng(f).standard_normal(R.shape, dtype="f")[:, :, None] * 1.55
    im = np.clip(im, 1.0, 255.0)

    cockpit_hud(im, t)
    return np.clip(im, 0.0, 255.0).astype("uint8")
