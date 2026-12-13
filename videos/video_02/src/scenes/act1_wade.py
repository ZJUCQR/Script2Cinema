"""Act I (0.0s - 10.0s): wading through knee-deep alien surf as distant ridge rises into a tsunami."""

from src.core.timeline import path, sin, smooth


def wade(t):
    y = path(t, (0, 7.24), (1.3, 13.0), (10.0, 85.0))
    tilt = path(t, (0, -16), (1.5, -2), (4.2, 2), (7.5, 19), (9.0, 22), (10.0, 6))
    return (
        (
            0.095 * sin(t * 7.0),
            y,
            1.50 + 1.12 * (1 - smooth(0, 1.3, t)) + 0.075 * sin(14.0 * t),
        ),
        0.5 * sin(t * 3.1) * smooth(4.0, 10.0, t),
        tilt + 0.8 * sin(14.0 * t),
        1.5 * sin(7.0 * t),
        15.0 + 3.5 * smooth(0.45, 1.5, t),
    )
