"""Procedural 3D worlds: Gargantua black hole, Endurance station, Ranger pod, cockpit, and 5D Tesseract."""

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


def mesh(m, verts, faces, parent=None, bevel=0.0, smooth_shade=False):
    data = bpy.data.meshes.new(m)
    data.from_pydata(verts, [], faces)
    data.materials.append(M[m])
    data.update()
    if smooth_shade:
        for p in data.polygons:
            p.use_smooth = True
    o = obj(m, data, parent=parent)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    return o


QUADS = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, at, size, parent=None, rot=(0, 0, 0), b=0.0):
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
    if d.length < 1e-6:
        return None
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
    o = mesh(m, verts, faces, parent, smooth_shade=True)
    o.location = a
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def lamp(at, color, energy, r, parent=None):
    l = bpy.data.lights.new("Light", "POINT")
    l.energy = energy
    l.color = color
    l.shadow_soft_size = r
    return obj("Light", l, at, parent)


def surface(m, x, y, z, uv=None, parent=None):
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
    return obj(m, data, parent=parent)


def _sphere(name, mat_name, radius, loc=(0, 0, 0), seg=72, rings=48, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.parent = parent
    o.data.materials.append(M[mat_name])
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def _torus_ring(name, mat_name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), seg=128, parent=None):
    """Build a crisp procedural glowing ring without requiring mesh_extra_objects."""
    th = np.linspace(0, 2 * pi, seg + 1, dtype="f")[None, :]
    ph = np.linspace(0, 2 * pi, 17, dtype="f")[:, None]
    rr = major_r + minor_r * np.cos(ph)
    x = rr * np.cos(th)
    y = rr * np.sin(th)
    z = minor_r * np.sin(ph) * np.ones_like(th)
    o = surface(mat_name, x, y, z, parent=parent)
    o.name = name
    o.location = loc
    o.rotation_euler = rot
    return o


