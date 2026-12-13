"""Act II (10.0s - 23.0s): data core recovery at the wreckage and sprint back to the lander."""

from src.core.timeline import path, pi, sin, smooth


def sprint(t):
    y = path(t, (10, 85), (11.8, 93.75), (14, 93.75), (23, 13))
    tilt = path(
        t,
        (10, 4),
        (11.8, -35),
        (12.48, -35),
        (13.75, 37),
        (14.1, 35),
        (14.75, 0),
        (22, -1),
        (23, 3),
    )
    spin = smooth(14, 14.85, t)
    stride = smooth(14, 15, t) + 1 - smooth(10, 12, t)
    j = stride * (1 + smooth(17, 23, t))
    lens = 17 + 9 * smooth(15, 16.8, t) * (1 - smooth(17, 20, t))
    return (
        (
            0.105 * sin(9 * t) * j,
            y,
            1.52
            + 0.065 * j * sin(18 * t)
            - 0.42 * smooth(11, 12, t) * (1 - smooth(12.4, 13, t)),
        ),
        180 * spin + 1.1 * j * sin(9 * t),
        tilt + j * sin(18 * t),
        2 * j * sin(9 * t) + 10 * sin(spin * pi),
        lens,
    )
