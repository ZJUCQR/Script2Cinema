"""Act I (Frames 1-270): Bullet-time raindrop impact and 3D radial reality peel."""

from src.core.geometry import *


def build():
    camera(
        "01 / IMPACT",
        [
            (1, (-1.7, -2.25, 0.32), (-0.72, 0, 1.12), -18, 38),
            (30, (-0.47, -2.05, 0.94), (0, 0, 0.6), -6, 43),
            (68, (0.16, -1.48, 0.08), (0, 0, 0.04), 5, 54),
            (85, (0.16, -1.48, 0.08), (0, 0, 0.04), 5, 54),
            (116, (0.89, -2.52, 0.56), (0, 0, 0), 14, 42),
            (153, (2.46, -3.15, 0.65), (0.12, 0, 0), -9, 37),
            (209, (-1.32, -3.8, -0.54), (0, 0, 0), -17, 41),
            (270, (-2.3, -4.4, 0.88), (0, 0, 0), 0, 44),
        ],
        1.1,
    )
    start("City beyond")
    panel(
        (0, 3, 0),
        20,
        10,
        end(emit(tex("bokeh"), anim([(1, 2.5), (115, 2.5), (193, 0.06), (235, 0)]))),
    )
    start("Condensation")
    glass = node("BsdfGlass", (0.95, 0.99, 1), 0.034, 1.333)
    setin(glass, "Normal", node("Bump", 0.21, 0.002, noise(geo(), 39)).outputs[0])
    panel((0, 0.026, 0), 15, 10, peel(mix(0.31, clear(), glass.outputs[0]), 1, "pane"))
    start("Water / fractured time")
    water = peel(node("BsdfGlass", (0.84, 0.98, 1), 0.012, 1.333).outputs[0], 1, "drop")
    hero = ball((0, 0, 0), (0.18, 0.15, 0.23), water, 56)
    key(
        hero,
        "location",
        [
            (1, (-0.55, -0.6, 1.32)),
            (30, (-0.05, -0.29, 0.61)),
            (64, (0, -0.115, 0.04)),
            (69, (0, -0.065, 0)),
        ],
    )
    key(
        hero,
        "scale",
        [(1, (0.14, 0.12, 0.21)), (62, (0.156, 0.14, 0.26)), (69, (0.207, 0.12, 0.18))],
    )
    vs = []
    fs = []
    for i in range(2450):
        x, z = R(-4, 4), R(-2.8, 2.8)
        r = 0.004 + random.random() ** 5 * 0.083
        y = -R(0.08, 1.15) if i % 6 == 0 else 0
        if x * x + z * z < 0.067:
            continue
        h = r * R(1, 1.86)
        n = 32 if r > 0.036 else 16
        for j in range(n // 2 + 1):
            a = tau * j / n
            for k in range(n):
                t = tau * k / n
                b = r * sin(a) * (1 - 0.21 * cos(a))
                q = len(vs)
                vs.append((x + b * cos(t), y + b * sin(t) * 0.73, z + h * cos(a)))
                if j:
                    l = q + 1 if k < n - 1 else q - n + 1
                    fs.append((q - n, q, l, l - n))
    drops = mesh("Rain locked in air", vs, fs, water, smooth=True)
    key(drops, "location", [(1, (0.09, 0, 0.96)), (68, (0, 0, 0))])
    for x, c in [(-2, ice), (2, gold)]:
        light((x, -1, 1), (0, 0, 0), c, 150, 0.15, 3)
    light((0, -0.7, 2), (0, 0, 0), white, 90, 3, 0.08)
    start("Corona")
    m = end(emit(ice, anim([(67, 0), (70, 45), (82, 4), (100, 0)])))
    o = lines([ring((0, -0.062, 0), 1, (pi / 2, 0, 0))], 0.012, m)
    size(o, [(63, 0.001), (70, 0.22), (85, 0.26), (101, 0.63)])
    for c in (gold, ice):
        start("Ionized mist")
        d, _ = field(1)
        m = end(mix(op("GREATER_THAN", d, 0.28), clear(), emit(c, 6)))
        stars(1800, lambda: (R(-3, 3), R(-1.4, 0.01), R(-2, 2), R(0.001, 0.008)), m)