# ==============================================================================
# GARGANTUA BLACK HOLE + SEAMLESS 360-DEG EINSTEIN LENSING HALO
# ==============================================================================
def build_black_hole(t, cam):
    # Shot 6 (23.6s - 24.3s): Haunting vacuum silence — collapsing relativistic blue-white Einstein ring!
    if 23.6 <= t < 24.3:
        u = (t - 23.6) / 0.70
        r_ring = 32.0 * ((1.0 - u) ** 2.1) + 0.30
        minor = max(0.06, 0.22 * (1.0 - u) + 0.08)
        # Razor-sharp inner blue-white photon circle concentric inside soft plasma halo (ZERO double-ring slit!)
        _torus_ring("HorizonCoreRing", "ring_core", r_ring, minor, (0, 0, 0), (pi / 2, 0, 0), 144)
        _torus_ring("HorizonHaloRing", "collapse_halo", r_ring, minor * 4.4, (0, 0, 0), (pi / 2, 0, 0), 144)
        # Curved tangentially stretched Hubble/Einstein lensing star arcs orbiting outside the collapsing ring!
        rng = random.Random(236)
        for i in range(18):
            a0 = rng.uniform(0, tau) + u * rng.uniform(-0.6, 0.6)
            arc_r = r_ring * rng.uniform(1.18, 1.58)
            span = rng.uniform(0.10, 0.30)
            rad_s = 0.024 + 0.032 * (1.0 - u)
            for k in range(4):
                ak0 = a0 + span * (k / 4.0)
                ak1 = a0 + span * ((k + 1) / 4.0)
                rod(
                    "collapse_halo",
                    (arc_r * cos(ak0), 0.0, arc_r * sin(ak0)),
                    (arc_r * cos(ak1), 0.0, arc_r * sin(ak1)),
                    rad_s,
                    n=6,
                )
        return

    bh_root = obj("Gargantua", None, (0, 0, 0))

    # 1. Pure pitch-black Event Horizon sphere (100% pure velvet shadow!)
    _sphere("EventHorizonCore", "event_horizon", R_EH, seg=80, rings=52, parent=bh_root)

    # 2. Tilted Multi-Sheet Luminous Equatorial Accretion Disk slicing cleanly IN FRONT of the black hole!
    disk_root = obj("AccretionDisk", None, (0, 0, 0), bh_root)
    disk_root.rotation_euler = (radians(5.0), radians(-4.5), 0.0)

    th = np.linspace(0, 2 * pi, 209, dtype="f")[None, :]
    rv = np.linspace(0, 1, 84, dtype="f")[:, None]
    r_grid = 132.0 + (rv**1.20) * 610.0  # 132 -> 742

    for idx, (z_off, mat_key, amp) in enumerate([
        (0.0, "disk_main", 1.8),
        (3.6, "disk_layer", 2.8),
        (-3.6, "disk_layer", 2.8),
    ]):
        wobble = amp * np.sin(th * 3.0 + rv * 9.0 - t * 0.85 + idx * 1.6) * np.sin(rv * pi)
        x = r_grid * np.cos(th)
        y = r_grid * np.sin(th)
        z = z_off + wobble
        surface(mat_key, x, y, z, (th / (2 * pi) + idx * 0.19, rv), parent=disk_root)

    # 3. Seamless 360-deg Camera-Azimuth-Aligned Einstein Gravitational Lensing Crown!
    # Single continuous closed loop (0..2*pi) seated behind the black shadow limb -> ZERO tabs, ZERO seams!
    cam_az = atan2(cam[0], -cam[1])
    halo_root = obj("EinsteinHalos", None, (0, 0, 0), bh_root)
    halo_root.rotation_euler = (0.0, radians(-4.5), -cam_az)

    th_h = np.linspace(0.0, 2 * pi, 209, dtype="f")[None, :]
    rv_h = np.linspace(0, 1, 64, dtype="f")[:, None]
    # Smooth asymmetric vertical lensing crown: sweeping tall (~225) over top, graceful (~115) cradling bottom!
    top_weight = 0.5 + 0.5 * np.sin(th_h)  # 1 at top (+Z), 0 at bottom (-Z), smooth cosine transition!
    arch_span = 112.0 + 118.0 * (top_weight**1.15)
    r_h = (R_EH - 3.0) + (rv_h**1.15) * arch_span
    xh = r_h * np.cos(th_h)
    zh = r_h * np.sin(th_h)
    # Curve slightly rearward (+Y) away from the Event Horizon so front equatorial disk passes cleanly in front!
    yh = 14.0 + 20.0 * np.abs(np.sin(th_h)) + 16.0 * rv_h
    # Soft-feathered golden Photon Corona annulus behind the shadow limb (ZERO hard line, ZERO front overlap!)
    rv_c = np.linspace(0, 1, 24, dtype="f")[:, None]
    r_c = (R_EH - 1.5) + rv_c * 16.5
    xc = r_c * np.cos(th_h)
    zc = r_c * np.sin(th_h)
    yc = np.full_like(xc, 6.0)
    surface("photon_ring", xc, yc, zc, (th_h / (2 * pi), rv_c), parent=halo_root)

    surface("disk_halo", xh, yh, zh, (th_h / (2 * pi) + 0.35, rv_h), parent=halo_root)
    # Secondary fainter wispy outer halo for volumetric atmospheric glow
    surface("disk_layer", xh * 1.02, yh + 16.0, zh * 1.02, (th_h / (2 * pi) + 0.62, rv_h), parent=halo_root)

    # Calibrated warm golden directional key light cast from Gargantua onto Endurance station & Ranger pod
    key = bpy.data.lights.new("AccretionKey", "SUN")
    key.color = (1.0, 0.80, 0.50)
    key.energy = 4.2 + 2.6 * smooth(11.0, 21.5, t)
    key.angle = 0.18
    kobj = obj("AccretionKey", key)
    kobj.rotation_euler = (radians(-82.0), radians(8.0), radians(12.0))

    # Crisp cool cosmic rim fill + gentle warm bounce on spacecraft facing camera
    fill = bpy.data.lights.new("StarFill", "SUN")
    fill.color = (0.72, 0.80, 0.96)
    fill.energy = 0.82
    fill.angle = 0.75
    fobj = obj("StarFill", fill)
    fobj.rotation_euler = (radians(58.0), radians(-22.0), radians(162.0))


