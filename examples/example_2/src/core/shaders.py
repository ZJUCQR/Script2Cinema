"""Procedural Cycles materials for the alien ocean, 1,000m tsunami wall, lander, and suit."""

import math
import bpy

from src.config import MAPS_DIR
from src.core.timeline import smooth


def node(tree, kind, **values):
    n = tree.nodes.new("ShaderNode" + kind)
    for k, v in values.items():
        if kind == "MapRange" and k in ("Min", "Max"):
            k = "From " + k
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, n.inputs[k])
        else:
            n.inputs[k].default_value = v
    return n


def image(name):
    path = MAPS_DIR / f"{name}.jpg"
    if not path.is_file():
        raise FileNotFoundError(
            f"Map '{path}' not found. Run 'python3 -m src.core.textures' first."
        )
    return bpy.data.images.load(str(path), check_existing=True)


def mat(name, color, rough=0.34, metal=0, emit=0, bump=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    p = tree.nodes.get("Principled BSDF")
    for k, v in [
        ("Base Color", (*color, 1)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Emission Color", (*color, 1)),
        ("Emission Strength", emit),
    ]:
        p.inputs[k].default_value = v
    if bump:
        pos = node(tree, "NewGeometry").outputs["Position"]
        n = node(tree, "TexNoise", Vector=pos, Scale=4.0, Detail=6.0, Roughness=0.62)
        b = node(tree, "Bump", Height=n.outputs[0], Strength=0.35, Distance=bump)
        tree.links.new(b.outputs[0], p.inputs["Normal"])
    return m


def mathnode(tree, op, a, b):
    n = node(tree, "Math")
    n.operation = op
    for i, v in enumerate([a, b]):
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def materials(t):
    shade = smooth(9, 24, t) * (1 - smooth(30, 33, t))
    w = bpy.context.scene.world
    w.use_nodes = True
    w.cycles.sampling_method = "MANUAL"
    w.cycles.sample_map_resolution = 512
    tree = w.node_tree
    tree.nodes.clear()
    tex = node(tree, "TexEnvironment")
    tex.image = image("sky")
    direction = node(tree, "TexCoord").outputs["Generated"]
    pole = node(tree, "SeparateXYZ", Vector=direction).outputs["Z"]
    clouds = node(
        tree, "TexNoise", Vector=direction, Scale=4.0, Detail=8.0, Roughness=0.63
    )
    sky = node(tree, "MixRGB")
    sky.inputs[1].default_value = (0.16, 0.21, 0.27, 1)
    sky.inputs[2].default_value = (0.98, 0.98, 1, 1)
    tree.links.new(clouds.outputs[0], sky.inputs[0])
    mix = node(
        tree,
        "MixRGB",
        Fac=node(
            tree, "MapRange", Value=mathnode(tree, "ABSOLUTE", pole, 0), Min=0.71, Max=0.95
        ).outputs[0],
    )
    tree.links.new(tex.outputs[0], mix.inputs[1])
    tree.links.new(sky.outputs[0], mix.inputs[2])
    bg = node(tree, "Background", Color=mix.outputs[0], Strength=1.85 - 1.18 * shade)
    node(tree, "OutputWorld", Surface=bg.outputs[0])

    water = mat("Brine", (0.026, 0.068, 0.079), 0.085, 0.46)
    tr = water.node_tree
    p = tr.nodes["Principled BSDF"]
    coord = node(tr, "NewGeometry").outputs["Position"]
    y = node(tr, "SeparateXYZ", Vector=coord).outputs["Y"]
    shadow = node(tr, "MapRange", Value=y)
    front = 350 - 16 * t
    for i, v in enumerate((front - 14, front + 14, 0.105, 0.004), 1):
        shadow.inputs[i].default_value = v
    mist = node(tr, "MapRange", Value=node(tr, "CameraData").outputs["View Distance"])
    for i, v in enumerate((45, 510, 0.0, 0.59 - 0.36 * shade), 1):
        mist.inputs[i].default_value = v
    p.inputs["Emission Color"].default_value = (0.39, 0.51, 0.58, 1)
    tr.links.new(
        mathnode(tr, "ADD", mist.outputs[0], shadow.outputs[0]),
        p.inputs["Emission Strength"],
    )
    vec = node(tr, "VectorMath")
    vec.operation = "MULTIPLY"
    vec.inputs[1].default_value = (1, 2.7, 1)
    tr.links.new(coord, vec.inputs[0])
    vec = vec.outputs[0]
    normal = None
    for freq, dist in [(1.1, 0.065), (15, 0.0027)]:
        n = node(tr, "TexNoise", Vector=vec, Scale=freq, Detail=4.0, Roughness=0.53)
        b = node(tr, "Bump", Height=n.outputs[0], Strength=0.38, Distance=dist)
        if normal:
            tr.links.new(normal, b.inputs["Normal"])
        normal = b.outputs[0]
    tr.links.new(normal, p.inputs["Normal"])
    if t > 30:
        fade = node(
            tr,
            "MapRange",
            Value=node(tr, "CameraData").outputs["View Distance"],
            Min=3200.0,
            Max=22000.0,
        )
        blend = node(tr, "MixShader", Fac=fade.outputs[0])
        tr.links.new(p.outputs[0], blend.inputs[1])
        tr.links.new(node(tr, "BsdfTransparent").outputs[0], blend.inputs[2])
        tr.links.new(blend.outputs[0], tr.nodes["Material Output"].inputs[0])

    wave = mat("Spindrift", (0.01, 0.05, 0.08), 0.48, 0.04, 0.86, 0.17)
    for material in (water, wave):
        material.cycles.emission_sampling = "NONE"
    tr = wave.node_tree
    p = tr.nodes["Principled BSDF"]
    tex = node(tr, "TexImage")
    tex.image = image("surge")
    tex.extension = "REPEAT"
    c = node(tr, "MixRGB")
    c.inputs[2].default_value = (0.39, 0.48, 0.53, 1)
    tr.links.new(tex.outputs[0], c.inputs[1])
    c.inputs[0].default_value = 0.017 + 0.123 * (1 - smooth(1, 7, t))
    for k in ("Base Color", "Emission Color"):
        tr.links.new(c.outputs[0], p.inputs[k])
    p.inputs["Specular IOR Level"].default_value = 0.14

    case = mat("Recorder enamel", (0.86, 0.102, 0.004), 0.26, 0.4)
    cloth = mat("Woven pressure liner", (0.63, 0.66, 0.64), 0.68)
    foam = mat("Aerated spray", (0.48, 0.73, 0.85), 0.62, 0, 0.48, 0.064)
    foam.cycles.emission_sampling = "NONE"
    for m, freq, dist in [(case, 115, 0.0007), (cloth, 540, 0.00038), (foam, 1.6, 0.12)]:
        tr = m.node_tree
        p = tr.nodes["Principled BSDF"]
        pos = node(tr, "TexCoord").outputs["Object"]
        grain = node(tr, "TexNoise", Vector=pos, Scale=freq, Detail=4.0).outputs[0]
        tr.links.new(
            node(tr, "Bump", Height=grain, Strength=0.33, Distance=dist).outputs[0],
            p.inputs["Normal"],
        )
        if m == case:
            wet = node(tr, "TexNoise", Vector=pos, Scale=23.0, Detail=6.0).outputs[0]
            tr.links.new(
                node(
                    tr,
                    "MapRange",
                    Value=wet,
                    Min=0.29,
                    Max=0.69,
                    **{"To Min": 0.09, "To Max": 0.43},
                ).outputs[0],
                p.inputs["Roughness"],
            )
            p.inputs["Coat Weight"].default_value = 0.46
            p.inputs["Coat Roughness"].default_value = 0.13
            xyz = node(tr, "SeparateXYZ", Vector=pos)
            edge = [
                node(
                    tr,
                    "MapRange",
                    Value=mathnode(tr, "ABSOLUTE", xyz.outputs[i], 0),
                    Min=h - 0.048,
                    Max=h - 0.002,
                ).outputs[0]
                for i, h in enumerate((0.555, 0.34, 0.335))
            ]
            mask = mathnode(tr, "ADD", edge[0], mathnode(tr, "ADD", edge[1], edge[2]))
            wear = node(
                tr,
                "MixRGB",
                Fac=node(
                    tr,
                    "MapRange",
                    Value=mathnode(tr, "ADD", mask, grain),
                    Min=1.76,
                    Max=1.96,
                ).outputs[0],
            )
            wear.inputs[1].default_value = (0.86, 0.102, 0.004, 1)
            wear.inputs[2].default_value = (0.37, 0.41, 0.43, 1)
            tr.links.new(wear.outputs[0], p.inputs["Base Color"])

    return dict(
        water=water,
        wave=wave,
        cloth=cloth,
        case=case,
        white=mat("Zirconia", (0.72, 0.74, 0.76), 0.31, 0.24, 0, 0.0015),
        black=mat("Carbon", (0.012, 0.016, 0.022), 0.31, 0.43, 0, 0.002),
        steel=mat("Nickel", (0.16, 0.19, 0.21), 0.24, 0.86, 0, 0.004),
        glass=mat("Quartz", (0.012, 0.045, 0.067), 0.094, 0.81),
        orange=mat("Rescue", (0.92, 0.126, 0.006), 0.31, 0.2),
        red=mat("Beacon", (1, 0.002, 0.001), 0.16, 0, 15 + 120 * max(0, math.cos(t * 6)) ** 4),
        lamp=mat("Quartz lamps", (1, 0.52, 0.16), 0.23, 0, 9),
        ice=mat("Running lights", (0.45, 0.81, 1), 0.2, 0, 8),
        plasma=mat("Ion", (0.12, 0.54, 1), 0.21, 0, 75 if t >= 26.4 else 1.8),
        foam=foam,
    )
