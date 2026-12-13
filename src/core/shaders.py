"""Procedural Cycles shader node builders and 3D world-space reality-peel materials."""

from pathlib import Path
import bpy

from src.config import PLATES_DIR, TEXTURES_DIR

ice = (0.075, 0.74, 1)
gold = (1, 0.31, 0.038)
red = (1, 0.022, 0.011)
white = (0.8, 0.94, 1)
dark = (0.003, 0.009, 0.019)


def start(name):
    global tree, mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()


def setin(n, i, v):
    if isinstance(v, bpy.types.Node):
        v = v.outputs[0]
    if isinstance(v, bpy.types.NodeSocket):
        tree.links.new(v, n.inputs[i])
    elif v is not None:
        n.inputs[i].default_value = (
            (*v, 1) if isinstance(v, tuple) and n.inputs[i].type == "RGBA" else v
        )


def node(kind, *args, **kw):
    n = tree.nodes.new("ShaderNode" + kind)
    for k, v in kw.items():
        setattr(n, k, v)
    for i, v in enumerate(args):
        setin(n, i, v)
    return n


def end(s, v=None):
    out = node("OutputMaterial", s, v)
    levels = {}

    def place(n, x):
        if n.name in levels and levels[n.name] >= x:
            return
        levels[n.name] = x
        for i in n.inputs:
            for l in i.links:
                place(l.from_node, x + 1)

    place(out, 0)
    ys = {}
    for n in tree.nodes:
        x = levels.get(n.name, 0)
        n.location = (-310 * x, ys.get(x, 0))
        ys[x] = n.location.y - 380
    return mat


def op(kind, *args):
    return node("Math", *args, operation=kind).outputs[0]


def mul(a, b):
    return op("MULTIPLY", a, b)


def smooth(x, lo, hi):
    n = node("MapRange", interpolation_type="SMOOTHSTEP", clamp=True)
    for i, v in enumerate((x, lo, hi, 0, 1)):
        setin(n, i, v)
    return n.outputs[0]


def add(a, b):
    return op("ADD", a, b)


def sub(a, b):
    return op("SUBTRACT", a, b)


def vec(kind, *args):
    return node("VectorMath", *args, operation=kind).outputs[
        int(kind in ("DISTANCE", "DOT_PRODUCT", "LENGTH"))
    ]


def geo():
    return node("NewGeometry").outputs[0]


def noise(p, scale, detail=4):
    n = node("TexNoise", p)
    setin(n, "Scale", scale)
    setin(n, "Detail", detail)
    return n.outputs[0]


def anim(keys):
    v = node("Value").outputs[0]
    for f, a in keys:
        v.default_value = a
        v.keyframe_insert("default_value", frame=f)
    return v


def mix(t, a, b):
    return node("MixShader", t, a, b).outputs[0]


def rgb(t, a, b):
    return node("MixRGB", t, a, b).outputs[0]


def emit(c, s):
    return node("Emission", c, s).outputs[0]


def clear():
    return node("BsdfTransparent").outputs[0]


def _resolve_image(name):
    p = Path(name)
    if p.is_absolute() and p.is_file():
        return p
    for base in (TEXTURES_DIR, PLATES_DIR):
        candidate = base / f"{name}.png"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"Image '{name}.png' not found in {TEXTURES_DIR} or {PLATES_DIR}. "
        "Run 'python3 -m src.core.textures' first."
    )


def tex(name):
    img_path = _resolve_image(name)
    return node(
        "TexImage",
        image=bpy.data.images.load(str(img_path), check_existing=True),
    ).outputs[0]


def pbr(c, m=0, r=0.3, bump=0):
    n = node("BsdfPrincipled", c, m, r)
    if bump:
        b = node("Bump")
        setin(b, "Height", noise(geo(), bump))
        setin(b, "Strength", 0.24)
        setin(b, "Distance", 0.003)
        setin(n, "Normal", b.outputs[0])
    return n.outputs[0]


def solid(name, c, m=0, r=0.3, bump=0):
    start(name)
    return end(pbr(c, m, r, bump))