# ==============================================================================
# ENDURANCE RING STATION (ACT I HERO SILHOUETTE & DETACHMENT)
# ==============================================================================
def build_station(t):
    if t > 11.5:
        return
    st_loc = (-118.0, -720.0 + 14.0 * t, 42.0 - 0.9 * t)
    st = obj("EnduranceStation", None, st_loc)
    st.rotation_euler = (radians(24.0 + t * 1.4), radians(-18.0 + t * 0.9), radians(t * 9.5))

    ring_r = 18.0
    for i in range(12):
        a = i * tau / 12.0
        nx = ring_r * cos(a)
        nz = ring_r * sin(a)
        mod = obj(f"Mod_{i}", None, (nx, 0.0, nz), st)
        mod.rotation_euler = (0.0, -a, 0.0)
        box("hull", (0, 0, 0), (3.8, 4.6, 5.2), mod, b=0.14)
        box("gold_foil", (0, 0, 0), (4.05, 1.4, 3.6), mod, b=0.06)
        box("titanium", (0, 0, 2.75), (2.4, 2.6, 0.65), mod, b=0.05)
        box("titanium", (0, 0, -2.75), (2.4, 2.6, 0.65), mod, b=0.05)
        # Recessed dark carbon docking ribs
        box("carbon", (0, -2.32, 0), (3.4, 0.12, 0.25), mod)
        if i % 2 == 0:
            box("porthole", (0, -2.36, 0.55), (1.1, 0.06, 0.42), mod)
            box("porthole", (0, -2.36, -0.55), (0.75, 0.06, 0.36), mod)
        a2 = (i + 1) * tau / 12.0
        rod("titanium", (nx, 0, nz), (ring_r * cos(a2), 0, ring_r * sin(a2)), 0.78, st, n=12)

    rod("hull", (0, -6.5, 0), (0, 6.5, 0), 2.8, st, 2.8, 24)
    rod("gold_foil", (0, -3.2, 0), (0, 3.2, 0), 3.05, st, 3.05, 24)
    rod("titanium", (0, -8.5, 0), (0, 8.5, 0), 1.45, st, 1.45, 16)
    for k in range(4):
        ak = k * pi / 2.0 + 0.26
        rod("titanium", (0, 0, 0), (ring_r * cos(ak), 0, ring_r * sin(ak)), 0.48, st, n=10)
        rod("carbon", (0, 1.4, 0), (ring_r * cos(ak), 1.4, ring_r * sin(ak)), 0.22, st, n=8)
    lamp((0, -7.8, 0), (1.0, 0.72, 0.35), 260.0, 1.2, st)


