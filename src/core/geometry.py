"""Geometry primitives, curve filaments, lighting, and animated camera helpers."""

import math
import random
from math import cos, pi, radians, sin, tau

import bpy
from mathutils import Euler, Vector

from src.core.shaders import *

R = random.uniform


def key(o, path, keys):
    for f, v in keys:
        setattr(o, path, v)
        o.keyframe_insert(path, frame=f)


def size(o, keys):
    key(o, "scale", [(f, (v,) * 3) for f, v in keys])


def mesh(name, verts, faces, m, uv=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if uv:
        layer = me.uv_layers.new()
        layer.data.foreach_set("uv", [x for pair in uv for x in pair])
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.materials.append(m)
    return o


def assign(m, smooth=False):
    o = bpy.context.object
    o.data.materials.append(m)
    if smooth:
        bpy.ops.object.shade_smooth()
    return o


def box(p, d, m, b=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    o = assign(m)
    for v in o.data.vertices:
        v.co.x *= d[0]
        v.co.y *= d[1]
        v.co.z *= d[2]
    if b:
        mod = o.modifiers.new("Machined edge", "BEVEL")
        mod.width = b
        mod.segments = 4
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def cyl(p, r, h, m, b=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=80, radius=r, depth=h, location=p)
    o = assign(m)
    if b:
        mod = o.modifiers.new("Lip", "BEVEL")
        mod.width = b
        mod.segments = 4
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def ball(p, d, m, n=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n, ring_count=n // 2, location=p)
    o = assign(m, True)
    o.scale = d
    return o


def lines(paths, r, m):
    c = bpy.data.curves.new("Filaments", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = r
    c.bevel_resolution = 0
    c.resolution_u = 1
    for path in paths:
        s = c.splines.new("POLY")
        s.points.add(len(path) - 1)
        s.points.foreach_set("co", [k for p in path for k in (*p, 1)])
    c.materials.append(m)
    o = bpy.data.objects.new("Filaments", c)
    bpy.context.collection.objects.link(o)
    return o


def ring(p, r, rot=(0, 0, 0), n=128):
    mat = Euler(rot).to_matrix()
    return [
        Vector(p) + mat @ Vector((r * cos(tau * i / n), r * sin(tau * i / n), 0))
        for i in range(n + 1)
    ]


def panel(p, w, h, m, bend=0):
    vs = []
    fs = []
    uv = []
    for i in range(101):
        u = i / 100 - 0.5
        for j in (0, 1):
            vs.append((p[0] + w * u, p[1] - bend * u * u * 4, p[2] + h * (j - 0.5)))
        if i:
            k = i * 2
            fs.append((k - 2, k, k + 1, k - 1))
            uv.extend(
                [((i - 1) / 100, 0), (i / 100, 0), (i / 100, 1), ((i - 1) / 100, 1)]
            )
    return mesh("Panorama", vs, fs, m, uv, True)


def light(p, target, c, power, w, h=None):
    bpy.ops.object.light_add(type="AREA", location=p)
    o = bpy.context.object
    o.rotation_euler = (Vector(target) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    l = o.data
    l.energy = power
    l.color = c
    l.shape = "RECTANGLE"
    l.size = w
    l.size_y = h or w
    return o


def stars(count, fn, m):
    vs = []
    fs = []
    for _ in range(count):
        x, y, z, r = fn()
        k = len(vs)
        vs.extend(
            [
                (x + r, y, z),
                (x, y + r, z),
                (x - r, y, z),
                (x, y - r, z),
                (x, y, z + r),
                (x, y, z - r),
            ]
        )
        for j in range(4):
            for a in (4, 5):
                fs.append((k + j, k + (j + 1) % 4, k + a))
    return mesh("Suspended particles", vs, fs, m)


def camera(name, poses, aperture=0):
    bpy.ops.object.camera_add()
    o = bpy.context.object
    o.name = name
    d = o.data
    d.clip_start = 0.012
    d.clip_end = 4000
    d.dof.use_dof = bool(aperture)
    d.dof.aperture_fstop = aperture or 4
    d.dof.aperture_ratio = 1.38
    prev = None
    for f, p, target, bank, lens in poses:
        v = Vector(target) - Vector(p)
        rot = v.to_track_quat("-Z", "Y") @ Euler((0, 0, radians(bank))).to_quaternion()
        prev = rot.to_euler("XYZ", prev) if prev else rot.to_euler()
        key(o, "location", [(f, p)])
        key(o, "rotation_euler", [(f, prev)])
        key(d, "lens", [(f, lens)])
        key(d.dof, "focus_distance", [(f, v.length)])
    s = bpy.context.scene
    s.timeline_markers.new(name, frame=poses[0][0]).camera = o
    return o
