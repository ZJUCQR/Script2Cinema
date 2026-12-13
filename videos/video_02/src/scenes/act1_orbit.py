"""Act I (0.0s - 11.0s): Orbital station flyby and Ranger pod detachment dive toward Gargantua."""

from src.core.timeline import path, pod_pos, sin


def orbit(t):
    if t < 5.5:
        # Sweeping IMAX orbital reveal: Endurance ring rim-lit in right foreground, Gargantua centered-left!
        cam = (
            path(t, (0.0, -172.0), (5.5, -138.0)),
            path(t, (0.0, -835.0), (5.5, -725.0)),
            path(t, (0.0, 52.0), (5.5, 34.0)),
        )
        target = (
            path(t, (0.0, -28.0), (5.5, -16.0)),
            0.0,
            path(t, (0.0, 8.0), (5.5, 2.0)),
        )
        return cam, target, -4.5 + 1.2 * sin(t * 0.4), 32.0

    # Shot 2 (5.5s - 11.0s): Hero chase behind sleek Ranger pod detaching from Endurance & diving toward Gargantua!
    px, py, pz = pod_pos(t)
    u = (t - 5.5) / 5.5
    cam = (
        px - 5.5 + 2.5 * u,
        py - 22.0 + 3.5 * u,
        pz + 5.2 - 1.5 * u,
    )
    target = (
        px * 0.50 + 5.0,
        py + 185.0,
        pz * 0.45,
    )
    return cam, target, 5.0 * sin(u * 2.1), 26.0
