"""Act III (23.2s - 36.0s): airlock slam, canopy terror, volumetric liftoff, and crest-skimming ascent."""

from src.core.timeline import cos, degrees, flight_y, height, path, radians, sin, smooth, tan


def launch(t):
    if t < 23.85:
        u = (t - 23.2) / 0.65
        return (0.04 * sin(t * 22), 12.2 - u * 6.8, 1.65 + u * 0.95), 180.0, 6.0, 3.8 * sin(t * 18), 15.0
    if t < 24.85:
        # Inside armored cargo bay looking up as the foaming monster wall fills the closing doorway!
        slam = smooth(24.50, 24.54, t) * (1.0 - smooth(24.55, 24.78, t))
        return (
            0.03 * slam * sin(t * 85),
            5.45,
            2.25 + 0.04 * slam * sin(t * 95),
        ), 0.0, 11.5 + 1.4 * slam * sin(t * 70), 2.5 * slam * sin(t * 60), 13.5
    if t < 26.4:
        # Cockpit canopy looking steeply UP at the black overhanging curl physically eclipsing the sky!
        rumble = 0.015 * smooth(25.0, 26.0, t) * (1.0 - smooth(26.0, 26.06, t))
        return (rumble * sin(t * 90), -3.0, 3.65), 0.0, 62.0 + 0.4 * sin(t * 40) * (t < 26.0), 0.6 * sin(t * 35) * (t < 26.0), 14.5

    # Exterior dramatic low-angle liftoff & vertical climb skimming just meters from the 1,000m curling face!
    h = height(t)
    # Orbit sweeps from low side-front hero angle -> tight vertical climb -> soaring sunlit crest breakout
    angle = radians(path(t, (26.4, 142), (28.0, 108), (30.0, 42), (31.8, -12), (33.4, -42), (36.0, -108)))
    d = path(t, (26.4, 30), (27.8, 42), (30.0, 44), (31.8, 48), (33.4, 92), (36.0, 305))
    pitch = path(t, (26.4, -5), (27.6, 12), (29.8, 10), (31.6, -6), (33.4, -10), (36.0, -28))
    # Violent thruster ignition tremor tapering off as spacecraft clears the turbulent atmosphere
    tremor = (1.0 - smooth(26.4, 28.6, t)) * 0.65
    return (
        (
            d * sin(angle) + tremor * sin(t * 78),
            flight_y(t) - d * cos(angle),
            h - d * tan(radians(pitch)) + tremor * cos(t * 64),
        ),
        -degrees(angle),
        pitch + tremor * 1.4 * sin(t * 53),
        6.5 * sin(t * 1.8) + tremor * 2.5 * sin(t * 71),
        28.0,
    )
