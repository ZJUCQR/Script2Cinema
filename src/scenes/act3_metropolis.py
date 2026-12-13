"""Act III (Frames 541-1020): Futuristic metropolis, 3D spherical EMP dome, and nested cosmos."""

from src.core.geometry import *


def luminous(c, s=4):
    start("City lights")
    return peel(emit(c, s), 3, "light")


def towers(mini=False):
    rng = random.Random(370)
    vs = []
    fs = []
    uv = []
    ribs = [[] for _ in range(5)]
    beacons = []
    layout = [
        (0, 0, 3.4, 35, 0),
        (-13, 2, 3, 32, 1),
        (14, 6, 3.1, 30, 2),
        (-20, -10, 3, 24, 3),
        (19, -9, 3.3, 23, 1),
    ]
    for i in range(-12, 13):
        for j in range(-12, 13):
            x = i * 8 + rng.uniform(-1.8, 1.8)
            y = j * 8 + rng.uniform(-1.8, 1.8)
            l = math.hypot(x, y)
            if (
                l < 13
                or l > 99
                or any(math.hypot(x - u, y - v) < 6.8 for u, v, *_ in layout)
            ):
                continue
            h = 4 + 25 * rng.random() ** 1.9
            if y < 0 and abs(x) < 32 and y > -41:
                h *= 0.48
            layout.append((x, y, rng.uniform(1.3, 3.7), h, rng.randrange(1, 7)))
    for idx, (x, y, r, h, kind) in enumerate(layout):
        if mini and math.hypot(x, y) > 26:
            continue
        n = [16, 8, 6, 24, 5, 8, 4][kind]
        levels = 24 if h > 18 else 10
        turn = rng.random() * pi if kind else pi / 16
        col = rng.choice([0, 0, 1, 2, 3]) if kind else 1

        def point(t, i, b=1):
            angle = turn + i * tau / n + (t * 2.1 if kind == 1 else 0)
            radius = (
                r
                * b
                * [
                    1 - 0.17 * t + 0.075 * sin(t * 3 * pi),
                    1 - 0.28 * t,
                    1 - 0.72 * t * t,
                    1 - 0.37 * sin(pi * t),
                    1 - 0.4 * t,
                    1 - 0.23 * int(t > 0.77),
                    1,
                ][kind]
            )
            return (
                x + radius * cos(angle),
                y + radius * sin(angle),
                h * t + (r * cos(angle) * t**4 if kind in (2, 3) else 0),
            )

        base = len(vs)
        off = rng.random()
        floors = int(h * 3.5)
        for j in range(levels + 1):
            for i in range(n):
                vs.append(point(j / levels, i))
                if j:
                    k = base + (j - 1) * n + i
                    l = k + 1 if i < n - 1 else k - n + 1
                    fs.append((k, l, l + n, k + n))
                    u = i / n
                    v = off + (j - 1) * floors / levels / 128
                    uv.extend(
                        [
                            (u, v),
                            (u + 1 / n, v),
                            (u + 1 / n, v + floors / levels / 128),
                            (u, v + floors / levels / 128),
                        ]
                    )
        fs.append(tuple(range(len(vs) - n, len(vs))))
        # Planar roof UVs keep the CAD grid from sampling a constant lit texel.
        uv.extend(
            [(0.5 + (a - x) * 0.038, 0.5 + (b - y) * 0.019) for a, b, _ in vs[-n:]]
        )
        trim = col if mini or idx % 4 == 0 else 4
        for j in (
            [0.0, 0.12, 0.24, 0.38, 0.53, 0.68, 0.81, 0.97, 1]
            if kind == 0
            else [0.98, 1]
        ):
            ribs[trim if j >= 0.97 else 4].append(
                [point(j, i, 1.002) for i in range(n + 1)]
            )
        for i in range(0, n, 2 if n < 10 else 4):
            ribs[trim if mini or i == 0 else 4].append(
                [point(j / levels, i, 1.002) for j in range(levels + 1)]
            )
            if kind in (0, 2, 4):
                for j in range(0, levels - 1, 3):
                    ribs[4].append(
                        [
                            point(j / levels, i, 1.014),
                            point(min(1, (j + 3) / levels), i + 2, 1.014),
                        ]
                    )
        if h > 16:
            tip = h + (6 if not idx else rng.uniform(1, 4))
            ribs[4].append([(x, y, h), (x, y, tip)])
            beacons.append([(x, y, tip), (x, y, tip + 0.28)])
    if mini:
        start("Holographic relief")
        m = end(glitch(emit(rgb(grid(0.066), (0.003, 0.068, 0.13), ice), 2)))
        start("Ghost circuit")
        lit = end(glitch(emit(ice, 4)))
        items = [mesh("City replica", vs, fs, m, uv), lines(sum(ribs, []), 0.081, lit)]
        for o in items:
            o.scale = (0.016,) * 3
            o.location = (1.57, -0.19, 0.14)
            key(o, "rotation_euler", [(271, (0, 0, -0.62)), (540, (0, 0, 0.87))])
        return
    start("Obsidian curtain wall")
    t = tex("facade")
    m = peel(
        node(
            "AddShader",
            emit(t, 2.1),
            pbr(
                (0.028, 0.052, 0.078), 0.67, add(0.085, mul(noise(geo(), 6), 0.135)), 31
            ),
        ).outputs[0],
        3,
        "tower",
    )
    mesh("Helix district", vs, fs, m, uv)
    for a, c in zip(
        ribs, [(0.45, 0.72, 0.96), (1, 0.56, 0.25), white, (0.56, 0.75, 0.79)]
    ):
        if a:
            lines(a, 0.012, luminous(c, 1.62))
    start("Wet titanium / structural fins")
    lines(ribs[4], 0.021, peel(pbr((0.086, 0.108, 0.135), 0.86, 0.26, 24), 3))
    start("Aviation")
    lines(
        beacons,
        0.056,
        peel(
            emit(red, anim([(i, 12 if i % 30 else 1) for i in range(540, 736, 15)])),
            3,
            "light",
        ),
    )


