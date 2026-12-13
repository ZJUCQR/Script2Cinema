"""Act II (Frames 271-540): Recursive dark workstation, holographic city, and reality glitch."""

from src.core.geometry import *
from src.scenes.act3_metropolis import towers


def build():
    camera(
        "02 / DESYNC",
        [
            (271, (-0.4, -1.05, 0.91), (-0.4, 0.12, 0.91), 0, 39),
            (293, (-0.45, -1.67, 1), (-0.4, 0.12, 0.89), -3, 34),
            (352, (-1.32, -4.13, 1.65), (0, 0, 0.7), -6, 32),
            (391, (-0.78, -4.24, 1.39), (0, -0.05, 0.71), 0, 32),
            (444, (1.16, -3.91, 1.51), (0.18, -0.26, 0.64), 5, 30),
            (480, (1.49, -4.44, 1.27), (0, 0, 0.7), 8, 33),
            (515, (0.98, -5.29, 1.14), (0, 0, 0.76), -3, 31),
            (532, (0.34, -6.46, 1.08), (0, 0, 0.88), -8, 30),
            (540, (0, -8.1, 1.05), (0, 0, 0.93), -5, 29),
        ],
        3.5,
    )
    metal = solid("Anodized titanium", (0.13, 0.17, 0.22), 0.92, 0.21, 70)
    black = solid("Carbon", (0.011, 0.016, 0.024), 0.5, 0.24)
    amber = neon(gold, 5)
    cyan = neon(ice, 4)
    start("Smoked walnut")
    grain = noise(vec("MULTIPLY", geo(), (1, 27, 10)), 3)
    wood = end(
        pbr(rgb(grain, (0.009, 0.006, 0.004), (0.128, 0.052, 0.024)), 0.29, 0.24, 85)
    )
    box((0, -0.39, -0.09), (5.37, 2.05, 0.18), wood, 0.05)
    box((0, -1.39, -0.13), (5.26, 0.063, 0.013), amber)
    for x in (-2.18, 2.18):
        box((x, -0.29, -0.78), (0.18, 1.76, 1.41), black, 0.05)
    box((-0.4, 0.21, 0.43), (0.13, 0.14, 0.85), metal, 0.03)
    box((-0.4, 0.01, 0.036), (0.86, 0.58, 0.07), metal, 0.035)
    panel((-0.4, 0.145, 0.91), 2.69, 1.15, black, 0.215)
    start("Recursive console")
    screen = tex("hud")
    panel(
        (-0.4, 0.12, 0.91),
        2.61,
        1.088,
        end(
            emit(
                screen,
                anim(
                    [
                        (271, 1),
                        (310, 1.65),
                        (370, 2),
                        (426, 1.5),
                        (440, 3),
                        (452, 1.6),
                        (463, 2.7),
                        (474, 1.6),
                    ]
                ),
            )
        ),
        0.21,
    )
    start("Sync telemetry")
    pulse = end(
        emit(red, anim([(i, 7 if i % 20 else 0.6) for i in range(280, 541, 10)]))
    )
    for i in range(23):
        x = 0.48 + 0.014 * i
        o = box(
            (x, 0.108 - 0.21 * ((x + 0.4) / 1.305) ** 2, 0.53),
            (0.008, 0.008, 0.01),
            pulse,
        )
        key(o, "scale", [(f, (1, 1, R(1, 12))) for f in range(271, 541, 7)])
    box((-0.22, -0.85, 0.046), (1.6, 0.54, 0.085), metal, 0.032)
    box((-0.22, -0.85, 0.088), (1.56, 0.519, 0.01), cyan, 0.003)
    for j in range(5):
        for i in range(15):
            if j == 0 and 4 < i < 10:
                continue
            space = j == 0 and i == 4
            x = -0.92 + 0.1 * i + (0.25 if space else 0)
            y = -1.05 + 0.1 * j
            box((x, y, 0.117), (0.595 if space else 0.095, 0.095, 0.055), black, 0.009)
            if not space:
                box(
                    (x - 0.018, y + 0.013, 0.145),
                    (0.017, 0.006, 0.001),
                    amber if i == 0 else cyan,
                )
    for i in range(3):
        box(
            (1.57, -0.19, 0.027 + i * 0.04),
            (0.998 - i * 0.018, 0.998 - i * 0.018, 0.04),
            [metal, cyan, black][i],
            0.019,
        )
    lines([ring((1.57, -0.19, 0.134), r) for r in (0.33, 0.39, 0.45)], 0.004, cyan)
    towers(True)
    for i in range(3):
        o = box(
            (1.71, -1.018, 0.029 + i * 0.049),
            (0.71, 0.41, 0.048),
            metal if i == 1 else black,
            0.008,
        )
        o.rotation_euler.z = i * 0.075
    lines([[(1.45, -1.06, 0.167), (1.89, -0.93, 0.167)]], 0.017, metal)
    x, y = -1.55, -0.84
    ceramic = solid("Glazed stoneware", (0.48, 0.47, 0.425), 0.06, 0.18, 158)
    cyl((x, y, 0.026), 0.334, 0.049, black, 0.02)
    cyl((x, y, 0.229), 0.199, 0.37, ceramic, 0.044)
    cyl((x, y, 0.416), 0.181, 0.008, solid("Crema", (0.045, 0.013, 0.003), 0, 0.14))
    lines([ring((x, y, 0.416), 0.189)], 0.012, ceramic)
    lines([ring((x - 0.19, y, 0.232), 0.122, (pi / 2, 0, 0))], 0.033, ceramic)
    start("Steam / convection")
    p = geo()
    shift = node("CombineXYZ", 0, 0, anim([(270, 0), (540, -2.7)])).outputs[0]
    flow = vec("ADD", p, shift)
    curl = noise(flow, 4, 3)
    turbulent = vec("ADD", flow, node("CombineXYZ", mul(0.22, curl), 0, 0).outputs[0])
    radius = vec("DISTANCE", node("TexCoord").outputs["Generated"], (0.5, 0.5, 0.45))
    edge = op("MAXIMUM", 0, sub(1, mul(radius, 2)))
    phase = anim([(435, 1), (437, 0.03), (453, 0.03), (455, 1)])
    density = mul(mul(phase, edge), op("MAXIMUM", 0, sub(noise(turbulent, 8), 0.38)))
    v = node("VolumePrincipled")
    setin(v, "Density", mul(density, 12))
    setin(v, "Emission Strength", mul(density, 12))
    setin(v, "Emission Color", (0.61, 0.88, 1))
    ball((x, y, 0.789), (0.195, 0.168, 0.48), end(None, v))
    start("Vapour strands")
    m = end(
        mix(anim([(435, 0), (437, 0.56), (453, 0.56), (455, 0)]), clear(), emit(ice, 3))
    )
    for i in range(6):
        o = lines(
            [
                [
                    (
                        0.074 * sin(j * 0.16 + i * 0.59) * j / 70,
                        0.07 * cos(j * 0.14 + i),
                        0.011 * j,
                    )
                    for j in range(65)
                ]
            ],
            0.006,
            m,
        )
        o.location = (x, y, 0.42)
        key(o, "rotation_euler", [(271, (0, 0, 0)), (540, (0, 0, 17))])
    start("Storm outside")
    panel((0, 5, 1), 21, 10, end(emit(tex("bokeh"), 0.42)))
    for i in range(-5, 6):
        box((i * 1.64, 2.4, 1), (0.098, 0.22, 6), black, 0.02)
        box((i * 1.64 - 0.059, 2.36, 1), (0.011, 0.08, 6), amber if i % 3 else cyan)
    for z in (-0.39, 2.33):
        box((0, 2.33, z), (16, 0.17, 0.083), metal, 0.01)
    for i in range(9):
        box((-2.65 - i * 0.19, 1, 1.12), (0.098, 0.29, 4.88), wood, 0.02)
    box((0, 0, -1.54), (18, 18, 0.1), black)
    box((0, 0, 3.1), (18, 18, 0.1), black)
    start("Rain veil")
    g = node("BsdfGlass", (0.88, 0.99, 1), 0.035, 1.36)
    setin(
        g,
        "Normal",
        node("Bump", 0.23, 0.002, noise(vec("MULTIPLY", geo(), (25, 1, 1)), 3)).outputs[
            0
        ],
    )
    glass = end(mix(0.22, clear(), g.outputs[0]))
    panel((0, 2.22, 1), 17, 6, glass)
    panel((0, -6, 1), 14, 6, glass)
    start("Backlit runoff")
    m = end(mix(0.28, clear(), node("BsdfGlass", white, 0.04, 1.33).outputs[0]))
    paths = []
    for i in range(2100):
        x = R(-6, 6)
        z = R(-1, 4)
        h = R(0.01, 0.43)
        y = 2.21 if i % 3 else -6.01
        paths.append([(x, y, z), (x + 0.007, y, z - h * 0.6), (x + 0.003, y, z - h)])
    lines(paths, 0.004, m)
    light((-2, 1, 2), (-1, -0.5, 0), gold, 245, 0.42, 2)
    light((2, 1, 2), (0, 0, 0), ice, 225, 0.36, 2)
    light((0, -0.26, 2.67), (0, 0, 0), (0.7, 0.84, 1), 48, 3, 0.28)
    light((1.6, -0.2, 0.69), (1.6, -0.2, 0), ice, 8, 0.6)
    alert = light((-0.6, -0.41, 0.99), (-0.5, -0.85, 0), red, 6, 0.8)
    key(alert.data, "energy", [(419, 5), (438, 66), (451, 13), (462, 51), (479, 5)])
    start("Shaft haze")
    box(
        (0, 1.48, 1.15),
        (9, 1.43, 3.6),
        end(None, node("VolumeScatter", (0.55, 0.72, 1), 0.072).outputs[0]),
    )
