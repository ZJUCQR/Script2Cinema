"""Act II (10.0s - 23.2s): data core grab, horror look-up, sprint, and panicked over-the-shoulder glance."""

from src.core.timeline import path, pi, sin, smooth


def sprint(t):
    # Forward approach to wreck (10..11.8), crouch & grab (11.8..14), desperate sprint back (14..23.2)
    y = path(t, (10.0, 85.0), (11.8, 93.75), (14.0, 93.75), (17.4, 62.0), (19.6, 44.0), (23.2, 12.2))

    # Primary spin around at 14..14.85 + PANICKED OVER-THE-SHOULDER GLANCE BACK at 17.3..19.7!
    spin = smooth(14.0, 14.85, t)
    glance = smooth(17.35, 17.85, t) * (1.0 - smooth(19.15, 19.65, t))
    yaw = 180.0 * spin - 164.0 * glance

    # Pitch tilts up violently when looking back at the towering 1,050m overhanging wall!
    tilt_base = path(
        t,
        (10.0, 6),
        (11.8, -35),
        (12.48, -35),
        (13.75, 38),
        (14.1, 36),
        (14.8, 0),
        (17.3, -1),
        (20.0, -3),
        (22.2, 1),
        (23.2, 5),
    )
    tilt = tilt_base + 34.0 * glance

    # Heavy desperate stride + stumbling plunge at t = 20.4s
    stride = smooth(14.0, 14.9, t) + 1.0 - smooth(10.0, 11.9, t)
    panic = stride * (1.0 + 1.35 * smooth(15.5, 23.0, t))
    stumble = -0.34 * smooth(20.1, 20.45, t) * (1.0 - smooth(20.55, 21.1, t))

    lens = 16.5 + 6.5 * smooth(15.0, 16.8, t) * (1.0 - smooth(17.2, 17.8, t)) - 2.0 * glance
    z = (
        1.52
        + 0.085 * panic * sin(18.5 * t)
        - 0.42 * smooth(11.0, 12.0, t) * (1.0 - smooth(12.4, 13.0, t))
        + stumble
    )
    x = 0.135 * sin(9.25 * t) * panic + 0.12 * stumble
    roll = 2.8 * panic * sin(9.25 * t) + 11.0 * sin(spin * pi) - 7.5 * glance + 9.0 * stumble
    return (x, y, z), yaw + 1.6 * panic * sin(9.25 * t), tilt + 1.45 * panic * sin(18.5 * t), roll, lens
