from src.core.timeline import ease


def push(t):
    y = -3.5 + 9 * (0.65 * t / 9 + 0.35 * ease(t, 0, 9))
    return (0, y, 1.65), 35, 0, 0.077 - 0.089 * ease(t, 4, 8.2), 12 - y
