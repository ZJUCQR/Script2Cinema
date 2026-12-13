from src.core.timeline import ease


def pull(t):
    u = ease(t, 23.8, 34.5)
    return (0, 26 - 27.5 * u, 4.2 - 2.35 * u), 32, 0, 0.133 - 0.101 * u, 21