# ==============================================================================
# RANGER ORBITAL DROP POD (EXTERIOR SHOTS 2 & 4)
# ==============================================================================
def build_ranger(t):
    if not (5.4 <= t < 11.1 or 17.4 <= t < 21.6):
        return

    p0 = Vector(pod_pos(t))
    p1 = Vector(pod_pos(t + 0.06))
    vel = (p1 - p0).normalized()
    root = obj("RangerPod", None, p0)
    quat = vel.to_track_quat("Y", "Z")
    eul = quat.to_euler()
    root.rotation_euler = (eul.x, eul.y + radians(18.0 * sin(t * 0.9)), eul.z)

    stations = [
        (5.5, 0.42, -0.22, -0.05, 0.08),
        (3.3, 1.52, -0.52, 0.08, 0.48),
        (0.5, 2.28, -0.68, 0.16, 0.96),
        (-2.2, 2.78, -0.72, 0.12, 0.90),
        (-4.3, 2.58, -0.66, 0.05, 0.74),
    ]

    def ring_pts(y, w, k, s, h):
        return [
            (-w * 0.80, y, k),
            (w * 0.80, y, k),
            (w, y, s),
            (0.54 * w, y, h),
            (-0.54 * w, y, h),
            (-w, y, s),
        ]

    rings = [ring_pts(*st) for st in stations]
    for idx, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(6):
            v = np.array([a[i - 1], b[i - 1], b[i], a[i]])
            if idx == 0 and t >= 17.4:
                skin = "hot_nose"
            elif i == 1:
                skin = "heatshield"
            elif idx in (1, 2) and i in (3, 4, 5):
                skin = "glass"
            else:
                skin = "hull"
            mesh(skin, v.tolist(), [(0, 1, 2, 3)], root)
            rod("carbon", v[0], v[3], 0.032, root, n=6)

    # Nose tip cap & dorsal spine equipment bay
    mesh("hot_nose" if t >= 17.4 else "heatshield", rings[0], [tuple(range(6))], root)
    box("titanium", (0, -1.8, 0.92), (1.3, 2.6, 0.24), root, b=0.04)
    box("gold_foil", (0, -2.2, 1.05), (0.85, 1.2, 0.06), root, b=0.01)
    # Cockpit armored windshield mullion ribs on exterior
    for s in (-1, 1):
        rod("carbon", (s * 0.45, 3.1, 0.48), (s * 0.65, 0.6, 0.98), 0.045, root, n=8)

    # Swept delta wings, dark carbon thermal edges, twin ion engines, RCS pods
    for s in (-1, 1):
        wing = [
            (s * x, y, z)
            for z in (-0.36, -0.08)
            for x, y in [(1.5, 2.8), (5.5, -3.2), (5.3, -4.15), (2.1, -3.65)]
        ]
        mesh("hull", wing, QUADS, root, 0.04)
        rod("hot_nose" if t >= 17.4 else "carbon", (s * 1.55, 2.75, -0.22), (s * 5.45, -3.25, -0.22), 0.14, root, 0.11, 8)
        # Winglet fin & gold Kapton thermal strip
        box("titanium", (s * 5.35, -3.65, 0.22), (0.14, 1.0, 0.72), root, (0, s * 0.22, 0), b=0.02)
        box("gold_foil", (s * 1.72, -2.5, 0.42), (0.88, 1.45, 0.10), root, b=0.02)
        # Twin rear main engines with sapphire ion core + fiery outer exhaust cone
        ex = s * 1.38
        rod("titanium", (ex, -2.6, -0.05), (ex, -4.40, -0.05), 0.58, root, 0.66, 24)
        rod("carbon", (ex, -4.40, -0.05), (ex, -4.60, -0.05), 0.52, root, 0.46, 20)
        rod("rcs", (ex, -4.55, -0.05), (ex, -7.5 - 2.8 * smooth(17.4, 21.0, t), -0.05), 0.34, root, 0.04, 16)

    # Cold-gas RCS bursts during station detachment (t = 5.6..8.4s)
    if 5.6 <= t <= 8.4:
        rcs_pulse = max(0.0, sin(t * 7.5))
        if rcs_pulse > 0.22:
            for s in (-1, 1):
                rod("rcs", (s * 1.6, 2.4, 0.2), (s * (1.6 + 3.0 * rcs_pulse), 2.4, 0.2 + 1.5 * rcs_pulse), 0.07, root, 0.26, 12)

    # Fine incandescent ember friction sparks streaming off nose during Shot 4 (t = 17.4..21.6s)!
    if t >= 17.4:
        rng = random.Random(int(t * 30) + 99)
        lamp((0, 5.2, 0.4), (1.0, 0.40, 0.06), 3600.0, 1.2, root)
        for _ in range(44):
            sx = rng.uniform(-4.0, 4.0)
            sz = rng.uniform(-1.3, 1.8)
            sy = rng.uniform(4.2, -16.0)
            slen = rng.uniform(1.2, 4.2)
            rod("spark", (sx, sy, sz), (sx * 1.08, sy - slen, sz * 1.08), rng.uniform(0.012, 0.032), root, 0.004, 6)


