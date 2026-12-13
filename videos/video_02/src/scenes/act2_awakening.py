from src.core.timeline import ease
from math import sin, pi


def glide(t):
    u = (t - 9) / 7.5
    return (
        (-4.2 + 6 * (1 - (1 - u) ** 2), 4 + 14 * u, 0.55 + 1.85 * ease(t, 9, 16.5)),
        28,
        0.34 - 0.51 * u,
        0.034 + 0.116 * u,
        9,
    )


def crane(t):
    u = ease(t, 16.5, 22.8)
    return (
        (0, 16 + 16 * u, 4.5 + 3 * sin(pi * u) + 0.7 * u),
        24,
        0,
        0.12 - 0.16 * sin(pi * u) + 0.012 * u,
        14,
    )
