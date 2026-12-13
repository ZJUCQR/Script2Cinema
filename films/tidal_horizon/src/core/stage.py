"""Procedural 3D world builder: shallow ocean, 1,000m tsunami wall, Ranger lander, wreckage, and EVA glove."""

import random
import bpy
import numpy as np
from mathutils import Vector

from src.core.shaders import materials
from src.core.timeline import *


def obj(name, data, at=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = at
    return o


def mesh(m, verts, faces, parent=None, bevel=0):
    data = bpy.data.meshes.new(m)
    data.from_pydata(verts, [], faces)
    data.materials.append(M[m])
    data.update()
    o = obj(m, data, parent=parent)
    if bevel:
        b = o.modifiers.new("Edge glints", "BEVEL")
        b.width = bevel
        b.segments = 2
    if parent and parent.name == "EVA wrist":
        for face in data.polygons:
            face.use_smooth = True
        sub = o.modifiers.new("Soft suit", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 2
    return o


QUADS = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, at, size, parent=None, rot=(0, 0, 0), b=0):
    x, y, z = [i / 2 for i in size]
    o = mesh(
        m,
        [(i, j, k) for k in (-z, z) for i, j in [(-x, -y), (x, -y), (x, y), (-x, y)]],
        QUADS,
        parent,
        b,
    )
    o.location = at
    o.rotation_euler = rot
    return o


def rod(m, a, b, r, parent=None, r2=None, n=16):
    d = Vector(b) - Vector(a)
    r2 = r if r2 is None else r2
    verts = [
        (s * cos(i * tau / n), s * sin(i * tau / n), z)
        for z, s in [(0, r), (d.length, r2)]
        for i in range(n)
    ]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [
        tuple(reversed(range(n))),
        tuple(range(n, 2 * n)),
    ]
    suit = parent and parent.name == "EVA wrist"
    o = mesh(m, verts, faces, parent, min(0.003, d.length * 0.22) if suit else 0)
    o.location = a
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def lamp(at, color, energy, r, parent=None):
    l = bpy.data.lights.new("Practical", "POINT")
    l.energy = energy
    l.color = color
    l.shadow_soft_size = r
    return obj("Practical", l, at, parent)


def surface(m, x, y, z, uv=None):
    x, y, z = np.broadcast_arrays(x, y, z)
    rows, cols = x.shape
    data = bpy.data.meshes.new(m)
    data.materials.append(M[m])
    data.vertices.add(x.size)
    data.vertices.foreach_set("co", np.stack([x, y, z], 2).astype("f").ravel())
    i = np.arange(x.size, dtype=np.int32).reshape(x.shape)[:-1, :-1].ravel()
    loops = np.stack([i, i + 1, i + cols + 1, i + cols], 1).ravel()
    data.loops.add(len(loops))
    data.loops.foreach_set("vertex_index", loops)
    data.polygons.add(i.size)
    data.polygons.foreach_set("loop_start", np.arange(0, len(loops), 4, dtype=np.int32))
    data.polygons.foreach_set("use_smooth", np.ones(i.size, bool))
    data.update()
    if uv:
        a = data.uv_layers.new()
        a.data.foreach_set(
            "uv", np.stack(np.broadcast_arrays(*uv), 2).reshape(-1, 2)[loops].astype("f").ravel()
        )
    return obj(m, data)


def smooth_array(a, b, t):
    s = np.clip((t - a) / (b - a), 0, 1)
    return s * s * (3 - 2 * s)


def ocean(t, cam):
    a = 2 * np.sinh(np.linspace(-11.5, 11.5, 601))
    x, y = np.meshgrid(a, a)
    r = np.hypot(x, y - 0.94)
    z = (
        0.012 * np.sin(x * 1.77 + y * 0.68 + t) * np.cos(y * 2.7 - t)
        + 0.006 * np.sin(x * 6 + y * 4 + 2 * t)
    )
    if t < 23.7:
        z += 0.042 * np.sin(29 * r - 19 * t) * np.exp(-r * 1.23)
    if 26.4 <= t < 28:
        radial = np.hypot(x + cam[0], y + cam[1] - 4)
        z += 0.65 * np.sin(radial * 3 - 30 * t) * np.exp(
            -0.024 * (radial - 30 * (t - 26.4)) ** 2
        )
        ang = np.linspace(0, 2 * pi, 2049)[None, :]
        v = np.linspace(-1, 1, 96)[:, None]
        R = 6 + 19 * (t - 26.4) + v * 4 + np.sin(13 * ang) + 0.23 * np.sin(54 * ang + v * 3)
        Z = (
            (1 - v**2) ** 2
            * (
                1.18
                + 0.38 * np.sin(ang * 14)
                + 0.32 * np.cos(61 * ang + v * 5)
                + 0.14 * np.sin(137 * ang + v * 12)
            )
            - 0.18
        )
        surface("foam", R * np.cos(ang), 4 + R * np.sin(ang), Z)
    water = surface("water", x, y, z)
    water.location = (cam[0], cam[1], 0)
    wall(t)


def wall(t):
    x = 550 * np.sinh(np.linspace(-3.68, 3.68, 1561, dtype="f"))[None, :]
    u = np.linspace(0, 1, 451, dtype="f")[:, None]
    f = smooth(2, 9, t)
    swell = 0
    chop = 0
    for i in range(9):
        k = 2**i
        weight = f + (1 - f) * exp(-((k / 5) ** 2))
        swell += (
            weight
            * k**-0.77
            * np.sin(0.0083 * k * x + 0.3 * t + i * 5)
            * np.cos(0.002 * k * x + 0.06 * t)
        )
        chop += (
            weight
            * k**-0.79
            * np.sin(0.017 * k * x + u * 7 * k + 0.45 * t)
            * np.cos(0.007 * k * x - 11 * u * k + t * 0.37)
        )
    z = -7 + u * (460 + 547 * f + (125 - 84 * f) * swell) + u**6 * chop * 22
    y = surge(t) + 190 * np.sin(u * 3.37) + 38 * swell + chop * (16 + 15 * u**6) + 0.000009 * x * x
    y -= 66 * smooth_array(0.78, 1, u)
    z -= 105 * smooth_array(0.93, 1, u)
    if t > 21:
        floor = 108 - 78 * smooth(24.5, 26.4, t) - 240 * smooth(27, 32, t)
        y += smooth(21, 23.7, t) * np.logaddexp(0, (floor - y) / 10) * 10
    foot = smooth(20, 23.7, t) * (1 - smooth(28, 31, t))
    uv = (
        0.002
        + 0.995 * u
        + 0.008 * np.sin(6 * u + t) * np.sin(np.pi * u)
        + foot * 0.255 * (1 - u) * (1 - np.exp(-u * 135))
    )
    surface("wave", x, y, z, (0.39 + x / 3300 + 0.001 * chop, uv))
    if 26.4 <= t < 31:
        surface(
            "wave",
            -105 - 85 * u + 13 * chop - 2500 * smooth(28.5, 31, t) + 0.57 * x,
            -x,
            z,
            (0.67 + x / 1800 + 0.002 * chop, uv),
        )
    if t > 31:
        v = np.linspace(0, 1, 121)[:, None]
        ridge = (
            z[-1]
            + 52 * np.sin(v * 6) * np.exp(-v * 9)
            - v**1.55 * 1010
            + 25 * v * np.sin(x * 0.026 + v * 20)
        )
        surface(
            "wave",
            x,
            y[-1] + v * 2200,
            ridge,
            (0.39 + x / 3300 + 0.022 * np.sin(v * 20), 0.995 - 0.69 * v),
        )


def setup(t, cam):
    global M
    M = materials(t)
    random.seed(421)
    ocean(t, cam)
    sun = bpy.data.lights.new("Cloud break", "SUN")
    sun.angle = 0.19
    sun.energy = 2.8 - 2.2 * smooth(8, 24, t) + 3 * smooth(30, 33, t)
    obj("Cloud break", sun).rotation_euler = (0.48, -0.84, -0.3)
    shuttle(t)
    if t < 26.5:
        wreck(t)
    if 11.94 < t < 12.62:
        glove = obj("EVA wrist", None, (0.37, 94.27 + 0.36 * smooth(11.94, 12.44, t), 0.65))
        axis = Vector((0.56, -1, -0.31))
        rod("cloth", axis * 0.51, (0, 0, 0), 0.162, glove, 0.12, 64)
        for i in range(23):
            a = i * 0.017
            m = ["black", "steel", "black", "orange", "steel", "black"][i] if i < 6 else "cloth"
            rod(m, axis * a, axis * (a + 0.015), 0.134 + 0.068 * a + 0.002 * sin(i * 3), glove, n=64)
        box("black", (-0.038, 0.095, 0.04), (0.205, 0.24, 0.146), glove, (0.27, 0.12, 0.36), 0.06)
        box("white", (-0.043, 0.103, 0.103), (0.177, 0.17, 0.049), glove, (0.27, 0.12, 0.36), 0.019)
        for j in range(4):
            x = -0.146 + 0.049 * j
            for i in range(3):
                box(
                    "white" if i < 2 else "black",
                    (x - 0.021 * i, 0.219 + 0.059 * i - 0.012 * abs(j - 1), 0.09 - 0.017 * i * i),
                    (0.046, 0.079, 0.058),
                    glove,
                    (-0.39 * i, 0, 0.33),
                    0.016,
                )
        rod("black", (-0.106, 0.08, 0), (-0.228, 0.19, 0.01), 0.038, glove)


def shuttle(t):
    root = obj("Kestrel 09", None, (0, flight_y(t), height(t)))
    if t >= 26.4:
        lamp((6, 8, 10), (0.77, 0.92, 1), 12000 * (1 - smooth(27, 28, t)), 5, root)
        for dt in (-0.5, 0.5, 0):
            s = t + dt / 30
            root.location = (0, flight_y(s), height(s))
            root.rotation_euler = (
                -1.47 * smooth(26.45, 28.1, s) + 0.42 * smooth(32.3, 34, s),
                0.18 * sin(s * 2) * smooth(27, 29, s),
                0.38 * smooth(32, 34, s),
            )
            for prop in ("location", "rotation_euler"):
                root.keyframe_insert(prop, frame=round(t * 30) + 1 + dt)
    stations = [
        (-11, 0.86, -0.43, -0.22, -0.07),
        (-7, 2.9, -1, 0.09, 0.68),
        (-3, 3.6, -1.26, 0.26, 1.68),
        (1, 4.4, -1.35, 0.38, 1.86),
        (5, 5.3, -1.36, 0.2, 1.49),
        (7, 4.85, -1.29, 0.08, 1.19),
    ]

    def ring(y, w, k, s, h):
        return [
            (-w * 0.83, y, k),
            (w * 0.83, y, k),
            (w, y, s),
            (0.56 * w, y, h),
            (-0.56 * w, y, h),
            (-w, y, s),
        ]

    rings = [ring(*p) for p in stations]
    for a, b in zip(rings, rings[1:]):
        for i in range(6):
            v = np.array([a[i - 1], b[i - 1], b[i], a[i]])
            skin = (
                "steel"
                if i == 1
                else "glass"
                if a[0][1] in (-7, -3) and i in (3, 4, 5)
                else "white"
            )
            mesh(skin, v.tolist(), [(0, 1, 2, 3)], root)
            rod("steel", v[0], v[3], 0.036, root, n=6)
            for j in range(1, 5):
                k = j / 5
                rod(
                    "black",
                    v[0] * (1 - k) + v[1] * k,
                    v[3] * (1 - k) + v[2] * k,
                    0.012 if skin != "glass" else 0.036,
                    root,
                    n=5,
                )
    mesh("black", rings[0], [tuple(range(6))], root)
    for s in (-1, 1):
        if t > 26.4:
            lamp((s * 8, -3, -8), (0.76, 0.93, 1), 4900 - 4700 * smooth(32, 33.33, t), 4, root)
            for j in range(10):
                box("white", (s * 1.48, -2.6 + j * 0.81, -1.33 - 0.018 * j), (2.24, 0.77, 0.127), root, b=0.032)
                box("black", (s * 1.2, -2.6 + j * 0.81, -1.4 - 0.018 * j), (0.8, 0.24, 0.05), root, b=0.017)
        box("black", (s * 3.02, 6.94, 0), (3.14, 0.28, 2.3), root, b=0.16)
        for y, z, h in [(6.91, 1.12, 0.21), (6.91, -1.2, 0.26)]:
            box("white", (0, y, z), (4, 0.38, h), root, b=0.055)
        wing = [
            (s * x, y, z)
            for z in (-0.66, -0.21)
            for x, y in [(2.7, -5), (10.8, 5.9), (10.6, 7.3), (3.45, 6.4)]
        ]
        mesh("white", wing, QUADS, root, 0.095)
        for j in range(6):
            x = s * (5 + j * 0.85)
            rod("steel", (x, -1.7 + j * 1.15, -0.21), (x, 6.55 + j * 0.095, -0.21), 0.025, root, n=6)
        box("black", (s * 8, 6.8, -0.42), (4.8, 0.66, 0.47), root, (0, 0, s * 0.095), 0.08)
        box("ice", (s * 10.23, 7.08, -0.4), (0.56, 0.22, 0.12), root)
        fin = [
            (s * (x + 0.33 * z), y, z)
            for x in (5.25, 5.51)
            for y, z in [(1, -0.4), (6.9, -0.4), (7.27, 2.42), (6.2, 2.6)]
        ]
        mesh("white", fin, QUADS, root, 0.05)
        box("orange", (s * 6.13, 6.65, 2.33), (0.31, 1.23, 0.25), root, (0, s * 0.32, 0))
        x = s * 3.19
        for a, b, r, r2, m in [
            (-1, 4, 0.64, 1.46, "steel"),
            (4, 6.7, 1.53, 1.33, "white"),
            (6.7, 7.31, 1.34, 1.1, "black"),
            (7.31, 7.69, 1.13, 1.24, "steel"),
            (7.69, 7.72, 1.04, 0.98, "black"),
            (7.72, 7.75, 0.86, 0.86, "plasma"),
        ]:
            rod(m, (x, a, 0), (x, b, 0), r, root, r2, 32)
        for j in range(24):
            a = j * tau / 24
            box("steel", (x + 1.2 * sin(a), 7.23, 1.2 * cos(a)), (0.189, 0.86, 0.12), root, (0, a, 0), 0.025)
        if t >= 26.4:
            for j in range(9):
                r = 0.82 - j * 0.085
                rod(
                    "plasma",
                    (x, 7.74, 0),
                    (x + 0.06 * sin(4 * j), 9 + j * 1.28 + 0.46 * sin(t * 57 + j), 0),
                    r,
                    root,
                    0.04,
                )
            lamp((x, 8.6, 0), (0.16, 0.58, 1), 3600, 1, root)
        for y in (-4, 4.8):
            xx = s * (2 if y < 0 else 4.7)
            rod("steel", (xx, y, -0.38), (xx * 1.16, y + 0.66, -2.59), 0.132, root)
            rod("black", (xx * 0.83, y + 1, -0.61), (xx * 1.16, y + 0.66, -2.54), 0.11, root)
            box("black", (xx * 1.16, y + 0.66, -2.57), (0.82, 1.9, 0.27), root, b=0.09)
        box("steel", (s * 1.45, 5, 0), (0.12, 4.2, 2.31), root)
        for j in range(5):
            box("lamp", (s * 1.33, 6.99 - j * 0.8, 0), (0.067, 0.08, 1.92), root)
    box("black", (0, 2.86, 0), (3, 0.2, 2.28), root)
    box("lamp", (0, 3, 0.14), (1.1, 0.17, 1.62), root)
    box("steel", (0, 5, -1.11), (3, 4, 0.14), root)
    box("lamp", (0, 6.96, 1), (2.81, 0.31, 0.07), root)
    lamp((0, 6.68, 0.73), (1, 0.43, 0.14), 305, 0.68, root)
    ramp = obj("Airlock", None, (0, 7, -1.15), root)
    ramp.rotation_euler.x = -0.255 + 1.826 * smooth(24.02, 24.69, t)
    ramp.scale.y = 1 - 0.638 * smooth(23.91, 24.45, t)
    for j in range(3):
        box("white", (0, 1 + 2 * j, -0.236), (2.94, 1.92, 0.054), ramp, b=0.022)
    box("steel", (0, 3, -0.11), (3.22, 6, 0.22), ramp, b=0.06)
    for i in range(26):
        box("black", (0, 0.15 + i * 0.227, 0.012), (2.61, 0.105, 0.023), ramp)
    for s in (-1, 1):
        box("white", (s * 1.49, 3, 0.08), (0.23, 6, 0.2), ramp, b=0.05)
        for j in range(9):
            box("lamp", (s * 1.43, 0.32 + j * 0.67, 0.19), (0.08, 0.51, 0.021), ramp)
    if 24.8 <= t < 26.4:
        for child in root.children_recursive:
            child.hide_render = True
        canopy = obj("Canopy", None, (0, -3, 3.65))
        canopy.rotation_euler.x = radians(70)
        for s in (-1, 1):
            for i in range(3):
                rod("black", (s * (1.83 + i * 0.115), 2, -1.48), (s * (1.07 + i * 0.115), 2, 1.35), 0.085, canopy)
            rod("steel", (s * 1.73, 2, -1.48), (s * 0.97, 2, 1.35), 0.027, canopy)
            for j in range(7):
                box("ice" if j % 3 else "lamp", (s * (0.5 + j * 0.13), 1.86, -1.025), (0.071, 0.09, 0.022), canopy)
        box("black", (0, 2, -1.32), (5, 0.38, 0.57), canopy, b=0.12)
        box("black", (0, 2, 1.4), (5, 0.31, 0.31), canopy, b=0.08)


def wreck(t):
    wreck = obj("Telemetry array", None, (0, 95, 0))
    for _ in range(46):
        x = random.choice([-1, 1]) * random.uniform(1.32, 8)
        at = (x, random.uniform(0.3, 4.9), random.uniform(-0.48, 0.52))
        box(
            random.choice(["white", "steel", "black", "black"]),
            at,
            (random.uniform(0.21, 1.86), random.uniform(1, 4.7), random.uniform(0.12, 0.78)),
            wreck,
            [random.uniform(-0.99, 0.99) for _ in range(3)],
            0.04,
        )
    for j in range(7):
        for i in range(10 + j):

            def arch(k):
                return (-3 + 2.5 * cos(k * 0.24), 1 + j * 0.41, 0.13 + 2.54 * sin(k * 0.24) - 0.14 * j)

            rod("steel", arch(i), arch(i + 1), 0.076, wreck, n=6)
    rod("black", (-2, 1, 0), (-1.44, 1, 4.2), 0.09, wreck)
    rod("red", (-1.44, 1, 4.2), (-1.44, 1, 4.59), 0.21, wreck)
    lamp((-1.44, 0.65, 4.26), (1, 0.005, 0.001), 180 + 1750 * max(0, cos(t * 6)) ** 4, 0.24, wreck)
    if t > 12.62:
        return
    core = obj("Flight recorder", None, (0, -0.24, 0.38), wreck)
    core.rotation_euler = (0.21, -0.13, -0.29)
    case = box("case", (0, 0, 0), (1.11, 0.68, 0.67), core, b=0.061)
    case.modifiers[0].segments = 6
    for a in (-1, 1):
        for b in (-1, 1):
            for m, r, y, d, n in [
                ("black", 0.022, -0.339, -0.342, 32),
                ("steel", 0.017, -0.342, -0.344, 32),
                ("black", 0.008, -0.344, -0.345, 6),
            ]:
                rod(m, (a * 0.349, y, b * 0.252), (a * 0.349, d, b * 0.252), r, core, n=n)
    for s in (-1, 1):
        box("black", (0.44 * s, 0, 0), (0.109, 0.73, 0.736), core, b=0.03)
        box("lamp", (0.44 * s, -0.369, 0.04), (0.056, 0.015, 0.44), core)
        rod("steel", (0.32 * s, 0, 0.3), (0.32 * s, 0, 0.47), 0.044, core)
    rod("black", (-0.32, 0, 0.47), (0.32, 0, 0.47), 0.052, core)
    for j in range(6):
        box("white", (-0.32 + 0.13 * j, -0.342, -0.201), (0.062, 0.018, 0.156), core, (0, 0.45, 0))
    box("black", (0, -0.344, 0.064), (0.72, 0.032, 0.24), core)
    font = bpy.data.curves.new("Label", "FONT")
    font.body = "DATA CORE"
    font.size = 0.107
    font.align_x = "CENTER"
    font.materials.append(M["ice"])
    obj("Label", font, (0, -0.365, 0.024), core).rotation_euler.x = pi / 2
    lamp((0, -0.85, 0.39), (1, 0.19, 0.028), 26, 0.31, wreck)