def roads():
    for k in range(6):

        def lane(t, r=0):
            a = t + k * 1.27
            radius = 12 + k * 6 + r + 4 * sin(3 * t)
            return (radius * cos(a), radius * sin(a), 5 + k * 1.45 + 3 * sin(2 * t))

        lines(
            [[lane(i * tau / 300, r) for i in range(301)] for r in (-0.55, 0.55)],
            0.026,
            luminous((0.45, 0.72, 1) if k % 2 else (1, 0.54, 0.23), 1.85),
        )
        lines([[lane(i * tau / 300) for i in range(301)]], 0.51, luminous(dark, 0.4))
    for x, y in [(-24, 16), (22, 12)]:
        lines(
            [
                [
                    (x + 9 * cos(i * pi / 90), y + j, 7 + 15 * sin(i * pi / 90))
                    for i in range(91)
                ]
                for j in (0, 1)
            ],
            0.068,
            luminous(white, 1.9),
        )
    for x, y, z, r, c in [(0, 0, 35, 4, gold)]:
        rot = (1.18, 0.35, 0.18) if x else (0, 0, 0)
        lines([ring((x, y, z), r * b, rot) for b in (1, 1.06)], 0.039, luminous(c, 4))
        lines(
            [ring((x, y, z), r * 0.92, rot)[i : i + 2] for i in range(0, 128, 2)],
            0.11,
            luminous(c, 3),
        )
    for j in range(8):
        paths = [[], [], []]
        rad = 7 + j * 4.6
        for _ in range(24):
            a = R(0, tau)
            z = R(11, 32)

            def pos(u, b=0):
                return (
                    (rad + b) * cos(a + u / rad),
                    (rad + b) * sin(a + u / rad),
                    z + 0.12 * u,
                )

            for b in (-0.11, 0.11):
                paths[0].append([pos(0.35, b), pos(0.57, b)])
                paths[1].append([pos(-k * 0.34, b) for k in range(10)])
            paths[2].append([pos(-0.48), pos(0.35)])
        for p, c, r in zip(paths, [ice, red, dark], [0.055, 0.016, 0.139]):
            o = lines(p, r, luminous(c, 4))
            key(
                o,
                "rotation_euler",
                [(535, (0, 0, -140 / rad)), (680, (0, 0, -27 / rad)), (720, (0, 0, 0))],
            )


