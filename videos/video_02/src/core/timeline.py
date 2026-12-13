"""Deterministic motion curves, wave approach, heart-rate trajectory, and act routing."""

from math import *

from src.config import PREVIEW_FRAMES as FRAMES

PULSE = ((0, 84), (7, 108), (12, 134), (17.5, 158), (19.5, 172), (24.5, 178), (36, 178))


def smooth(a, b, t):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def path(t, *points):
    for (a, x), (b, y) in zip(points, points[1:]):
        if t < b:
            return x + (y - x) * max(0, (t - a) / (b - a))
    return points[-1][1]


def bpm(t):
    return round(path(t, *PULSE))


def beats(t):
    total = 0
    for (a, p), (b, q) in zip(PULSE, PULSE[1:]):
        dt = min(b, t) - a
        total += dt * (p + 0.5 * (q - p) * dt / (b - a)) / 60
        if t <= b:
            break
    return total


def surge(t):
    """Y-coordinate of the mega-wave core wall approaching toward the lander at y=0."""
    return path(
        t,
        (0, 4400),
        (4, 2900),
        (9, 1080),
        (14, 530),
        (18.5, 365),
        (22.5, 225),
        (24.5, 168),
        (26.4, 128),
        (30.5, 22),
        (33.5, -95),
        (36, -210),
    )


def height(t):
    return 2.65 + 24.5 * max(0, t - 26.4) ** 2 + 65 * smooth(30.6, 32.3, t)


def flight_y(t):
    return -310 * smooth(27.8, 32.6, t)


def pose(t):
    from src.scenes.act1_wade import wade
    from src.scenes.act2_sprint import sprint
    from src.scenes.act3_launch import launch

    return (wade if t < 10 else sprint if t < 23.2 else launch)(t)
