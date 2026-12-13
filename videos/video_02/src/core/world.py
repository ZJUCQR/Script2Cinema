"""A single 1:1 hall. UVs in metres travel with the castings."""

import bpy
import random
from math import radians
from mathutils import Vector
from src.core import shaders as sh
from src.core.timeline import (
    ROWS,
    ease,
    monolith_z,
    ripple_amp,
    sun_state,
    louver_angle,
)


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    data.materials.append(mat)
    return o


def block(p, size, mat, bevel=0.022, name="Formwork"):
    a, b, c = (d / 2 for d in size)
    verts = [
        (x, y, z) for z in (-c, c) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    o = mesh(name, verts, faces, mat)
    o.location = p
    uv = o.data.uv_layers.new()
    for j, face in enumerate(faces):
        for k, index in enumerate(face):
            x, y, z = verts[index]
            u, v = (x, y) if j < 2 else (y if j % 2 else x, z - c)
            uv.data[j * 4 + k].uv = ((u + 0.9) / 7.2, v / 7.2)
    if bevel:
        mod = o.modifiers.new("Eased arris", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Face weights", "WEIGHTED_NORMAL")
    return o


def assemble(scene):
    cast = sh.mineral("cast", (0.58, 0.566, 0.54))
    stone = sh.mineral("tivoli", (0.8, 0.64, 0.46))
    metal = sh.mineral("bronze", (0.84, 0.4, 0.14), True)
    g = sh.Graph("Honed basalt")
    black = g.finish(
        g.node("BsdfPrincipled", (0.005, 0.008, 0.01, 1), 0.15, 0.32).outputs[0]
    )
    led, strip = sh.light("2700 K", (1, 0.364, 0.096, 1))
    horizon, opening = sh.light("Outer court", (1, 0.66, 0.32, 1))
    for s in (-1, 1):
        block((14 * s, 22, 8), (1, 68, 17), cast)
        block((10.75 * s, 22, 16), (6.5, 68, 1.2), cast)
        block((7.58 * s, 22, 15.23), (0.16, 68, 0.38), metal)
        block((12.55 * s, 21, -0.25), (2.1, 64, 0.6), black)
        block((12.56 * s, 21, 0.205), (2.2, 64, 0.18), cast)
        block((11.492 * s, 21, 0.083), (0.045, 63, 0.06), led, 0.005)
        for j in range(11):
            y = -9 + 6 * j
            block((12.73 * s, y, 8), (1.62, 1.8, 16), cast)
            block((12.03 * s, y - 0.926, 8), (0.12, 0.052, 16), metal, 0.008)
            block((10.55 * s, y, 12.66), (5.9, 1.8, 1.1), cast)
            block((11.3 * s, y, 14), (4.4, 0.3, 2.5), cast)
        block((7.4 * s, 55, 8), (13.2, 2, 17), cast)
        block((1.35 * s, 53.36, 7.5), (1.08, 1.27, 15), cast)
        block((0.815 * s, 54, 6.25), (0.05, 2.7, 12.5), metal, 0.006)
        for j in range(4):
            block(((2.45 + j * 1.38) * s, 53 - j * 0.51, 7.5), (0.61, 2.1, 15), cast)
    block((0, 54.8, 14.5), (1.6, 2, 4), cast)
    block((0, 56.7, 6.25), (6, 0.1, 14), horizon, 0)
    block((0, 53, -0.22), (27, 2, 0.62), cast)
    block((0, -12, 8), (28, 1, 17), cast)
    blades = []
    for j in range(4):
        y = -4 + 16 * j
        block((0, y + 8, 15.25), (15, 0.28, 0.65), metal)
        for i in range(6):
            blade = block(
                (-6.25 + i * 2.5, y, 16.65),
                (2.46, 15.94, 0.29),
                cast,
                name="Solar vane",
            )
            block((1.226, 0, 0), (0.026, 15.94, 0.28), metal, 0.008).parent = blade
            blades.append(blade)
    block((0, 54, 16), (16, 4, 1), cast)
    block((0, 21, -0.41), (24, 63, 0.2), black, 0)
    water, clock, amp = sh.pool()
    mesh(
        "Water",
        [(-11.5, -10, 0), (11.5, -10, 0), (11.5, 52, 0), (-11.5, 52, 0)],
        [(0, 1, 2, 3)],
        water,
    )
    block((0, 21, 7.925), (26, 64, 15.75), sh.air(), 0, "Air").visible_shadow = False
    ranks = []
    for s in (-1, 1):
        for i, x in enumerate(ROWS):
            for j in range(12):
                y = 4 + 4 * j
                w = 1.8 + 0.2 * i
                d = 2.52 + 0.3 * ((i + j) % 3)
                m = stone if (j + i * 2) % 4 == 1 else cast
                base = block((s * x, y, 0), (w, d, 10), m, 0.029, "Caisson")
                block(
                    (0, 0, 5.048), (w - 0.055, d - 0.055, 0.098), metal, 0.009
                ).parent = base
                block((0, 0, 5.25), (w, d, 0.31), m, 0.02).parent = base
                block((s * x, y, -0.032), (w + 0.1, d + 0.1, 0.055), metal, 0.009)
                ranks.append((base, i, j))
    sky, power = sh.sky(scene)
    bounce = []
    for y in range(-5, 54, 9):
        for side in (-1, 1):
            bpy.ops.object.light_add(type="AREA", location=(side * 6, y, 10.8))
            lamp = bpy.context.object
            lamp.rotation_euler = (
                Vector((-side * 5, 5, -8)).to_track_quat("-Z", "Y").to_euler()
            )
            lamp.data.shape = "DISK"
            lamp.data.size = 8
            lamp.visible_glossy = False
            lamp.visible_volume_scatter = False
            bounce.append((lamp.data, side))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.angle = radians(0.52)
    # A finite solar source for the skylight. Parallel rays still pass through
    # the physical vanes and scatter only in the enclosed gallery air.
    bpy.ops.object.light_add(type="AREA", location=(0, 23, 19.5))
    bank = bpy.context.object
    bank.data.shape = "RECTANGLE"
    bank.data.size = 76
    bank.data.size_y = 76
    bank.data.spread = radians(0.52)
    bank.visible_glossy = False
    hero = block((0, 12, 3.2), (1.26, 1.05, 4.83), metal, 0.028, "Pendulum")
    for x in (-0.43, 0.43):
        block((x, 0, 8), (0.012, 0.012, 11.2), black, 0).parent = hero
    for z in (-2.31, 2.31):
        block((0, 0, z), (1.266, 1.056, 0.021), black, 0.005).parent = hero
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
    drop = bpy.context.object
    g = sh.Graph("Meniscus")
    drop.data.materials.append(
        g.finish(
            g.node(
                "AddShader",
                g.node("BsdfGlass", (1, 1, 1, 1), 0.01, 1.333).outputs[0],
                g.node("Emission", (1, 0.7, 0.39, 1), 1.3).outputs[0],
            ).outputs[0]
        )
    )
    rng = random.Random(713)
    verts = []
    faces = []
    for _ in range(3800):
        x, y, z = (rng.uniform(-8, 8), rng.uniform(0, 52), rng.uniform(1, 14))
        r = rng.uniform(0.001, 0.005)
        n = len(verts)
        verts.extend([(x - r, y, z), (x + r, y, z), (x, y, z + 2 * r)])
        faces.append((n, n + 1, n + 2))
    dust = mesh("Silt", verts, faces, stone)

    def update(t):
        direction, strength, dusk = sun_state(t)
        sun.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        sun.data.energy = strength
        sun.data.color = (1, 0.49 - 0.18 * dusk, 0.19 + 0.46 * dusk)
        bank.location = Vector((0, 21, 16)) - Vector(direction) * 50
        bank.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        bank.data.energy = strength * 76**2 * 0.48
        bank.data.color = (1, 0.53, 0.22)
        for light, side in bounce:
            light.energy = (410 if side == -1 else 136) * (1 - dusk) + 760 * dusk
            light.color = (0.94 - 0.74 * dusk, 0.8 - 0.44 * dusk, 0.78 + 0.22 * dusk)
        sky.default_value = (
            0.28 - 0.209 * dusk,
            0.38 - 0.175 * dusk,
            0.58 + 0.42 * dusk,
            1,
        )
        power.default_value = 0.68 + 0.82 * dusk
        strip[1].default_value = 6 * ease(t, 26.5, 30.5)
        opening[0].default_value = (
            1 - 0.81 * dusk,
            0.61 - 0.25 * dusk,
            0.245 + 0.755 * dusk,
            1,
        )
        opening[1].default_value = 1.8 - 1.1 * dusk
        for i, o in enumerate(blades):
            o.rotation_euler.y = louver_angle(t, i)
        for o, i, j in ranks:
            o.location.z = monolith_z(i, j, t) - 5.405
        hero.location.z = 3.2 + 16 * ease(t, 7.81, 14)
        drop.location = (0, 12, 0.785 - 4.905 * max(0, t - 7.4) ** 2)
        drop.scale = (0.019, 0.019, 0.028)
        drop.hide_render = not 7.4 <= t < 7.8
        dust.location.z = -0.023 * min(t, 22.8)
        clock.default_value = t
        amp.default_value = ripple_amp(t)

    return update