# ==============================================================================
# ARMORED COCKPIT INTERIOR (MOODY TACTICAL POV SHOTS 3 & 5)
# ==============================================================================
def build_cockpit(t, cam_obj):
    if not (11.0 <= t < 17.5 or 21.5 <= t < 23.6):
        return
    # Blender camera local space: +X = right, +Y = up, -Z = forward
    cp = obj("CockpitFrame", None, (0, 0, 0), cam_obj)

    for s in (-1, 1):
        # Armored dark carbon-titanium A-pillars framing Gargantua
        rod("carbon", (s * 0.72, -0.58, -1.05), (s * 0.44, 0.56, -0.96), 0.048, cp, 0.042, 12)
        rod("titanium", (s * 0.67, -0.58, -1.03), (s * 0.40, 0.56, -0.94), 0.015, cp, 0.013, 10)
        # Outer B-pillars
        rod("carbon", (s * 1.24, -0.55, -0.82), (s * 0.94, 0.58, -0.78), 0.056, cp, 0.048, 12)
        # Overhead grab rail & slim crimson warning light bar
        rod("titanium", (s * 0.34, 0.50, -0.90), (s * 0.62, 0.50, -0.84), 0.012, cp, n=10)
        box("alarm_red", (s * 0.55, 0.46, -0.91), (0.12, 0.013, 0.012), cp, (0, 0, -s * 0.14))

    # Deep dark matte upper brow & sculpted glare-shield console
    box("carbon", (0, 0.57, -0.92), (2.3, 0.15, 0.26), cp, b=0.02)
    box("carbon", (0, -0.50, -0.96), (2.4, 0.26, 0.36), cp, (radians(14), 0, 0), b=0.03)
    box("titanium", (0, -0.375, -0.98), (1.38, 0.024, 0.24), cp, (radians(12), 0, 0), b=0.008)

    # Sleek recessed MFD bezel frames & slim aerospace status LEDs (NO bulky bright Lego squares!)
    for s in (-1, 1):
        box("carbon", (s * 0.44, -0.365, -0.91), (0.34, 0.024, 0.08), cp, (radians(18), 0, 0), b=0.004)
        box("hud_cyan" if t < 15.0 else "hud_amber", (s * 0.44, -0.352, -0.915), (0.28, 0.004, 0.009), cp, (radians(18), 0, 0))
    for i in range(12):
        bx = -0.26 + i * 0.047
        is_red = (i in (0, 1, 10, 11)) or (t > 14.5 and i % 3 == 0)
        mat_btn = "alarm_red" if is_red else ("hud_amber" if t > 15.5 else "hud_cyan")
        box("carbon", (bx, -0.362, -0.905), (0.030, 0.014, 0.026), cp, (radians(20), 0, 0))
        box(mat_btn, (bx, -0.354, -0.902), (0.022, 0.005, 0.008), cp, (radians(20), 0, 0))

    # Dramatic pulsing crimson alarm spill + restrained warm golden reflection from Gargantua
    crisis = smooth(11.5, 16.5, t)
    strobe_e = 3.5 + 18.0 * crisis * (max(0.0, sin(t * 11.5)) ** 4)
    lamp((0.0, 0.35, -0.55), (1.0, 0.04, 0.01), strobe_e, 0.22, cp)
    lamp((0.0, -0.18, -1.45), (1.0, 0.62, 0.24), 4.2, 0.35, cp)

    # Fine hot orange electrical sparks bursting during extreme tidal shear (t > 16.0s & 21.5..23.6s)
    if t > 16.0 or t >= 21.5:
        rng = random.Random(int(t * 30) + 555)
        n_sparks = 14 if t < 21.5 else 24
        for _ in range(n_sparks):
            side = rng.choice([-1, 1])
            px = side * rng.uniform(0.36, 0.88)
            py = rng.uniform(-0.34, 0.42)
            pz = rng.uniform(-0.98, -0.78)
            rod(
                "spark",
                (px, py, pz),
                (px - side * rng.uniform(0.04, 0.14), py - rng.uniform(0.03, 0.11), pz + rng.uniform(0.02, 0.06)),
                0.0020,
                cp,
                0.0005,
                5,
            )


