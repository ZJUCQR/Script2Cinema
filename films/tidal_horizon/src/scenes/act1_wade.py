"""Act I (0.0s - 10.0s): wading through knee-deep water toward the horizon swell."""

from src.core.timeline import path, sin, smooth


def wade(t):
    y = path(t, (0, 7.24), (1.3, 13), (10, 85))
    tilt = path(t, (0, -18), (1.5, -3), (4, 1), (8, 21), (9, 20), (10, 4))
    return (
        (
            0.095 * sin(t * 7),
            y,
            1.5 + 1.12 * (1 - smooth(0, 1.3, t)) + 0.07 * sin(14 * t),
        ),
        0,
        tilt + 0.7 * sin(14 * t),
        1.4 * sin(7 * t),
        14 + 4 * smooth(0.45, 1.5, t),
    )
