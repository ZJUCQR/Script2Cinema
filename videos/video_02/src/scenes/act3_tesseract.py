"""Act III (24.3s - 36.0s): Weightless zero-G glide through the infinite 5D Golden Tesseract."""

from src.core.timeline import cos, path, sin, smooth


def tesseract(t):
    if t < 30.5:
        # Shot 7: Sweeping zero-G orbital glide & hypnotic slow roll through infinite golden timeline cathedral!
        u = (t - 24.3) / 6.2
        y = path(t, (24.3, 6.0), (30.5, 165.0))
        x = 4.2 * sin(u * 2.4)
        z = 3.8 * cos(u * 1.9) - 1.2
        cam = (x, y, z)
        # Look diagonally into the infinite cathedral depths then gradually lock onto central vanishing core
        target = (
            x * 0.25 + 16.0 * (1.0 - u) * cos(u * 1.8),
            y + 110.0,
            z * 0.25 + 12.0 * (1.0 - u) * sin(u * 1.6),
        )
        roll = 38.0 * smooth(24.3, 30.5, t) + 12.0 * sin(u * 3.1)
        return cam, target, roll, 17.5 + 3.5 * u

    # Shot 8 (30.5s - 36.0s): Accelerating down central golden corridor toward blazing Singularity Core!
    u = (t - 30.5) / 5.5
    y = path(t, (30.5, 165.0), (33.5, 345.0), (36.0, 435.0))
    cam = (
        1.2 * (1.0 - u) * sin(t * 0.9),
        y,
        0.9 * (1.0 - u) * cos(t * 0.8),
    )
    target = (0.0, 485.0, 0.0)
    roll = 38.0 * (1.0 - smooth(30.5, 34.0, t))
    return cam, target, roll, 21.0 + 9.0 * u
