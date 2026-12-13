"""Cycles material graphs; packed maps are linear data, not display RGB."""

import bpy
from src.config import TEXTURES


class Graph:
    def __init__(self, name, world=False):
        self.mat = (bpy.data.worlds if world else bpy.data.materials).new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.tree.nodes.clear()

    def wire(self, n, k, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.tree.links.new(v, n.inputs[k])
        elif v is not None:
            n.inputs[k].default_value = v

    def node(self, kind, *args, **props):
        n = self.tree.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for i, v in enumerate(args):
            self.wire(n, i, v)
        return n

    def op(self, kind, *args):
        return self.node("Math", *args, operation=kind).outputs[0]

    def value(self):
        return self.node("Value").outputs[0]

    def finish(self, surface=None, volume=None):
        self.node("OutputMaterial", surface, volume)
        return self.mat


def mineral(name, tint, metal=False):
    g = Graph(name)
    image = bpy.data.images.load(str(TEXTURES / (name + ".png")))
    image.colorspace_settings.name = "Non-Color"
    rgb = g.node("TexImage", image=image).outputs[0]
    a, h, r = g.node("SeparateXYZ", rgb).outputs
    z = g.node("SeparateXYZ", g.node("NewGeometry").outputs[0]).outputs[2]
    tide = g.node(
        "MapRange", z, 0.24, 0.4, 0.31, 1, interpolation_type="SMOOTHSTEP"
    ).outputs[0]
    if not metal:
        a = g.op("MULTIPLY", a, tide)
        r = g.op("MULTIPLY", r, tide)
    color = g.node("VectorMath", tint, a, operation="MULTIPLY").outputs[0]
    p = g.node("BsdfPrincipled", color, 0.92 if metal else 0, r)
    b = g.node("Bump")
    g.wire(b, "Height", h)
    g.wire(b, "Distance", 0.001 if metal else 0.016)
    g.wire(b, "Strength", 0.48)
    g.wire(p, "Normal", b.outputs[0])
    if metal:
        g.wire(p, "Anisotropic", 0.52)
    return g.finish(p.outputs[0])


def pool():
    g = Graph("Basalt basin | travelling capillary packets")
    t, amp = g.value(), g.value()
    pos = g.node("NewGeometry").outputs[0]
    op = g.op

    def wave(radius, speed, k):
        phase = op("SUBTRACT", radius, op("MULTIPLY", speed, t))
        return op("SINE", op("MULTIPLY", k, phase))

    d = g.node("VectorMath", pos, (0, 12, 0), operation="DISTANCE").outputs[1]
    front = op("SUBTRACT", op("MULTIPLY", 2.45, op("SUBTRACT", t, 7.8)), d)
    mask = g.node(
        "MapRange",
        op("ABSOLUTE", op("SUBTRACT", front, 0.42)),
        0,
        0.62,
        1,
        0,
        interpolation_type="SMOOTHSTEP",
    ).outputs[0]
    drop = op("MULTIPLY", mask, wave(d, 1.82, 27))
    x, y, _ = g.node("SeparateXYZ", pos).outputs
    dx = op("SUBTRACT", op("ABSOLUTE", x), 3.65)
    dy = op("SUBTRACT", op("FLOORED_MODULO", op("ADD", y, 2), 4), 2)
    dist = g.node(
        "VectorMath", g.node("CombineXYZ", dx, dy, 0).outputs[0], operation="LENGTH"
    ).outputs[1]
    rank = op("ADD", wave(dist, 1.04, 19), op("MULTIPLY", 0.52, wave(d, 1.4, 13)))
    active = g.node("MapRange", t, 9.5, 11, 0, 1).outputs[0]
    height = op("MULTIPLY", amp, op("ADD", drop, op("MULTIPLY", active, rank)))
    b = g.node("Bump")
    g.wire(b, "Height", height)
    g.wire(b, "Distance", 1.0)
    glass = g.node("BsdfGlass", (0.86, 0.96, 1, 1), 0.008, 1.333)
    g.wire(glass, "Normal", b.outputs[0])
    return g.finish(glass.outputs[0]), t, amp


def light(name, color):
    g = Graph(name)
    node = g.node("Emission", color, 1)
    return g.finish(node.outputs[0]), node.inputs


def air():
    g = Graph("Interior air only")
    return g.finish(
        volume=g.node("VolumeScatter", (0.98, 0.96, 0.93, 1), 0.0065, 0.65).outputs[0]
    )


def sky(scene):
    g = Graph("Clerestory", True)
    sky = g.node("TexSky", sky_type="NISHITA", sun_disc=False, sun_elevation=0.47)
    mix = g.node("MixRGB", 0.035, (0.28, 0.38, 0.58, 1), sky.outputs[0])
    bg = g.node("Background", mix.outputs[0], 0.44)
    g.node("OutputWorld", bg.outputs[0])
    scene.world = g.mat
    return mix.inputs[1], bg.inputs[1]
