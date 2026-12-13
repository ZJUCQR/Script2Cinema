"""Act II (11.0s - 24.3s): Cockpit tidal crisis, exterior photon-ring skim, and horizon breach."""

from src.core.timeline import cos, path, pod_pos, sin, smooth


def plunge(t):
    px, py, pz = pod_pos(t)

    if t < 17.5:
        # Shot 3: Armored Cockpit POV — Gargantua fills windshield, dark wreckage whips past, violent shake!
        crisis = smooth(11.5, 17.2, t)
        shake = 0.08 + 0.42 * crisis
        cam = (
            px + shake * sin(t * 43.0),
            py + shake * 0.5 * cos(t * 37.0),
            pz + shake * sin(t * 51.0),
        )
        target = (
            6.0 * sin(t * 1.1) + 4.0 * crisis * sin(t * 28.0),
            0.0,
            4.0 * cos(t * 0.9) + 3.0 * crisis * cos(t * 31.0),
        )
        roll = 16.0 * sin(t * 0.65) + 4.5 * crisis * sin(t * 19.0)
        return cam, target, roll, 16.0

    if t < 21.5:
        # Shot 4: Hero exterior chase placing glowing Ranger pod right on lower-left rule-of-thirds!
        u = (t - 17.5) / 4.0
        tremor = 0.30 * smooth(17.5, 21.0, t)
        cam = (
            px + path(t, (17.5, 4.4), (21.5, 3.6)) + tremor * sin(t * 55.0),
            py - path(t, (17.5, 16.5), (21.5, 14.0)),
            pz + path(t, (17.5, 3.6), (21.5, 2.4)) + tremor * cos(t * 49.0),
        )
        # Aim cleanly past the glowing red-hot nose straight into Gargantua's colossal black Event Horizon!
        target = (
            px + 0.8 + 1.4 * u,
            py + 42.0,
            pz - 0.5,
        )
        return cam, target, -8.5 + 14.0 * u, 26.0

    if t < 23.6:
        # Shot 5: Cockpit final horizon plunge — violent buffeting as abyss swallows the shrinking Einstein ring!
        u = (t - 21.5) / 2.1
        shake = 0.42 + 0.60 * u
        cam = (
            px + shake * sin(t * 62.0),
            py,
            pz + shake * cos(t * 57.0),
        )
        target = (
            2.5 * sin(t * 33.0),
            0.0,
            2.5 * cos(t * 29.0),
        )
        roll = 22.0 * u + 8.0 * sin(t * 25.0)
        return cam, target, roll, 15.0 + 3.0 * u

    # Shot 6 (23.6s - 24.3s): 0.70s vacuum silence — staring dead-center at collapsing blue-white Einstein ring!
    return (0.0, -75.0, 0.0), (0.0, 0.0, 0.0), 0.0, 28.0