def neon(c, s=3):
    start("Spectrum")
    return end(emit(c, s))


def field(act):
    p = geo()
    city = act == 3
    d = vec("DISTANCE", p, (0, 0, 36) if city else (0, 0, 0))
    n = noise(p, 0.14 if city else 3.2, 6)
    radius = anim(
        [(1, -10), (734, -1), (758, 13), (801, 40), (855, 83), (914, 180)]
        if city
        else [
            (1, -1),
            (88, -0.1),
            (104, 0.39),
            (145, 1.22),
            (195, 2.65),
            (238, 6),
            (270, 24),
        ]
    )
    return add(sub(radius, d), mul(sub(n, 0.5), 4.6 if city else 0.14)), n


def grid(width=0.035):
    uv = node("SeparateXYZ", node("TexCoord").outputs["UV"])
    lines = []
    for i, k in enumerate((64, 128)):
        a = op("FRACT", mul(uv.outputs[i], k))
        lines.append(op("LESS_THAN", op("MINIMUM", a, sub(1, a)), width))
    return op("MAXIMUM", *lines)


def clay():
    dot = vec(
        "DOT_PRODUCT", node("NewGeometry").outputs["Normal"], (-0.52, -0.37, 0.76)
    )
    return emit((0.83, 0.91, 1), add(0.81, mul(dot, 0.67)))


def peel(base, act, style="solid"):
    d, n = field(act)
    city = act == 3
    w = 8 if city else 0.41
    if style == "pane":
        wire = emit(dark, 0.55)
        chalk = emit((0.032, 0.068, 0.097), 1)
    else:
        chalk = pbr((0.64, 0.68, 0.72), 0, 0.79) if city else clay()
        line = (
            grid(0.016)
            if style == "tower"
            else node("Wireframe", 0.39, use_pixel_size=True).outputs[0]
        )
        wire = emit(rgb(line, (0.002, 0.012, 0.021), (0.21, 0.75, 1)), 1.65)
        if city:
            wire = emit(rgb(line, (0.001, 0.004, 0.009), (0.39, 0.73, 0.9)), 1.12)
        if style == "drop":
            wire = mix(line, clear(), emit((0.25, 0.84, 1), 3))
        if style == "light":
            wire = emit((0.23, 0.48, 0.61), 0.72)
    rim = emit(
        rgb(
            op("GREATER_THAN", add(mul(d, 5 / w), n), 0.94),
            (0.001, 0.68, 1),
            (1, 0.17, 0.002),
        ),
        add(3, mul(n, 6)),
    )
    result = mix(op("GREATER_THAN", d, 0), base, rim)
    result = mix(op("GREATER_THAN", d, 0.14 * w), result, chalk)
    result = mix(op("GREATER_THAN", d, w), result, wire)
    if style == "pane":
        for pos in (-0.082, 0.091, 0.41):
            result = mix(
                op("LESS_THAN", op("ABSOLUTE", sub(d, pos)), 0.004),
                result,
                emit(ice if pos > 0 else gold, 6),
            )
    if city:
        fog = op(
            "MINIMUM",
            0.9,
            op(
                "MAXIMUM",
                0,
                mul(sub(node("CameraData").outputs["View Distance"], 25), 0.003),
            ),
        )
        if style != "light":
            result = mix(
                mul(fog, op("LESS_THAN", d, 0)), result, emit((0.019, 0.064, 0.113), 1)
            )
        result = mix(anim([(913, 0), (947, 0.58), (989, 1)]), result, clear())
    return end(result)


def glitch(base):
    t = anim([(419, -5), (439, 1.9), (454, 4), (475, -5)])
    d = sub(t, vec("DISTANCE", geo(), (0, 0, 0.3)))
    return mix(
        op("GREATER_THAN", d, 0),
        base,
        mix(
            op("GREATER_THAN", d, 0.54),
            clay(),
            emit(
                rgb(node("Wireframe", 0.85, use_pixel_size=True).outputs[0], dark, ice),
                5,
            ),
        ),
    )
