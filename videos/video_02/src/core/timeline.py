"""Deterministic orbital trajectories, tidal telemetry curves, and three-act shot routing."""

from math import *

from src.config import PREVIEW_FRAMES as FRAMES

# Shot cut boundaries (seconds) so motion blur never blurs across hard cuts!
CUT_TIMES = (5.5, 11.0, 17.5, 21.5, 23.6, 24.3, 30.5)

# Event horizon radius in scene units
R_EH = 120.0


def smooth(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3.0 - 2.0 * u)


def path(t, *points):
    for (a, x), (b, y) in zip(points, points[1:]):
        if t < b:
            return x + (y - x) * max(0.0, (t - a) / (b - a))
    return points[-1][1]


def pod_pos(t):
    """3D world trajectory of the Ranger drop pod spiraling from the station into Gargantua."""
    if t < 5.5:
        # Docked near the Endurance station ring
        ang = -0.35 + t * 0.04
        return (-120.0 + 10.0 * sin(ang), -740.0 + 18.0 * t, 46.0 - 1.2 * t)
    if t < 17.5:
        # Accelerating spiral inward from station (-740) toward inner photon disk (-265)
        u = (t - 5.5) / 12.0
        y = path(t, (5.5, -640.0), (11.0, -455.0), (15.0, -335.0), (17.5, -262.0))
        x = path(t, (5.5, -110.0), (11.0, -48.0), (15.0, -24.0), (17.5, -14.0)) + 8.0 * sin(t * 0.8) * u
        z = path(t, (5.5, 39.0), (11.0, 26.0), (15.0, 18.0), (17.5, 16.0))
        return (x, y, z)
    # Final relativistic plunge skimming across the accretion plane into the event horizon!
    y = path(t, (17.5, -262.0), (21.5, -172.0), (23.6, -124.0), (24.3, -115.0))
    x = path(t, (17.5, -14.0), (21.5, -5.0), (23.6, 0.0), (24.3, 0.0))
    z = path(t, (17.5, 16.0), (21.5, 7.5), (23.6, 0.8), (24.3, 0.0))
    return (x, y, z)


def pod_distance_rs(t):
    """Distance from center expressed in Schwarzschild radii (R_s = 120 scene units)."""
    px, py, pz = pod_pos(t)
    return max(1.0, sqrt(px * px + py * py + pz * pz) / R_EH)


def hull_temp_k(t):
    """Tidal plasma heating on the hull nose (K)."""
    return round(path(t, (0, 290), (11, 680), (14, 1520), (17.5, 2480), (21.5, 3180), (23.6, 4650)))


def g_force(t):
    """Tidal acceleration load (G)."""
    return path(t, (0, 0.2), (11, 2.4), (14, 5.8), (17.5, 9.6), (21.5, 14.2), (23.6, 22.8))


def pose(t):
    """Returns (cam_loc, look_target, roll_deg, lens_mm)."""
    from src.scenes.act1_orbit import orbit
    from src.scenes.act2_plunge import plunge
    from src.scenes.act3_tesseract import tesseract

    return (orbit if t < 11.0 else plunge if t < 24.3 else tesseract)(t)
