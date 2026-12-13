"""Continuous time in seconds; frame one samples the origin."""

from math import sin, pi, hypot, radians

CUT_TIMES = (9.0, 16.5, 23.8)
ROWS = (3.65, 6.7, 9.8)


def ease(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def monolith_z(ix, iy, t):
    d = hypot(ROWS[ix], 4 * iy - 8) / 38
    h = 3.5 + 1.65 * ix + 2.7 * (0.5 + 0.5 * sin(iy * 1.24 + ix * 0.97))
    return 0.06 + (h - 0.06) * ease(t, 9 + 7 * d, 14 + 8.5 * d) * (
        1 - ease(t, 23.8 + 3.6 * (1 - d), 31.95 - 3 * d)
    )


def louver_angle(t, i):
    phase = (i % 6) * 0.26
    return radians(
        (31 if i % 6 == 0 else 0)
        + (6 if i % 6 == 0 else 32) * ease(t, 4 + phase, 21.9 + phase * 0.4)
        - 16 * ease(t, 24, 32)
    )


def sun_state(t):
    late = ease(t, 4, 22.5)
    dusk = ease(t, 23.8, 31.5)
    return (
        (0.50 + 0.08 * late + 0.55 * dusk, -0.57 - 0.12 * late, -1),
        (52 - 26 * late) * (1 - ease(t, 24, 30)),
        dusk,
    )


def ripple_amp(t):
    return 0.0048 * ease(t, 7.8, 7.87) * (1 - ease(t, 8.35, 11.4)) + 0.0022 * ease(
        t, 9.5, 12
    ) * (1 - ease(t, 19, 22.5) + ease(t, 23.8, 25)) * (1 - ease(t, 28, 31.5))


def pose(t):
    from src.scenes import act1_stillness, act2_awakening, act3_dusk

    if t < CUT_TIMES[0]:
        return act1_stillness.push(t)
    if t < CUT_TIMES[1]:
        return act2_awakening.glide(t)
    if t < CUT_TIMES[2]:
        return act2_awakening.crane(t)
    return act3_dusk.pull(t)
