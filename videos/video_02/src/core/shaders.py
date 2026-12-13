"""Physically-based Cycles shaders for stormy alien ocean, 1,000m curling wave, mist, and lander."""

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


def image(name, colorspace="sRGB"):
    path = MAPS_DIR / f"{name}.jpg"
    if not path.is_file():
        raise FileNotFoundError(
            f"Map '{path}' not found. Run 'python3 -m src.core.textures' first."
        )
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def mat(name, color, rough=0.34, metal=0, emit=0, bump=0, coat=0):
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
        ("Coat Weight", coat),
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


def vecmath(tree, op, a, b):
    n = node(tree, "VectorMath")
    n.operation = op
    for i, v in enumerate([a, b]):
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def materials(t):
    # Dramatic eclipse darkening as the 1,000m wave swallows the sky (legible storm shadow, never pitch black!)
    eclipse = smooth(7.5, 23.5, t) * (1.0 - smooth(30.2, 32.6, t))
    breakout = smooth(30.6, 33.4, t)

    # -------------------- WORLD STORM SKY --------------------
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
    clouds = node(tree, "TexNoise", Vector=direction, Scale=3.8, Detail=8.0, Roughness=0.64)
    sky = node(tree, "MixRGB")
    sky.inputs[1].default_value = (0.09, 0.13, 0.17, 1)
    sky.inputs[2].default_value = (0.72, 0.76, 0.80, 1)
    tree.links.new(clouds.outputs[0], sky.inputs[0])
    mix = node(
        tree,
        "MixRGB",
        Fac=node(
            tree, "MapRange", Value=mathnode(tree, "ABSOLUTE", pole, 0), Min=0.72, Max=0.96
        ).outputs[0],
    )
    tree.links.new(tex.outputs[0], mix.inputs[1])
    tree.links.new(sky.outputs[0], mix.inputs[2])
    # Dim sky sharply under the overhanging wave shadow, balanced crisp sunlight on breakout (no snow blow-out!)
    world_strength = 1.48 - 0.88 * eclipse + 0.25 * breakout
    bg = node(tree, "Background", Color=mix.outputs[0], Strength=world_strength)
    node(tree, "OutputWorld", Surface=bg.outputs[0])

    # -------------------- SHALLOW SURGING OCEAN (BRINE) --------------------
    water = mat("Brine", (0.012, 0.025, 0.032), 0.065, 0.12)
    tr = water.node_tree
    p = tr.nodes["Principled BSDF"]
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Coat Weight"].default_value = 0.85
    p.inputs["Coat Roughness"].default_value = 0.05
    coord = node(tr, "NewGeometry").outputs["Position"]

    # Animated world-space retreating undertow foam streaks sucked fast toward the wave!
    undertow_speed = 0.8 + 4.8 * smooth(4.0, 23.0, t)
    drift_coord = vecmath(tr, "ADD", coord, (0.0, -t * undertow_speed, 0.0))
    streak_coord = vecmath(tr, "MULTIPLY", drift_coord, (0.42, 0.065, 0.5))
    streak_n1 = node(tr, "TexNoise", Vector=streak_coord, Scale=1.0, Detail=7.0, Roughness=0.68).outputs[0]
    chop_coord = vecmath(tr, "MULTIPLY", drift_coord, (0.25, 0.35, 0.5))
    streak_n2 = node(tr, "TexNoise", Vector=chop_coord, Scale=1.8, Detail=5.0, Roughness=0.60).outputs[0]
    foam_raw = mathnode(tr, "MULTIPLY", streak_n1, streak_n2)
    # Ramp undertow foam intensity as the crisis builds
    foam_thresh = 0.44 - 0.14 * smooth(5.0, 22.0, t)
    ocean_foam = node(
        tr, "MapRange", Value=foam_raw, Min=foam_thresh, Max=foam_thresh + 0.12,
        **{"To Min": 0.0, "To Max": 0.52 * smooth(2.0, 18.0, t)},
    ).outputs[0]

    # Extra boiling foam crater around thruster blast at liftoff (t >= 26.4)
    if 26.4 <= t < 31.0:
        d_blast = vecmath(tr, "DISTANCE", coord, (0.0, 4.0, 0.0))
        rad_t = 9.0 + 18.0 * (t - 26.4)
        ring_dist = mathnode(tr, "ABSOLUTE", mathnode(tr, "SUBTRACT", d_blast, rad_t), 0.0)
        blast_ring = node(
            tr, "MapRange", Value=ring_dist, Min=0.0, Max=9.5, **{"To Min": 0.88, "To Max": 0.0}
        ).outputs[0]
        blast_core = node(
            tr, "MapRange", Value=d_blast, Min=0.0, Max=rad_t, **{"To Min": 0.65, "To Max": 0.0}
        ).outputs[0]
        blast_foam = mathnode(tr, "MAXIMUM", blast_ring, blast_core)
        blast_foam = mathnode(tr, "MULTIPLY", blast_foam, 1.0 - smooth(28.5, 31.0, t))
        ocean_foam = mathnode(tr, "MAXIMUM", ocean_foam, blast_foam)

    col_mix = node(tr, "MixRGB", Fac=ocean_foam)
    col_mix.inputs[1].default_value = (0.011, 0.023, 0.030, 1)
    col_mix.inputs[2].default_value = (0.58, 0.63, 0.66, 1)
    tr.links.new(col_mix.outputs[0], p.inputs["Base Color"])

    # Glossy wet water (0.06) vs matte aerated foam (0.72)
    r_mix = node(tr, "MapRange", Value=ocean_foam, Min=0.0, Max=1.0, **{"To Min": 0.06, "To Max": 0.72})
    tr.links.new(r_mix.outputs[0], p.inputs["Roughness"])

    # Atmospheric horizon distance mist blend (subtle cold marine haze, dimmed under eclipse!)
    dist = node(tr, "CameraData").outputs["View Distance"]
    mist = node(
        tr, "MapRange", Value=dist, Min=90.0, Max=1400.0,
        **{"To Min": 0.0, "To Max": 0.36 - 0.24 * eclipse},
    ).outputs[0]
    p.inputs["Emission Color"].default_value = (0.28, 0.35, 0.40, 1)
    tr.links.new(mist, p.inputs["Emission Strength"])

    # Multi-scale animated stormy ocean ripples
    ripple_scale = 1.0 + 1.8 * smooth(3.0, 22.0, t)
    vec = vecmath(tr, "MULTIPLY", drift_coord, (1.0, 2.3, 1.0))
    normal = None
    for freq, dist_b in [(0.38, 0.095 * ripple_scale), (1.8, 0.032 * ripple_scale), (11.0, 0.005)]:
        n = node(tr, "TexNoise", Vector=vec, Scale=freq, Detail=5.0, Roughness=0.58)
        b = node(tr, "Bump", Height=n.outputs[0], Strength=0.45, Distance=dist_b)
        if normal:
            tr.links.new(normal, b.inputs["Normal"])
        normal = b.outputs[0]
    tr.links.new(normal, p.inputs["Normal"])

    if t > 30:
        fade = node(tr, "MapRange", Value=dist, Min=3200.0, Max=24000.0)
        blend = node(tr, "MixShader", Fac=fade.outputs[0])
        tr.links.new(p.outputs[0], blend.inputs[1])
        tr.links.new(node(tr, "BsdfTransparent").outputs[0], blend.inputs[2])
        tr.links.new(blend.outputs[0], tr.nodes["Material Output"].inputs[0])

    # -------------------- 1,000m CURLING MEGA-WAVE (TRUE PHYSICAL PBR!) --------------------
    wave = mat("Spindrift", (0.015, 0.032, 0.042), 0.32, 0.02, 0.0)
    wave.cycles.emission_sampling = "NONE"
    tr = wave.node_tree
    p = tr.nodes["Principled BSDF"]
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Coat Weight"].default_value = 0.08
    p.inputs["Coat Roughness"].default_value = 0.32
    p.inputs["Specular IOR Level"].default_value = 0.22

    uv_node = node(tr, "TexCoord")
    uv_in = uv_node.outputs["UV"]
    uv_y = node(tr, "SeparateXYZ", Vector=uv_in).outputs["Y"]
    wpos = node(tr, "NewGeometry").outputs["Position"]

    # Keep surge/foam UV vertically anchored so boiling foot stays at base and crest stays at lip!
    # (Animated upward fluid motion comes from 3D world-space wpos_anim noise below.)
    tex_col = node(tr, "TexImage", Vector=uv_in)
    tex_col.image = image("surge", "sRGB")
    tex_col.extension = "REPEAT"

    tex_foam = node(tr, "TexImage", Vector=uv_in)
    tex_foam.image = image("foam", "Non-Color")
    tex_foam.extension = "REPEAT"

    # Combine map foam with animated 3D world-space detail so close-ups NEVER blur!
    wpos_anim = vecmath(tr, "ADD", wpos, (0.0, 0.0, -t * 28.0))
    wpos_stretch = vecmath(tr, "MULTIPLY", wpos_anim, (0.045, 0.045, 0.012))
    detail_n = node(tr, "TexNoise", Vector=wpos_stretch, Scale=1.0, Detail=8.0, Roughness=0.66).outputs[0]
    fine_n = node(tr, "TexNoise", Vector=wpos_anim, Scale=0.14, Detail=6.0, Roughness=0.62).outputs[0]

    # Modulate foam mask with 3D world-space foam lace
    foam_3d = node(tr, "MapRange", Value=detail_n, Min=0.52, Max=0.76, **{"To Min": 0.0, "To Max": 0.65}).outputs[0]
    foam_mask = mathnode(tr, "MAXIMUM", tex_foam.outputs[0], mathnode(tr, "MULTIPLY", foam_3d, tex_foam.outputs[0]))

    # Realistic turbulent wet water (roughness 0.32) vs frothy aerated foam (roughness 0.88)
    w_rough = node(tr, "MapRange", Value=foam_mask, Min=0.0, Max=1.0, **{"To Min": 0.32, "To Max": 0.88}).outputs[0]
    tr.links.new(w_rough, p.inputs["Roughness"])
    w_coat = node(tr, "MapRange", Value=foam_mask, Min=0.0, Max=0.75, **{"To Min": 0.08, "To Max": 0.0}).outputs[0]
    tr.links.new(w_coat, p.inputs["Coat Weight"])

    # World-space atmospheric aerial perspective (restrained above crest so backside stays deep stormy ocean!)
    w_dist = node(tr, "CameraData").outputs["View Distance"]
    haze_max_dist = 3400.0 - 1400.0 * smooth(2.0, 12.0, t)
    haze_cap = max(0.24, 0.65 - 0.22 * eclipse - 0.34 * breakout)
    haze_amt = node(
        tr, "MapRange", Value=w_dist, Min=110.0, Max=max(560.0, haze_max_dist),
        **{"To Min": 0.0, "To Max": haze_cap},
    ).outputs[0]
    haze_col_mix = node(tr, "MixRGB", Fac=haze_amt)
    tr.links.new(tex_col.outputs[0], haze_col_mix.inputs[1])
    haze_val = 0.40 - 0.18 * eclipse + 0.06 * breakout
    haze_col_mix.inputs[2].default_value = (haze_val * 0.82, haze_val * 0.93, haze_val * 1.0, 1)
    tr.links.new(haze_col_mix.outputs[0], p.inputs["Base Color"])

    # Subtle physical backlit subsurface translucency in thin upper crest + storm-lit foam visibility
    inv_foam = mathnode(tr, "SUBTRACT", 1.0, foam_mask)
    crest_band = node(tr, "MapRange", Value=uv_y, Min=0.58, Max=0.92, **{"To Min": 0.0, "To Max": 1.0}).outputs[0]
    lip_fade = node(tr, "MapRange", Value=uv_y, Min=0.93, Max=1.0, **{"To Min": 1.0, "To Max": 0.25}).outputs[0]
    sss_mask = mathnode(tr, "MULTIPLY", mathnode(tr, "MULTIPLY", crest_band, lip_fade), inv_foam)
    foam_fill = mathnode(tr, "MULTIPLY", foam_mask, 0.16 + 0.24 * eclipse - 0.12 * breakout)
    emit_crest = mathnode(tr, "MULTIPLY", sss_mask, 0.34 - 0.06 * eclipse + 0.10 * breakout)
    emit_haze = mathnode(tr, "MULTIPLY", haze_amt, 0.20 - 0.08 * eclipse - 0.10 * breakout)
    emit_total = mathnode(tr, "ADD", mathnode(tr, "ADD", emit_crest, emit_haze), foam_fill)
    emit_col = node(tr, "MixRGB", Fac=mathnode(tr, "MINIMUM", 1.0, mathnode(tr, "MULTIPLY", sss_mask, 2.5)))
    emit_col.inputs[1].default_value = (haze_val * 0.80, haze_val * 0.91, haze_val * 0.98, 1)
    emit_col.inputs[2].default_value = (0.045, 0.21, 0.25, 1)
    tr.links.new(emit_col.outputs[0], p.inputs["Emission Color"])
    tr.links.new(emit_total, p.inputs["Emission Strength"])

    # Sleek liquid wet ocean swells
    b1 = node(tr, "Bump", Height=detail_n, Strength=0.38, Distance=0.95)
    b2 = node(tr, "Bump", Height=fine_n, Strength=0.34, Distance=0.25, Normal=b1.outputs[0])
    b3 = node(tr, "Bump", Height=foam_mask, Strength=0.28, Distance=0.55, Normal=b2.outputs[0])
    tr.links.new(b3.outputs[0], p.inputs["Normal"])

    # -------------------- 3D BOILING SURGE ROLLER & LAYERED SEA-MIST VEILS --------------------
    # High-frequency shredded frothy whitewater (never looks like a lumpy grey clay ribbon!)
    surge_roller = bpy.data.materials.new("SurgeRoller")
    surge_roller.use_nodes = True
    surge_roller.cycles.emission_sampling = "NONE"
    tr = surge_roller.node_tree
    tr.nodes.clear()
    sr_uv = node(tr, "TexCoord").outputs["UV"]
    sr_uvy = node(tr, "SeparateXYZ", Vector=sr_uv).outputs["Y"]
    sr_pos = vecmath(tr, "ADD", node(tr, "NewGeometry").outputs["Position"], (0.0, t * 26.0, -t * 9.0))
    sr_n1 = node(tr, "TexNoise", Vector=sr_pos, Scale=0.14, Detail=9.0, Roughness=0.74).outputs[0]
    sr_n2 = node(tr, "TexNoise", Vector=sr_pos, Scale=0.65, Detail=6.0, Roughness=0.68).outputs[0]
    sr_edge_lo = node(tr, "MapRange", Value=sr_uvy, Min=0.0, Max=0.22).outputs[0]
    sr_edge_hi = node(tr, "MapRange", Value=sr_uvy, Min=0.38, Max=1.0, **{"To Min": 1.0, "To Max": 0.0}).outputs[0]
    sr_env = mathnode(tr, "MULTIPLY", sr_edge_lo, sr_edge_hi)
    sr_shred = mathnode(tr, "MULTIPLY", sr_n1, sr_n2)
    sr_alpha = node(
        tr, "MapRange", Value=mathnode(tr, "MULTIPLY", sr_env, sr_shred),
        Min=0.10, Max=0.34, **{"To Min": 0.0, "To Max": 0.85},
    ).outputs[0]
    sr_bsdf = node(tr, "BsdfPrincipled")
    sr_tone = 0.78 - 0.24 * eclipse + 0.14 * breakout
    sr_bsdf.inputs["Base Color"].default_value = (sr_tone * 0.90, sr_tone * 0.96, sr_tone, 1)
    sr_bsdf.inputs["Roughness"].default_value = 0.92
    sr_bsdf.inputs["Emission Color"].default_value = (sr_tone * 0.84, sr_tone * 0.92, sr_tone * 0.98, 1)
    sr_bsdf.inputs["Emission Strength"].default_value = 0.18 * (1.0 - 0.35 * eclipse)
    sr_bump = node(tr, "Bump", Height=sr_n2, Strength=0.45, Distance=0.55)
    tr.links.new(sr_bump.outputs[0], sr_bsdf.inputs["Normal"])
    sr_mix = node(tr, "MixShader", Fac=sr_alpha)
    tr.links.new(node(tr, "BsdfTransparent").outputs[0], sr_mix.inputs[1])
    tr.links.new(sr_bsdf.outputs[0], sr_mix.inputs[2])
    node(tr, "OutputMaterial", Surface=sr_mix.outputs[0])

    # Delicate coastal mist veil (fades out cleanly before high-altitude ascent so no dappled dots appear!)
    mist_veil = bpy.data.materials.new("MistVeil")
    mist_veil.use_nodes = True
    mist_veil.cycles.emission_sampling = "NONE"
    tr = mist_veil.node_tree
    tr.nodes.clear()
    mv_uv = node(tr, "TexCoord").outputs["UV"]
    mv_y = node(tr, "SeparateXYZ", Vector=mv_uv).outputs["Y"]
    mv_pos = vecmath(tr, "ADD", node(tr, "NewGeometry").outputs["Position"], (t * 14.0, t * 18.0, -t * 10.0))
    mv_n = node(tr, "TexNoise", Vector=mv_pos, Scale=0.014, Detail=7.0, Roughness=0.66).outputs[0]
    mv_lo = node(tr, "MapRange", Value=mv_y, Min=0.0, Max=0.25).outputs[0]
    mv_hi = node(tr, "MapRange", Value=mv_y, Min=0.35, Max=1.0, **{"To Min": 1.0, "To Max": 0.0}).outputs[0]
    mv_mask = mathnode(tr, "MULTIPLY", mathnode(tr, "MULTIPLY", mv_lo, mv_hi), mv_n)
    mv_fade_t = 1.0 - smooth(26.5, 29.5, t)
    mv_alpha = node(
        tr, "MapRange", Value=mv_mask, Min=0.22, Max=0.76,
        **{"To Min": 0.0, "To Max": 0.34 * mv_fade_t},
    ).outputs[0]
    mv_bsdf = node(tr, "BsdfPrincipled")
    mv_tone = 0.64 - 0.28 * eclipse + 0.22 * breakout
    mv_bsdf.inputs["Base Color"].default_value = (mv_tone * 0.90, mv_tone * 0.96, mv_tone, 1)
    mv_bsdf.inputs["Roughness"].default_value = 0.96
    mv_bsdf.inputs["Emission Color"].default_value = (mv_tone * 0.85, mv_tone * 0.92, mv_tone, 1)
    mv_bsdf.inputs["Emission Strength"].default_value = 0.14 * (1.0 - 0.3 * eclipse)
    mv_mix = node(tr, "MixShader", Fac=mv_alpha)
    tr.links.new(node(tr, "BsdfTransparent").outputs[0], mv_mix.inputs[1])
    tr.links.new(mv_bsdf.outputs[0], mv_mix.inputs[2])
    node(tr, "OutputMaterial", Surface=mv_mix.outputs[0])

    # -------------------- VOLUMETRIC LIFTOFF STEAM / SPRAY CLOUD --------------------
    blast_vol = bpy.data.materials.new("BlastVolume")
    blast_vol.use_nodes = True
    tr = blast_vol.node_tree
    tr.nodes.clear()
    bv_obj = node(tr, "TexCoord").outputs["Object"]
    bv_r = vecmath(tr, "LENGTH", bv_obj, (0.0, 0.0, 0.0))
    bv_fall = node(tr, "MapRange", Value=bv_r, Min=0.18, Max=0.95, **{"To Min": 1.0, "To Max": 0.0}).outputs[0]
    bv_anim = vecmath(tr, "ADD", bv_obj, (0.0, 0.0, -t * 1.4))
    bv_n = node(tr, "TexNoise", Vector=bv_anim, Scale=3.2, Detail=6.0, Roughness=0.65).outputs[0]
    bv_turb = node(tr, "MapRange", Value=bv_n, Min=0.36, Max=0.76, **{"To Min": 0.0, "To Max": 1.0}).outputs[0]
    bv_dens = mathnode(
        tr, "MULTIPLY", mathnode(tr, "MULTIPLY", bv_fall, bv_turb),
        0.62 * (1.0 - smooth(27.8, 29.8, t)),
    )
    vol = node(tr, "VolumePrincipled")
    vol.inputs["Color"].default_value = (0.78, 0.88, 0.96, 1)
    vol.inputs["Density"].default_value = 0.0
    vol.inputs["Anisotropy"].default_value = 0.45
    tr.links.new(bv_dens, vol.inputs["Density"])
    node(tr, "OutputMaterial", Volume=vol.outputs[0])

    # -------------------- FEATHERED SOLID-CORE MACH-DIAMOND ION PLUME --------------------
    # Uses Backfacing mask so only front surface renders (eliminates hollow double-ring outline!)
    plume = bpy.data.materials.new("IonPlume")
    plume.use_nodes = True
    tr = plume.node_tree
    tr.nodes.clear()
    geom = node(tr, "NewGeometry")
    backface = geom.outputs["Backfacing"]
    lw = node(tr, "LayerWeight", Blend=0.55).outputs["Facing"]
    core_pow = mathnode(tr, "POWER", lw, 1.85)
    p_obj = node(tr, "TexCoord").outputs["Object"]
    p_z = node(tr, "SeparateXYZ", Vector=p_obj).outputs["Z"]
    tail_fade = node(tr, "MapRange", Value=p_z, Min=0.0, Max=13.5, **{"To Min": 1.0, "To Max": 0.0}).outputs[0]
    diamond = mathnode(tr, "SINE", mathnode(tr, "ADD", mathnode(tr, "MULTIPLY", p_z, 3.0), -t * 50.0), 0.0)
    diamond_m = node(tr, "MapRange", Value=diamond, Min=-1.0, Max=1.0, **{"To Min": 0.65, "To Max": 1.30}).outputs[0]
    front_only = mathnode(tr, "SUBTRACT", 1.0, backface)
    p_alpha = mathnode(tr, "MULTIPLY", mathnode(tr, "MULTIPLY", core_pow, tail_fade), front_only)
    em_col = node(tr, "MixRGB", Fac=core_pow)
    em_col.inputs[1].default_value = (0.08, 0.44, 1.0, 1)
    em_col.inputs[2].default_value = (0.90, 0.97, 1.0, 1)
    em = node(tr, "Emission")
    tr.links.new(em_col.outputs[0], em.inputs["Color"])
    tr.links.new(mathnode(tr, "MULTIPLY", diamond_m, 62.0 if t >= 26.4 else 1.5), em.inputs["Strength"])
    p_mix = node(tr, "MixShader", Fac=p_alpha)
    tr.links.new(node(tr, "BsdfTransparent").outputs[0], p_mix.inputs[1])
    tr.links.new(em.outputs[0], p_mix.inputs[2])
    node(tr, "OutputMaterial", Surface=p_mix.outputs[0])

    # -------------------- HARD-SURFACE SPACECRAFT, THERMAL TILES, DATA CORE, SUIT --------------------
    # Weathered dark ceramic heat-shield belly tiles (replaces bright white paper-plane boxes!)
    heatshield = mat("Heatshield", (0.042, 0.048, 0.055), 0.52, 0.18, 0, 0.004)
    tr = heatshield.node_tree
    hp = tr.nodes["Principled BSDF"]
    hpos = node(tr, "TexCoord").outputs["Object"]
    hgrain = node(tr, "TexNoise", Vector=hpos, Scale=18.0, Detail=6.0).outputs[0]
    tr.links.new(
        node(tr, "MapRange", Value=hgrain, Min=0.25, Max=0.75, **{"To Min": 0.34, "To Max": 0.68}).outputs[0],
        hp.inputs["Roughness"],
    )

    # Weathered off-white titanium orbital hull
    hull = mat("Zirconia", (0.52, 0.55, 0.58), 0.34, 0.32, 0, 0.0025, coat=0.25)
    tr = hull.node_tree
    up = tr.nodes["Principled BSDF"]
    upos = node(tr, "TexCoord").outputs["Object"]
    ugrime = node(tr, "TexNoise", Vector=upos, Scale=4.5, Detail=6.0, Roughness=0.65).outputs[0]
    ucol = node(tr, "MixRGB", Fac=node(tr, "MapRange", Value=ugrime, Min=0.35, Max=0.75, **{"To Min": 0.0, "To Max": 0.38}).outputs[0])
    ucol.inputs[1].default_value = (0.58, 0.61, 0.64, 1)
    ucol.inputs[2].default_value = (0.24, 0.27, 0.30, 1)
    tr.links.new(ucol.outputs[0], up.inputs["Base Color"])

    case = mat("Recorder enamel", (0.86, 0.102, 0.004), 0.26, 0.4)
    cloth = mat("Woven pressure liner", (0.56, 0.59, 0.58), 0.68)
    for m, freq, dist_b in [(case, 115, 0.0007), (cloth, 540, 0.00038)]:
        tr = m.node_tree
        bp = tr.nodes["Principled BSDF"]
        pos = node(tr, "TexCoord").outputs["Object"]
        grain = node(tr, "TexNoise", Vector=pos, Scale=freq, Detail=4.0).outputs[0]
        tr.links.new(
            node(tr, "Bump", Height=grain, Strength=0.33, Distance=dist_b).outputs[0],
            bp.inputs["Normal"],
        )
        if m == case:
            wet = node(tr, "TexNoise", Vector=pos, Scale=23.0, Detail=6.0).outputs[0]
            tr.links.new(
                node(tr, "MapRange", Value=wet, Min=0.29, Max=0.69, **{"To Min": 0.09, "To Max": 0.43}).outputs[0],
                bp.inputs["Roughness"],
            )
            bp.inputs["Coat Weight"].default_value = 0.55
            bp.inputs["Coat Roughness"].default_value = 0.11
            xyz = node(tr, "SeparateXYZ", Vector=pos)
            edge = [
                node(tr, "MapRange", Value=mathnode(tr, "ABSOLUTE", xyz.outputs[i], 0), Min=h - 0.048, Max=h - 0.002).outputs[0]
                for i, h in enumerate((0.555, 0.34, 0.335))
            ]
            mask = mathnode(tr, "ADD", edge[0], mathnode(tr, "ADD", edge[1], edge[2]))
            wear = node(
                tr, "MixRGB",
                Fac=node(tr, "MapRange", Value=mathnode(tr, "ADD", mask, grain), Min=1.76, Max=1.96).outputs[0],
            )
            wear.inputs[1].default_value = (0.86, 0.102, 0.004, 1)
            wear.inputs[2].default_value = (0.37, 0.41, 0.43, 1)
            tr.links.new(wear.outputs[0], bp.inputs["Base Color"])

    # Pulsing amber/red industrial warning strobe inside cargo bay during crisis!
    strobe = 2.0 + 18.0 * (max(0.0, math.sin(t * 9.5)) ** 4)
    return dict(
        water=water,
        wave=wave,
        surge_roller=surge_roller,
        mist_veil=mist_veil,
        blast_vol=blast_vol,
        plume=plume,
        heatshield=heatshield,
        cloth=cloth,
        case=case,
        white=hull,
        black=mat("Carbon", (0.015, 0.019, 0.025), 0.34, 0.46, 0, 0.0025),
        steel=mat("Nickel", (0.14, 0.17, 0.19), 0.26, 0.85, 0, 0.004),
        glass=mat("Quartz", (0.010, 0.032, 0.048), 0.075, 0.82, coat=0.6),
        orange=mat("Rescue", (0.90, 0.13, 0.008), 0.32, 0.20),
        red=mat("Beacon", (1.0, 0.01, 0.002), 0.16, 0, 15 + 130 * max(0, math.cos(t * 6)) ** 4),
        lamp=mat("BayAmber", (1.0, 0.42, 0.09), 0.25, 0, 6.5),
        strobe=mat("HazardStrobe", (1.0, 0.14, 0.02), 0.2, 0, strobe),
        ice=mat("RunningLights", (0.45, 0.82, 1.0), 0.2, 0, 8),
        plasma=mat("IonCore", (0.45, 0.84, 1.0), 0.15, 0, 95 if t >= 26.4 else 2.0),
    )
