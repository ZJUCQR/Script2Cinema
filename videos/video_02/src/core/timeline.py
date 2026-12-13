"""Deterministic motion curves, wave approach, heart-rate trajectory, and act routing."""

from math import *

from src.config import PREVIEW_FRAMES as FRAMES

PULSE = ((0, 84), (10, 112), (14, 142), (20, 165), (26, 178), (36, 178))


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
    return path(
        t,
        (0, 4900),
        (4, 3200),
        (9, 1150),
        (14, 525),
        (21, 198),
        (24, 84),
        (26, 49),
        (33, -110),
        (36, -210),
    )


def height(t):
    return 2.65 + 25 * max(0, t - 26.4) ** 2 + 51 * smooth(31, 32.22, t)


def flight_y(t):
    return -318 * smooth(27.4, 32.28, t)


def pose(t):
    from src.scenes.act1_wade import wade
    from src.scenes.act2_sprint import sprint
    from src.scenes.act3_launch import launch

    return (wade if t < 10 else sprint if t < 23 else launch)(t)