# ==============================================================================
# DEADLY INDUSTRIAL TIDAL DEBRIS FIELD (TUMBLING PAST WINDSHIELD IN ACT II!)
# ==============================================================================
def build_tidal_debris(t, cam):
    if not (10.8 <= t < 23.5):
        return
    rng = random.Random(404)
    # 68 dark weathered industrial station wreckage shards, twisted trusses, gold foil & hot embers!
    for i in range(68):
        by = rng.uniform(-465.0, -145.0)
        bx = path(by, (-465, -52), (-260, -15), (-145, 0)) + rng.uniform(-24.0, 24.0)
        bz = path(by, (-465, 26), (-260, 16), (-145, 3)) + rng.uniform(-16.0, 16.0)
        speed = rng.uniform(4.5, 14.5)
        py = by + (t - 11.0) * speed
        px = bx + sin(t * 0.7 + i) * 1.8
        pz = bz + cos(t * 0.6 + i) * 1.4
        if (Vector((px, py, pz)) - Vector(cam)).length < 4.8:
            px += 5.8 if px >= cam[0] else -5.8
        kind = i % 4
        rot = (t * rng.uniform(-2.4, 2.4) + i, t * rng.uniform(-2.1, 2.1), t * rng.uniform(-1.8, 1.8))
        if kind == 0:
            # Torn crumpled gold Kapton thermal foil
            box("gold_foil", (px, py, pz), (rng.uniform(0.9, 2.6), rng.uniform(0.4, 1.4), 0.04), rot=rot, b=0.01)
        elif kind == 1:
            # Dark charred carbon-ceramic heatshield panel shard
            box("heatshield", (px, py, pz), (rng.uniform(1.2, 3.2), rng.uniform(0.5, 1.8), 0.16), rot=rot, b=0.03)
        elif kind == 2:
            # Twisted dark gunmetal titanium station truss
            box("titanium", (px, py, pz), (0.24, rng.uniform(3.0, 6.8), 0.26), rot=rot, b=0.02)
        else:
            # Ultra-thin glowing fiery plasma ember streak
            box("spark", (px, py, pz), (0.06, rng.uniform(1.6, 4.2), 0.06), rot=rot)


