"""Act III (23.0s - 36.0s): airlock seal, vertical liftoff, and chase orbit over the crest."""

from src.core.timeline import cos, degrees, flight_y, height, path, radians, sin, tan


def launch(t):
    if t < 23.75:
        return (0, 13 - (t - 23) * 9, 1.65 + (t - 23) * 1.6), 180, 5, 3 * sin(t * 16), 15
    if t < 24.8:
        return (0, 5.6, 2.41), 0, -3, 0, 15
    if t < 26.4:
        return (0, -3, 3.65), 0, 70, 0, 15
    h = height(t)
    angle = radians(path(t, (26.4, 149), (29, 55), (32, 7), (33.1, -24), (36, -112)))
    d = path(t, (26.4, 31), (28, 48), (31, 46), (32.5, 45), (33.4, 86), (36, 310))
    pitch = path(t, (26.4, -6), (27.8, 15), (30, 6), (32, -10), (33.4, -7), (36, -29))
    return (
        (d * sin(angle), flight_y(t) - d * cos(angle), h - d * tan(radians(pitch))),
        -degrees(angle),
        pitch,
        8 * sin(t * 1.7),
        30,
    )