def sky():
    start("Thunderhead")
    m = end(
        mix(
            anim([(812, 0), (864, 1)]),
            emit(
                tex("storm"),
                anim(
                    [
                        (541, 1.2),
                        (645, 1.2),
                        (648, 6),
                        (650, 1.4),
                        (653, 3.5),
                        (658, 1.2),
                        (736, 1.2),
                        (865, 0),
                    ]
                ),
            ),
            clear(),
        )
    )
    panel((0, 160, 18), 780, 260, m)
    start("Ground")
    box(
        (0, 0, -0.22),
        (210, 210, 0.4),
        peel(pbr((0.014, 0.034, 0.054), 0.83, 0.21, 5), 3),
    )
    for x, c in [(-35, (0.56, 0.76, 1)), (37, (1, 0.66, 0.42))]:
        light((x, -10, 46), (0, 0, 20), c, 12300, 13, 28)
    for rot, power, color in [
        ((0.51, -0.86, -0.32), 1.75, (0.87, 0.92, 1)),
        ((-1.12, 0.43, 0), 2.25, (0.69, 0.84, 1)),
    ]:
        bpy.ops.object.light_add(type="SUN", rotation=rot)
        sun = bpy.context.object.data
        sun.angle = 0.069
        sun.color = color
        key(
            sun,
            "energy",
            [(540, 0.21), (732, 0.21), (754, power), (883, power), (914, 0)],
        )
    start("Rain")
    d, _ = field(3)
    v = mul(
        smooth(node("CameraData").outputs["View Distance"], 3, 10),
        sub(1, smooth(d, -1, 2)),
    )
    m = end(mix(v, clear(), emit((0.32, 0.51, 0.69), 1.28)))
    paths = []
    for _ in range(16000):
        x, y, z = R(-55, 55), R(-67, 35), R(-30, 81)
        paths.append([(x, y, z), (x + 0.18, y, z - 0.79)])
    o = lines(paths, 0.005, m)
    key(o, "location", [(540, (-9, 0, 41)), (713, (-0.4, 0, 1.8)), (720, (0, 0, 0))])
    for _ in range(12):
        start("Mist beam")
        u = node("SeparateXYZ", node("TexCoord").outputs["Generated"]).outputs[2]
        # Facing approaches 1 at grazing angles; fade smoothly toward silhouette edges.
        fade = op("POWER", node("LayerWeight").outputs["Facing"], 3.5)
        d, _ = field(3)
        haze = mul(mul(smooth(u, 0, 0.92), sub(1, fade)), sub(1, smooth(d, -5, 0)))
        m = end(
            node("AddShader", clear(), emit((0.49, 0.72, 1), mul(0.125, haze))).outputs[
                0
            ]
        )
        bpy.ops.mesh.primitive_cone_add(
            vertices=96,
            end_fill_type="NOTHING",
            radius1=4.8,
            radius2=0.04,
            depth=36,
            location=(R(-36, 36), R(-5, 24), R(8, 21)),
        )
        o = assign(m, True)
        for v in o.data.vertices:
            v.co.z -= 18
        key(
            o,
            "rotation_euler",
            [
                (f, (pi + R(-0.47, 0.47), R(-0.99, 0.99), 0))
                for f in (540, 608, 673, 720)
            ],
        )


def eruption():
    start("EMP / ion front")
    p = geo()
    n = noise(p, 0.36, 6)
    facing = node("LayerWeight").outputs["Facing"]
    edge = op("POWER", facing, 8)
    arc = op("LESS_THAN", op("ABSOLUTE", sub(noise(p, 0.17), 0.52)), 0.008)
    power = add(mul(edge, 9), mul(arc, 0.16))
    color = rgb(op("GREATER_THAN", n, 0.53), (0.003, 0.59, 1), (1, 0.18, 0.003))
    surf = node("AddShader", clear(), emit(color, power)).outputs[0]
    strength = anim([(734, 0), (738, 1), (851, 1), (900, 0)])
    vol = node("VolumeScatter", ice, mul(0.0015, strength)).outputs[0]
    shell = ball((0, 0, 36), (1,) * 3, end(mix(strength, clear(), surf), vol), 160)
    size(shell, [(734, 0.001), (758, 13), (801, 40), (855, 83), (914, 180)])
    for c in (gold, ice):
        start("Evaporation")
        d, _ = field(3)
        m = end(
            mix(
                mul(
                    smooth(d, 4, 8),
                    smooth(node("CameraData").outputs["View Distance"], 50, 105),
                ),
                clear(),
                emit(c, 4),
            )
        )
        o = stars(
            12000, lambda: (R(-93, 93), R(-95, 92), R(-9, 37), R(0.012, 0.059)), m
        )
        key(o, "location", [(736, (0, 0, 0)), (909, (0, 0, 25)), (1020, (0, 0, 94))])


