"""Procedural 3D world builder: stormy shallow ocean, 1,050m overhanging tsunami, mist, and spacecraft."""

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


def _vol_sphere(name, mat_name, loc, scale):
    """Smooth subdivided sphere for volumetric steam/spray clouds (zero hard edges)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(M[mat_name])
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def ocean(t, cam):
    # During liftoff (26.4..29.2s), center the dense hyperbolic mesh directly under the thruster crater (0, 4)
    # so the splash ring has ultra-fine 5cm vertex resolution (ZERO jagged polygon facets!).
    ox, oy = (0.0, 4.0) if (26.4 <= t < 29.5) else (cam[0], cam[1])
    a = 2 * np.sinh(np.linspace(-11.5, 11.5, 601))
    x, y = np.meshgrid(a, a)
    wx, wy = x + ox, y + oy

    # Stormy surging undertow: ocean chop intensifies and accelerates toward the approaching wall!
    storm = smooth(2.5, 22.0, t)
    drift = t * (1.4 + 4.2 * storm)
    z = (
        (0.014 + 0.095 * storm) * np.sin(wx * 0.48 + (wy - drift) * 0.62) * np.cos((wy - drift) * 0.85 - t * 0.9)
        + (0.010 + 0.055 * storm) * np.sin(wx * 1.65 - (wy - drift) * 1.15 + t * 2.1)
        + (0.005 + 0.025 * storm) * np.sin(wx * 4.2 + (wy - drift) * 3.1 - t * 3.4)
    )

    # Violent footstep splashing ripples while wading & sprinting
    if t < 23.4:
        r = np.hypot(x, y - 0.9)
        stride_amp = 0.045 + 0.055 * smooth(10.0, 21.0, t)
        z += stride_amp * np.sin(24 * r - 21 * t) * np.exp(-r * 0.88)

    # Physical circular blast crater & concentric shock ripples under liftoff thrusters (NO jagged donut!)
    if 26.4 <= t < 31.0:
        dt = t - 26.4
        radial = np.hypot(wx, wy - 4.0)
        fade = 1.0 - smooth(28.8, 31.0, t)
        # Smooth realistic concentric thruster crater & fine shock ripples (ZERO egg-carton bumps!)
        crater = -0.85 * np.exp(-((radial / (8.5 + 3.2 * dt)) ** 2)) * (1.0 - smooth(27.2, 29.0, t))
        ring_r = 9.0 + 18.0 * dt
        crown = 0.38 * np.exp(-((radial - ring_r) / (6.5 + 2.0 * dt)) ** 2)
        ripples = 0.22 * np.sin(radial * 2.8 - 28.0 * t) * np.exp(-0.022 * (radial - ring_r) ** 2)
        z += fade * (crater + crown + ripples)

        # Low billowing 3D volumetric steam/spray clouds tightly hugging the ocean crater!
        if dt < 3.0:
            grow = 1.0 + dt * 1.8
            _vol_sphere("BlastCloudCenter", "blast_vol", (0.0, 4.0, 1.2 + dt * 0.6), (14 * grow, 13 * grow, 3.8 + dt * 1.4))
            for k in range(6):
                ang = k * tau / 6.0 + 0.35
                rad_c = (8.0 + 10.5 * dt) * (0.90 + 0.12 * sin(k * 2.7))
                _vol_sphere(
                    f"BlastCloudRing_{k}",
                    "blast_vol",
                    (rad_c * cos(ang), 4.0 + rad_c * sin(ang), 1.4 + dt * 0.7),
                    (7.5 + 3.6 * dt, 7.5 + 3.6 * dt, 2.8 + 1.1 * dt),
                )

    water = surface("water", x, y, z)
    water.location = (ox, oy, 0)
    wall(t)


def wall(t):
    """Seamless 1,050m concave overhanging mega-wave with boiling surge apron and mist veils."""
    x = 580 * np.sinh(np.linspace(-3.6, 3.6, 1401, dtype="f"))[None, :]
    u = np.linspace(0, 1, 461, dtype="f")[:, None]

    # Act I (t < 4s): broad smooth dark monolithic ridge (NO spiky triangle paper-cutout teeth!)
    # Transitions organically into a towering, fiercely sculpted overhanging tsunami wall.
    develop = smooth(2.5, 11.5, t)
    close_detail = smooth(6.0, 18.0, t)

    # Broad monumental crest undulation (km-scale natural ocean swell)
    macro_ridge = (
        0.55 * np.sin(0.0014 * x + 0.08 * t)
        + 0.30 * np.cos(0.0031 * x - 0.11 * t + 1.2)
        + 0.15 * np.sin(0.0065 * x + 0.17 * t + 2.4)
    )

    # Medium & fine fluid face billows (activated smoothly as wave builds & approaches)
    billow = np.zeros_like(x)
    chop = np.zeros((u.shape[0], x.shape[1]), dtype="f")
    for i in range(6):
        k = 2**i
        w_dev = develop * (0.35 + 0.65 * close_detail) if i >= 2 else (0.25 + 0.75 * develop)
        billow += w_dev * (k**-0.92) * np.sin(0.0055 * k * x + 0.22 * t + i * 3.1) * np.cos(0.0021 * k * x - 0.07 * t)
        # Upward-scrolling vertical fluid surge ribs along the concave face
        chop += (
            w_dev
            * (k**-0.90)
            * np.sin(0.014 * k * x + (u * 5.5 - t * 0.12) * k + i * 1.7)
            * np.cos(0.006 * k * x - (u * 8.0 - t * 0.18) * k)
        )

    # Taper chop cleanly to 0 across the overhanging curl lip (100% silky hydrodynamic silhouette!)
    chop_taper = 1.0 - smooth_array(0.60, 0.90, u)
    # Total height climbs from 470m misty distant ridge -> 1,060m towering monster!
    peak_h = 470.0 + 590.0 * develop
    z = -2.2 + (u**0.92) * (peak_h + 72.0 * macro_ridge + 32.0 * billow) + (u**2.5) * chop * chop_taper * 11.0

    # Seamless concave profile:
    foot_sweep = (135.0 - 65.0 * smooth(19.0, 26.4, t)) * ((1.0 - u) ** 2.7)
    concave_belly = 115.0 * (np.maximum(0.0, np.sin(u * np.pi)) ** 1.25)
    curl_strength = 45.0 + 135.0 * smooth(5.0, 17.0, t)
    overhang = curl_strength * (smooth_array(0.58, 1.0, u) ** 1.55)
    lip_drop = (35.0 + 95.0 * smooth(5.0, 17.0, t)) * (smooth_array(0.86, 1.0, u) ** 1.85)
    z -= lip_drop

    y_core = surge(t)
    arc = 0.000008 * x * x
    y = y_core - foot_sweep + concave_belly - overhang + 24.0 * billow + chop * chop_taper * (9.0 + 9.0 * u**2.5) + arc

    uv_u = 0.35 + x / 3400.0 + 0.0018 * chop
    uv_v = np.clip(0.004 + 0.992 * u + 0.008 * np.sin(5.0 * u + t * 0.6) * np.sin(np.pi * u), 0.001, 0.999)
    surface("wave", x, y, z, (uv_u, uv_v))

    # Backside sloping deep dark ocean ridge (UV maps deep dark water 0.56 -> 0.22 so it NEVER looks like snow!)
    if t > 29.0:
        v = np.linspace(0, 1, 121, dtype="f")[:, None]
        ridge_z = (
            z[-1]
            + 38.0 * np.sin(v * 4.5) * np.exp(-v * 7.0)
            - (v**1.42) * 1050.0
            + 24.0 * v * np.sin(x * 0.018 + v * 14.0)
        )
        # Keep only narrow bright breaking foam right at the top ridge (v < 0.08), dark deep ocean down the backside!
        uv_back = np.clip(0.84 * np.exp(-v * 8.0) + 0.38 * (1.0 - np.exp(-v * 8.0)) - 0.14 * v, 0.20, 0.85)
        surface(
            "wave",
            x,
            y[-1] + v * 2600.0,
            ridge_z,
            (0.35 + x / 3400.0 + 0.015 * np.sin(v * 16.0), uv_back),
        )

    # -------------------- LAYERED 3D ATMOSPHERIC SEA-MIST & CREST SPINDRIFT VEILS --------------------
    if t < 26.2:
        xm = 560 * np.sinh(np.linspace(-3.2, 3.2, 241, dtype="f"))[None, :]
        um = np.linspace(0, 1, 36, dtype="f")[:, None]
        m_foot = y_core - (145.0 - 68.0 * smooth(19.0, 26.4, t))
        if t > 22.0 and t < 27.5:
            m_foot = max(m_foot, 54.0 - 14.0 * smooth(24.0, 26.4, t))
        m_turb = np.sin(xm * 0.015 + um * 4.5 + t * 0.7) * np.cos(xm * 0.008 - um * 3.0)
        for layer_idx, (y_off, h_max) in enumerate([(-20.0, 195.0), (14.0, 290.0)]):
            my = m_foot + y_off + um * 42.0 + 18.0 * m_turb + 0.000008 * xm * xm
            mz = -2.0 + um * (h_max * (0.65 + 0.35 * develop)) + 15.0 * m_turb * um
            surface("mist_veil", xm, my, mz, (xm / 1400.0 + layer_idx * 0.3, um))

        if t > 4.0:
            uc = um
            cy_base = y_core - curl_strength + 0.000008 * xm * xm
            cz_base = peak_h - lip_drop[-1, 0] + 55.0 * np.sin(0.0014 * xm + 0.08 * t)
            cy = cy_base - uc * 45.0 + uc * uc * 260.0 + 22.0 * m_turb
            cz = cz_base + np.maximum(0.0, np.sin(uc * np.pi)) * 95.0 - uc * 30.0 + 18.0 * m_turb
            surface("mist_veil", xm, cy, cz, (xm / 1200.0, uc))


def setup(t, cam):
    global M
    M = materials(t)
    random.seed(421)
    ocean(t, cam)

    # Dynamic storm sunlight: cold side-backlit sun plunges into dark eclipse under the overhanging wall,
    # then erupts into blinding high-altitude sunlight as the ship breaks over the 1,000m crest!
    eclipse = smooth(7.5, 23.5, t) * (1.0 - smooth(30.2, 32.6, t))
    breakout = smooth(30.6, 33.4, t)
    sun = bpy.data.lights.new("Cloud break", "SUN")
    sun.angle = 0.58 - 0.42 * breakout
    sun.color = (0.84, 0.92, 1.0)
    sun.energy = 2.6 - 1.95 * eclipse + 1.55 * breakout
    obj("Cloud break", sun).rotation_euler = (0.52, -0.78, -0.35)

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
        # Balanced electric-blue liftoff light illuminating steam clouds & hull without clipping white!
        lamp((0, 8.5, -2.5), (0.42, 0.76, 1.0), 14000 * (1.0 - smooth(27.6, 29.2, t)), 3.2, root)
        lamp((6, 6, 8), (0.76, 0.90, 1.0), 9500 * (1.0 - smooth(27.2, 28.5, t)), 4.5, root)
        for dt in (-0.5, 0.5, 0):
            s = t + dt / 30
            root.location = (0, flight_y(s), height(s))
            root.rotation_euler = (
                -1.48 * smooth(26.45, 28.15, s) + 0.44 * smooth(32.0, 34.0, s),
                0.16 * sin(s * 2.2) * smooth(27.0, 29.0, s),
                0.36 * smooth(31.8, 34.0, s),
            )
            for prop in ("location", "rotation_euler"):
                root.keyframe_insert(prop, frame=round(t * 30) + 1 + dt)

    stations = [
        (-11, 0.86, -0.43, -0.22, -0.07),
        (-7, 2.9, -1.0, 0.09, 0.68),
        (-3, 3.6, -1.26, 0.26, 1.68),
        (1, 4.4, -1.35, 0.38, 1.86),
        (5, 5.3, -1.36, 0.20, 1.49),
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
            # Dark ceramic thermal belly (i == 1), dark quartz cockpit canopy, weathered off-white hull
            skin = (
                "heatshield"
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
            lamp((s * 8, -3, -8), (0.76, 0.93, 1.0), 5500 - 5200 * smooth(31.8, 33.4, t), 4, root)
            # Sleek dark staggered heat-shield ceramic tiles on belly (NO bright white cardboard boxes!)
            for j in range(12):
                for col in (0.75, 1.95):
                    box(
                        "heatshield",
                        (s * col, -3.6 + j * 0.82, -1.35 - 0.014 * j),
                        (1.08, 0.76, 0.085),
                        root,
                        b=0.022,
                    )
        box("black", (s * 3.02, 6.94, 0), (3.14, 0.28, 2.3), root, b=0.16)
        for y, z, h in [(6.91, 1.12, 0.21), (6.91, -1.2, 0.26)]:
            box("steel", (0, y, z), (4.0, 0.38, h), root, b=0.055)
        wing = [
            (s * x, y, z)
            for z in (-0.66, -0.21)
            for x, y in [(2.7, -5), (10.8, 5.9), (10.6, 7.3), (3.45, 6.4)]
        ]
        mesh("white", wing, QUADS, root, 0.095)
        # Dark leading-edge thermal carbon strips on wings
        rod("black", (s * 2.75, -4.95, -0.44), (s * 10.75, 5.95, -0.44), 0.24, root, 0.18, 8)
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
        # Single cleanly feathered solid-core Mach-diamond rocket exhaust cone per nozzle!
        if t >= 26.4:
            rod("plume", (x, 7.72, 0), (x, 20.5 + 1.6 * sin(t * 42 + s), 0), 0.96, root, 0.12, 32)
            lamp((x, 9.2, 0), (0.30, 0.70, 1.0), 19000, 1.4, root)
        for y in (-4, 4.8):
            xx = s * (2 if y < 0 else 4.7)
            rod("steel", (xx, y, -0.38), (xx * 1.16, y + 0.66, -2.59), 0.132, root)
            rod("black", (xx * 0.83, y + 1, -0.61), (xx * 1.16, y + 0.66, -2.54), 0.11, root)
            box("black", (xx * 1.16, y + 0.66, -2.57), (0.82, 1.9, 0.27), root, b=0.09)

        # Gritty dark armored cargo bay walls + recessed industrial ribs & pulsing red hazard strobes!
        # (Replaces cozy bright white neon IKEA doorframe!)
        box("black", (s * 1.48, 5.0, 0), (0.16, 4.2, 2.34), root)
        for j in range(5):
            box("steel", (s * 1.38, 6.85 - j * 0.82, 0), (0.09, 0.12, 2.15), root, b=0.015)
        # Recessed narrow hazard strobe bar inside doorway frame
        box("strobe", (s * 1.34, 6.92, 0.55), (0.045, 0.055, 0.65), root)
        box("lamp", (s * 1.35, 5.2, 0.95), (0.045, 2.2, 0.055), root)

    box("black", (0, 2.86, 0), (3.0, 0.2, 2.28), root)
    box("steel", (0, 2.98, 0.14), (1.32, 0.14, 1.82), root, b=0.03)
    box("lamp", (0, 3.04, 0.14), (0.92, 0.08, 1.46), root)
    box("steel", (0, 5.0, -1.11), (3.0, 4.0, 0.14), root)
    box("black", (0, 5.0, 1.14), (3.0, 4.0, 0.14), root)
    # Recessed amber interior light & pulsing red crisis lamp (keeps top countdown HUD unobstructed!)
    lamp((0, 6.1, 0.65), (1.0, 0.36, 0.08), 260, 0.55, root)
    if t > 18.0:
        strobe_e = 60.0 + 380.0 * (max(0.0, sin(t * 9.5)) ** 4)
        lamp((0, 6.75, 0.88), (1.0, 0.08, 0.02), strobe_e, 0.35, root)

    ramp = obj("Airlock", None, (0, 7.0, -1.15), root)
    ramp.rotation_euler.x = -0.255 + 1.826 * smooth(24.02, 24.72, t)
    ramp.scale.y = 1.0 - 0.638 * smooth(23.91, 24.48, t)
    for j in range(3):
        box("heatshield", (0, 1 + 2 * j, -0.236), (2.94, 1.92, 0.054), ramp, b=0.022)
    box("steel", (0, 3, -0.11), (3.22, 6, 0.22), ramp, b=0.06)
    for i in range(26):
        box("black", (0, 0.15 + i * 0.227, 0.012), (2.61, 0.105, 0.023), ramp)
    for s in (-1, 1):
        box("steel", (s * 1.49, 3, 0.08), (0.23, 6, 0.2), ramp, b=0.05)
        for j in range(8):
            box("lamp", (s * 1.43, 0.42 + j * 0.72, 0.19), (0.05, 0.34, 0.018), ramp)

    if 24.85 <= t < 26.4:
        for child in root.children_recursive:
            child.hide_render = True
        canopy = obj("Canopy", None, (0, -3.0, 3.65))
        canopy.rotation_euler.x = radians(62)
        for s in (-1, 1):
            for i in range(3):
                rod("black", (s * (1.83 + i * 0.115), 2, -1.48), (s * (1.07 + i * 0.115), 2, 1.35), 0.085, canopy)
            rod("steel", (s * 1.73, 2, -1.48), (s * 0.97, 2, 1.35), 0.027, canopy)
            for j in range(7):
                box("strobe" if j % 3 == 0 else "ice", (s * (0.5 + j * 0.13), 1.86, -1.025), (0.071, 0.09, 0.022), canopy)
        box("black", (0, 2, -1.32), (5, 0.38, 0.57), canopy, b=0.12)
        box("black", (0, 2, 1.4), (5, 0.31, 0.31), canopy, b=0.08)
        # Red cockpit emergency warning glow on the dark armored canopy frame
        lamp((0, 1.2, -0.6), (1.0, 0.12, 0.03), 18.0, 0.4, canopy)


def wreck(t):
    wreck_o = obj("Telemetry array", None, (0, 95, 0))
    for _ in range(46):
        x = random.choice([-1, 1]) * random.uniform(1.32, 8)
        at = (x, random.uniform(0.3, 4.9), random.uniform(-0.48, 0.52))
        box(
            random.choice(["white", "steel", "black", "black"]),
            at,
            (random.uniform(0.21, 1.86), random.uniform(1, 4.7), random.uniform(0.12, 0.78)),
            wreck_o,
            [random.uniform(-0.99, 0.99) for _ in range(3)],
            0.04,
        )
    for j in range(7):
        for i in range(10 + j):
            def arch(k):
                return (-3 + 2.5 * cos(k * 0.24), 1 + j * 0.41, 0.13 + 2.54 * sin(k * 0.24) - 0.14 * j)
            rod("steel", arch(i), arch(i + 1), 0.076, wreck_o, n=6)
    rod("black", (-2, 1, 0), (-1.44, 1, 4.2), 0.09, wreck_o)
    rod("red", (-1.44, 1, 4.2), (-1.44, 1, 4.59), 0.21, wreck_o)
    lamp((-1.44, 0.65, 4.26), (1, 0.005, 0.001), 220 + 2100 * max(0, cos(t * 6)) ** 4, 0.24, wreck_o)
    if t > 12.62:
        return
    core = obj("Flight recorder", None, (0, -0.24, 0.38), wreck_o)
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
    lamp((0, -0.85, 0.39), (1, 0.19, 0.028), 26, 0.31, wreck_o)