# ==============================================================================
# ACT III: CATHEDRAL-SCALE 5D GOLDEN TESSERACT & SINGULARITY ASTROLABE (t >= 24.3s)
# ==============================================================================
def build_tesseract(t, cam):
    tess = obj("Tesseract5D", None, (0, 0, 0))

    xs = [-72.0, -48.0, -24.0, -12.0, 12.0, 24.0, 48.0, 72.0]
    zs = [-72.0, -48.0, -24.0, -12.0, 12.0, 24.0, 48.0, 72.0]
    y_start = -40.0
    y_end = 520.0
    y_mid = 0.5 * (y_start + y_end)
    y_len = y_end - y_start

    # 1. Longitudinal infinite dark-obsidian columns + pulsing golden timeline strands!
    for ix, x in enumerate(xs):
        for iz, z in enumerate(zs):
            dist_c = hypot(x, z)
            if dist_c > 88.0:
                continue
            thick = 0.85 if abs(x) == 12.0 or abs(z) == 12.0 else 1.25
            box("tess_dark", (x, y_mid, z), (thick, y_len, thick), tess)
            s_off = (thick * 0.52) * (-1.0 if x > 0 else 1.0)
            box("tess_gold", (x + s_off, y_mid, z), (0.14, y_len, thick * 0.65), tess)
            box("tess_strand", (x + s_off * 1.18, y_mid, z), (0.065, y_len, 0.18), tess)
            if abs(x) <= 24.0 and abs(z) <= 24.0:
                for k in (-1, 1):
                    box("tess_strand", (x + s_off * 1.35, y_mid, z + k * 0.85), (0.036, y_len, 0.036), tess)

    # 2. Transverse hypercube cathedral vaulting + subtle vertical 5D memory-strata light curtains!
    for iy in range(20):
        y = -16.0 + iy * 28.0
        for z in (-48.0, -24.0, -12.0, 12.0, 24.0, 48.0):
            box("tess_dark", (0.0, y, z), (150.0, 0.90, 0.90), tess)
            if abs(z) <= 24.0:
                box("tess_strand", (0.0, y - 0.52, z), (150.0, 0.055, 0.12), tess)
        for x in (-48.0, -24.0, -12.0, 12.0, 24.0, 48.0):
            box("tess_dark", (x, y, 0.0), (0.90, 0.90, 150.0), tess)
            if abs(x) <= 24.0:
                box("tess_gold", (x, y - 0.52, 0.0), (0.16, 0.08, 150.0), tess)
        # Translucent 5D timeline strata curtains inside outer left/right bays (signature Interstellar library depth!)
        if iy % 2 == 1:
            box("tess_curtain", (-24.0, y + 14.0, 0.0), (0.04, 24.0, 60.0), tess)
            box("tess_curtain", (24.0, y + 14.0, 0.0), (0.04, 24.0, 60.0), tess)
        if iy % 2 == 0:
            box("tess_cyan", (-12.0, y + 14.0, 0.0), (0.018, 0.018, 110.0), tess)
            box("tess_cyan", (12.0, y + 14.0, 0.0), (0.018, 0.018, 110.0), tess)
            box("tess_cyan", (0.0, y + 14.0, 12.0), (110.0, 0.018, 0.018), tess)
            box("tess_cyan", (0.0, y + 14.0, -12.0), (110.0, 0.018, 0.018), tess)

    # 3. Drifting golden dust motes illuminated in cathedral shafts
    rng = random.Random(777)
    for i in range(280):
        dx = rng.uniform(-34.0, 34.0)
        dy = rng.uniform(max(-10.0, cam[1] - 10.0), min(480.0, cam[1] + 220.0))
        dz = rng.uniform(-34.0, 34.0)
        sz = rng.uniform(0.04, 0.13)
        box("dust", (dx + sin(t + i) * 0.4, dy, dz + cos(t * 0.8 + i) * 0.4), (sz, sz, sz), tess)

    # 4. Crisp Majestic Nested Rotating Golden Singularity Astrolabe Core at (0, 485, 0)!
    core_loc = (0.0, 485.0, 0.0)
    _torus_ring("SingRing1", "singularity", 22.0, 0.52, core_loc, (pi / 2, t * 0.45, 0.0), 128, tess)
    _torus_ring("SingRing2", "singularity", 15.2, 0.34, core_loc, (pi / 2 + 0.38 * sin(t * 0.6), -t * 0.65, 0.42), 96, tess)
    _torus_ring("SingRing3", "tess_cyan", 9.6, 0.18, core_loc, (pi / 2 - 0.42, t * 0.9, -0.52), 96, tess)
    _sphere("SingCoreOrb", "singularity", 2.2, core_loc, 48, 32, tess)

    # 5. Calibrated volumetric cathedral key lights (gorgeous god-rays WITHOUT blowing out Singularity rings!)
    lamp((0.0, 468.0, 0.0), (1.0, 0.78, 0.40), 210000.0, 10.0, tess)
    for ly, en in [(40.0, 20000.0), (135.0, 32000.0), (245.0, 44000.0), (355.0, 58000.0)]:
        lamp((0.0, ly, 0.0), (1.0, 0.68, 0.28), en, 8.0, tess)


def setup(t, cam_obj):
    global M
    M = materials(t)
    cam = cam_obj.location
    if t < 24.3:
        build_black_hole(t, cam)
        build_station(t)
        build_ranger(t)
        build_tidal_debris(t, cam)
        build_cockpit(t, cam_obj)
    else:
        build_tesseract(t, cam)