def cosmos():
    start("Coordinate plane")
    fade = sub(1, smooth(vec("LENGTH", geo()), 175, 1600))
    m = end(
        mix(
            mul(fade, anim([(811, 0), (905, 1), (956, 0.5), (986, 0)])),
            clear(),
            emit(ice, 1.6),
        )
    )
    lines(
        [
            [(a, b, 0.11) if j else (b, a, 0.11) for a in (-5400, 5400)]
            for b in range(-5400, 5401, 6)
            for j in (0, 1)
        ],
        0.047,
        m,
    )
    for i in range(5):
        r = 100 * 1.65**i
        paths = []
        for a in (-r, r):
            for b in (-r, r):
                for j in range(3):
                    paths.append(
                        [tuple([a, b, c][k - j] for k in range(3)) for c in (-r, r)]
                    )
        start("Recursion")
        m = end(
            mix(
                anim([(908 + i * 6, 0), (938 + i * 6, 1), (980, 0.58), (1019, 0.06)]),
                clear(),
                emit(ice, 4 / (1 + i)),
            )
        )
        o = lines(paths, 0.29 + i * 0.11, m)
        o.location.z = 20
        key(
            o,
            "rotation_euler",
            [(910, (0, 0, 0.14 * i)), (1020, (0, 0, 0.69 + 0.18 * i))],
        )
        lines(
            [
                ring((0, 0, 20), r * 1.36, (0.31, 0.19, 0)),
                ring((0, 0, 20), r * 1.39, (0.31, 0.19, 0)),
            ],
            0.21,
            m,
        )
    start("Distant star dust")
    distant = mul(
        anim([(839, 0), (904, 1)]),
        smooth(node("CameraData").outputs["View Distance"], 320, 560),
    )
    stars(
        18500,
        lambda: (R(-820, 820), R(-400, 920), R(-680, 820), R(0.053, 0.29)),
        end(mix(distant, clear(), emit((0.49, 0.74, 1), 2.2))),
    )


def build():
    camera(
        "03 / ASCENSION",
        [
            (541, (0, -4, 34), (0, 0, 34), -5, 29),
            (571, (5, -17, 31), (0, 0, 31), -14, 25),
            (611, (11, -24, 20), (0, 0, 23), 17, 24),
            (652, (26, -37, 32), (0, 0, 21), 22, 22),
            (695, (19, -56, 49), (0, 0, 20), -9, 27),
            (720, (13, -62, 52), (0, 0, 21), -5, 29),
            (734, (13, -62, 52), (0, 0, 21), -5, 29),
            (762, (-6, -72, 52), (0, 0, 27), 6, 29),
            (810, (-54, -103, 80), (0, 0, 23), 12, 29),
            (861, (-45, -145, 138), (0, 0, 17), -6, 30),
            (906, (34, -193, 149), (0, 0, 15), -12, 33),
            (952, (207, -448, 226), (0, 0, 20), 0, 29),
            (985, (234, -783, 263), (0, 0, 20), 0, 32),
            (1020, (249, -885, 270), (0, 0, 20), 0, 35),
        ],
    )
    towers()
    sky()
    roads()
    eruption()
    cosmos()
    start("The origin")
    panel((0, -2.99, 34), 3.65, 1.85, peel(emit(tex("penthouse_window"), 3.5), 3))
    lines(
        [[(-1.85, -3, z), (1.85, -3, z)] for z in (33.07, 34.93)],
        0.035,
        luminous(gold, 6),
    )
