"""Relativistic Cycles shaders: Gargantua solar plasma, Doppler beaming, dark spacecraft, 5D Tesseract."""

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


def mathnode(tree, op, a, b=0.0):
    n = node(tree, "Math")
    n.operation = op
    for i, v in enumerate([a, b]):
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def vecmath(tree, op, a, b=(0.0, 0.0, 0.0)):
    n = node(tree, "VectorMath")
    n.operation = op
    for i, v in enumerate([a, b]):
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def pbr(name, color, rough=0.32, metal=0.2, emit=0.0, emit_col=None, bump=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tr = m.node_tree
    p = tr.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Emission Color"].default_value = (*(emit_col or color), 1.0)
    p.inputs["Emission Strength"].default_value = emit
    p.inputs["Coat Weight"].default_value = coat
    if bump:
        pos = node(tr, "TexCoord").outputs["Object"]
        n = node(tr, "TexNoise", Vector=pos, Scale=14.0, Detail=6.0, Roughness=0.62)
        b = node(tr, "Bump", Height=n.outputs[0], Strength=0.35, Distance=bump)
        tr.links.new(b.outputs[0], p.inputs["Normal"])
    return m


def _build_accretion_material(name, t, gain=11.5, doppler_strength=0.68, is_halo=False):
    """Luminous superheated solar-plasma Keplerian disk & Einstein lensing shader calibrated to AgX HDR.

    Glows like incandescent stellar gas — rich molten orange-gold filaments transitioning seamlessly
    to blazing ivory-gold on the approaching (-X) Doppler side, fading gossamer-soft into starry space!
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    tr = m.node_tree
    tr.nodes.clear()

    uv = node(tr, "TexCoord").outputs["UV"]
    sep_uv = node(tr, "SeparateXYZ", Vector=uv)
    u_ang = sep_uv.outputs["X"]
    v_rad = sep_uv.outputs["Y"]

    omega = mathnode(tr, "DIVIDE", 0.14, mathnode(tr, "ADD", v_rad, 0.20))
    u_rot = mathnode(tr, "ADD", u_ang, mathnode(tr, "MULTIPLY", omega, t))
    comb = node(tr, "CombineXYZ", X=u_rot, Y=v_rad, Z=0.0)

    tex = node(tr, "TexImage", Vector=comb.outputs[0])
    tex.image = image("plasma", "Non-Color")
    tex.extension = "REPEAT"
    sep_c = node(tr, "SeparateColor", Color=tex.outputs[0])
    heat = sep_c.outputs["Red"]
    filaments = sep_c.outputs["Green"]
    density = sep_c.outputs["Blue"]

    # Subtle large-scale gaseous turbulence (smooth enough to read as glowing plasma, never woodgrain!)
    opos = node(tr, "TexCoord").outputs["Object"]
    anim_pos = vecmath(tr, "ADD", opos, (t * 18.0, -t * 10.0, 0.0))
    n_micro = node(tr, "TexNoise", Vector=anim_pos, Scale=0.014, Detail=5.0, Roughness=0.58).outputs[0]
    micro_mod = node(tr, "MapRange", Value=n_micro, Min=0.22, Max=0.80, **{"To Min": 0.58, "To Max": 1.32}).outputs[0]

    # Relativistic Doppler beaming: approaching (-X) blazes ivory-gold; receding (+X) shifts deep molten amber-crimson
    ox = node(tr, "SeparateXYZ", Vector=opos).outputs["X"]
    doppler_u = node(tr, "MapRange", Value=ox, Min=-340.0, Max=340.0, **{"To Min": 1.0, "To Max": 0.0}).outputs[0]
    doppler_gain = node(
        tr, "MapRange", Value=doppler_u, Min=0.0, Max=1.0,
        **{"To Min": 1.0 - 0.55 * doppler_strength, "To Max": 1.0 + 0.85 * doppler_strength},
    ).outputs[0]

    # Luminous blackbody plasma spectrum (NO dark muddy brown! Deep fiery ember -> solar gold -> blazing ivory!)
    temp_sig = mathnode(
        tr, "ADD",
        mathnode(tr, "MULTIPLY", heat, 0.78),
        mathnode(tr, "MULTIPLY", doppler_u, 0.28),
    )
    ramp = tr.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.04
    cr.elements[0].color = (0.72, 0.10, 0.008, 1.0)
    cr.elements[1].position = 0.34
    cr.elements[1].color = (1.0, 0.38, 0.045, 1.0)
    e2 = cr.elements.new(0.64)
    e2.color = (1.0, 0.74, 0.28, 1.0)
    e3 = cr.elements.new(0.86)
    e3.color = (1.0, 0.93, 0.76, 1.0)
    e4 = cr.elements.new(0.97)
    e4.color = (1.0, 0.99, 0.96, 1.0)
    tr.links.new(temp_sig, ramp.inputs["Fac"])

    # Gossamer smooth outer radial dissolution (ZERO hard edge cliff on either disk or lensing halo!)
    dens_mod = mathnode(tr, "MULTIPLY", density, micro_mod)
    if is_halo:
        # Smoothly dissolve outer Einstein crown into starry black space while staying luminous near the shadow!
        halo_fade = mathnode(
            tr, "POWER",
            node(tr, "MapRange", Value=v_rad, Min=0.0, Max=0.88, **{"To Min": 1.0, "To Max": 0.0}).outputs[0],
            2.25,
        )
        dens_mod = mathnode(tr, "MULTIPLY", dens_mod, halo_fade)
        alpha_scale = 0.74
    else:
        # Inner equatorial belt denser (0.98) so it slices cleanly IN FRONT of the pitch-black Event Horizon!
        disk_fade = mathnode(
            tr, "POWER",
            node(tr, "MapRange", Value=v_rad, Min=0.0, Max=0.96, **{"To Min": 1.0, "To Max": 0.0}).outputs[0],
            1.45,
        )
        dens_mod = mathnode(tr, "MULTIPLY", dens_mod, disk_fade)
        alpha_scale = 0.96

    alpha = mathnode(tr, "MINIMUM", 0.985, mathnode(tr, "MULTIPLY", dens_mod, alpha_scale))

    hot_boost = mathnode(tr, "ADD", 0.38, mathnode(tr, "MULTIPLY", filaments, 1.55))
    strength = mathnode(tr, "MULTIPLY", mathnode(tr, "MULTIPLY", doppler_gain, hot_boost), gain)
    em = node(tr, "Emission", Color=ramp.outputs["Color"], Strength=strength)

    # Pure translucent glowing gas: dense incandescent inner belt occludes Event Horizon; wispy outer edge reveals stars!
    mix = node(tr, "MixShader", Fac=alpha)
    tr.links.new(node(tr, "BsdfTransparent").outputs[0], mix.inputs[1])
    tr.links.new(em.outputs[0], mix.inputs[2])
    node(tr, "OutputMaterial", Surface=mix.outputs[0])
    return m


def materials(t):
    in_tesseract = t >= 24.3

    # -------------------- WORLD BACKGROUND --------------------
    w = bpy.context.scene.world
    w.use_nodes = True
    tr = w.node_tree
    tr.nodes.clear()
    if not in_tesseract:
        horizon_dark = 1.0 - smooth(22.5, 23.58, t)
        tex = node(tr, "TexEnvironment")
        tex.image = image("stars")
        bg = node(tr, "Background", Color=tex.outputs[0], Strength=1.20 * horizon_dark)
        node(tr, "OutputWorld", Surface=bg.outputs[0])
    else:
        bg = node(tr, "Background", Color=(0.007, 0.004, 0.0015, 1.0), Strength=0.25)
        vol = node(tr, "VolumeScatter")
        vol.inputs["Color"].default_value = (1.0, 0.74, 0.38, 1.0)
        vol.inputs["Density"].default_value = 0.0022 * smooth(24.3, 25.0, t)
        vol.inputs["Anisotropy"].default_value = 0.76
        out = node(tr, "OutputWorld", Surface=bg.outputs[0])
        tr.links.new(vol.outputs[0], out.inputs["Volume"])

    M = {}

    if not in_tesseract:
        # -------------------- BLACK HOLE CORE & SOFT GOLDEN PHOTON CORONA --------------------
        eh = bpy.data.materials.new("EventHorizon")
        eh.use_nodes = True
        etr = eh.node_tree
        etr.nodes.clear()
        blk = node(etr, "BsdfDiffuse", Color=(0.0, 0.0, 0.0, 1.0), Roughness=1.0)
        node(etr, "OutputMaterial", Surface=blk.outputs[0])
        M["event_horizon"] = eh

        # Soft exponential golden Photon Corona (on behind-shadow annulus UV.Y: 0 at R_EH -> 1 at outer fade!)
        pr = bpy.data.materials.new("PhotonRing")
        pr.use_nodes = True
        pr.cycles.emission_sampling = "NONE"
        ptr = pr.node_tree
        ptr.nodes.clear()
        p_v = node(ptr, "SeparateXYZ", Vector=node(ptr, "TexCoord").outputs["UV"]).outputs["Y"]
        p_fade = mathnode(ptr, "POWER", mathnode(ptr, "MAXIMUM", 0.0, mathnode(ptr, "SUBTRACT", 1.0, p_v)), 3.2)
        blueshift = smooth(22.2, 23.8, t)
        pr_col = (
            1.0 - 0.35 * blueshift,
            0.76 + 0.20 * blueshift,
            0.34 + 0.66 * blueshift,
            1.0,
        )
        pr_em = node(ptr, "Emission", Color=pr_col, Strength=14.0 * (1.0 + 1.5 * blueshift))
        pr_mix = node(ptr, "MixShader", Fac=mathnode(ptr, "MULTIPLY", p_fade, 0.88))
        ptr.links.new(node(ptr, "BsdfTransparent").outputs[0], pr_mix.inputs[1])
        ptr.links.new(pr_em.outputs[0], pr_mix.inputs[2])
        node(ptr, "OutputMaterial", Surface=pr_mix.outputs[0])
        M["photon_ring"] = pr

        # Luminous calibrated solar-plasma accretion disk + seamless 360-deg Einstein lensing halo!
        M["disk_main"] = _build_accretion_material("AccretionMain", t, gain=11.5, doppler_strength=0.68, is_halo=False)
        M["disk_layer"] = _build_accretion_material("AccretionLayer", t + 1.7, gain=4.4, doppler_strength=0.62, is_halo=False)
        M["disk_halo"] = _build_accretion_material("EinsteinHalo", t + 0.5, gain=8.2, doppler_strength=0.65, is_halo=True)

        # Collapsing vacuum Einstein Ring seamless relativistic plasma halo (1 - Facing = bright core, feathered outer edge!)
        cr_m = bpy.data.materials.new("CollapseHalo")
        cr_m.use_nodes = True
        cr_m.cycles.emission_sampling = "NONE"
        ctr = cr_m.node_tree
        ctr.nodes.clear()
        cp = node(ctr, "TexCoord").outputs["Object"]
        cn = node(ctr, "TexNoise", Vector=vecmath(ctr, "ADD", cp, (t * 8.0, -t * 6.0, 0.0)), Scale=0.16, Detail=6.0).outputs[0]
        cf = node(ctr, "MapRange", Value=cn, Min=0.22, Max=0.78, **{"To Min": 0.45, "To Max": 1.0}).outputs[0]
        clw = node(ctr, "LayerWeight", Blend=0.45).outputs["Facing"]
        c_core = mathnode(ctr, "MAXIMUM", 0.0, mathnode(ctr, "SUBTRACT", 1.0, clw))
        c_alpha = mathnode(ctr, "MULTIPLY", mathnode(ctr, "POWER", c_core, 2.2), cf)
        cem = node(ctr, "Emission", Color=(0.72, 0.88, 1.0, 1.0), Strength=mathnode(ctr, "MULTIPLY", cf, 12.0))
        cmix = node(ctr, "MixShader", Fac=c_alpha)
        ctr.links.new(node(ctr, "BsdfTransparent").outputs[0], cmix.inputs[1])
        ctr.links.new(cem.outputs[0], cmix.inputs[2])
        node(ctr, "OutputMaterial", Surface=cmix.outputs[0])
        M["collapse_halo"] = cr_m

        # Translucent sapphire-blue ion exhaust & cold-gas RCS plume (1 - Facing = blazing core, soft plasma edges!)
        rcs_m = bpy.data.materials.new("RCSPlume")
        rcs_m.use_nodes = True
        rcs_m.cycles.emission_sampling = "NONE"
        rtr = rcs_m.node_tree
        rtr.nodes.clear()
        rlw = node(rtr, "LayerWeight", Blend=0.48).outputs["Facing"]
        r_core = mathnode(rtr, "MAXIMUM", 0.0, mathnode(rtr, "SUBTRACT", 1.0, rlw))
        r_fac = mathnode(rtr, "POWER", r_core, 1.9)
        r_col = node(rtr, "MixRGB", Fac=r_fac)
        r_col.inputs[1].default_value = (0.12, 0.45, 1.0, 1.0)
        r_col.inputs[2].default_value = (0.85, 0.95, 1.0, 1.0)
        r_em = node(rtr, "Emission", Color=r_col.outputs[0], Strength=mathnode(rtr, "MULTIPLY", r_fac, 16.0))
        r_mix = node(rtr, "MixShader", Fac=r_fac)
        rtr.links.new(node(rtr, "BsdfTransparent").outputs[0], r_mix.inputs[1])
        rtr.links.new(r_em.outputs[0], r_mix.inputs[2])
        node(rtr, "OutputMaterial", Surface=r_mix.outputs[0])
        M["rcs"] = rcs_m

        # Crisp core blue-white emitter for vacuum ring core
        M["ring_core"] = pbr("RingCore", (0.82, 0.93, 1.0), rough=0.1, metal=0.0, emit=22.0)

        # -------------------- HARD-SURFACE AEROSPACE MATERIALS --------------------
        M["hull"] = pbr("HullWhite", (0.50, 0.52, 0.56), rough=0.34, metal=0.24, bump=0.0025, coat=0.18)
        M["heatshield"] = pbr("Heatshield", (0.022, 0.025, 0.030), rough=0.48, metal=0.26, bump=0.003)
        M["titanium"] = pbr("Titanium", (0.072, 0.082, 0.096), rough=0.26, metal=0.88, bump=0.0025)
        M["gold_foil"] = pbr("GoldKapton", (0.90, 0.62, 0.14), rough=0.22, metal=0.96, bump=0.015)
        M["carbon"] = pbr("Carbon", (0.009, 0.011, 0.014), rough=0.40, metal=0.36, bump=0.0025)
        M["solar"] = pbr("SolarArray", (0.018, 0.045, 0.14), rough=0.14, metal=0.65, coat=0.7)
        M["glass"] = pbr("CanopyGlass", (0.008, 0.020, 0.035), rough=0.05, metal=0.88, coat=0.85)
        M["porthole"] = pbr("Porthole", (1.0, 0.76, 0.42), rough=0.15, metal=0.0, emit=10.0)
        heat_lvl = smooth(15.5, 22.0, t)
        M["hot_nose"] = pbr(
            "HotNose",
            (0.05 + 0.90 * heat_lvl, 0.03 + 0.24 * heat_lvl, 0.02 + 0.04 * heat_lvl),
            rough=0.38,
            metal=0.25,
            emit=20.0 * heat_lvl,
            emit_col=(1.0, 0.34, 0.04),
        )
        M["spark"] = pbr("Spark", (1.0, 0.46, 0.09), rough=0.1, metal=0.0, emit=28.0)
        strobe = 1.2 + 16.0 * (max(0.0, math.sin(t * 11.5)) ** 4)
        M["alarm_red"] = pbr("AlarmRed", (1.0, 0.03, 0.01), rough=0.2, metal=0.0, emit=strobe)
        M["hud_cyan"] = pbr("HudCyan", (0.14, 0.76, 1.0), rough=0.15, metal=0.0, emit=3.8)
        M["hud_amber"] = pbr("HudAmber", (1.0, 0.50, 0.08), rough=0.15, metal=0.0, emit=4.8)
    else:
        # -------------------- ACT III: 5D GOLDEN TESSERACT CATHEDRAL --------------------
        M["tess_dark"] = pbr("TessObsidian", (0.014, 0.012, 0.010), rough=0.24, metal=0.84, bump=0.003, coat=0.45)
        M["tess_gold"] = pbr("TessGold", (0.72, 0.50, 0.18), rough=0.26, metal=0.94, bump=0.002)

        tl_m = bpy.data.materials.new("TimelineStrand")
        tl_m.use_nodes = True
        tl_m.cycles.emission_sampling = "NONE"
        ttr = tl_m.node_tree
        ttr.nodes.clear()
        tp = node(ttr, "NewGeometry").outputs["Position"]
        ty = node(ttr, "SeparateXYZ", Vector=tp).outputs["Y"]
        tz = node(ttr, "SeparateXYZ", Vector=tp).outputs["Z"]
        pulse = mathnode(
            ttr, "SINE",
            mathnode(ttr, "ADD", mathnode(ttr, "MULTIPLY", ty, 0.14), mathnode(ttr, "ADD", mathnode(ttr, "MULTIPLY", tz, 0.09), -t * 3.8)),
        )
        p_fac = node(ttr, "MapRange", Value=pulse, Min=-1.0, Max=1.0, **{"To Min": 0.16, "To Max": 1.0}).outputs[0]
        t_col = node(ttr, "MixRGB", Fac=p_fac)
        t_col.inputs[1].default_value = (0.85, 0.30, 0.03, 1.0)
        t_col.inputs[2].default_value = (1.0, 0.86, 0.54, 1.0)
        t_em = node(ttr, "Emission", Color=t_col.outputs[0], Strength=mathnode(ttr, "MULTIPLY", p_fac, 12.5))
        t_mix = node(ttr, "MixShader", Fac=mathnode(ttr, "ADD", 0.30, mathnode(ttr, "MULTIPLY", p_fac, 0.58)))
        ttr.links.new(node(ttr, "BsdfTransparent").outputs[0], t_mix.inputs[1])
        ttr.links.new(t_em.outputs[0], t_mix.inputs[2])
        node(ttr, "OutputMaterial", Surface=t_mix.outputs[0])
        M["tess_strand"] = tl_m

        cu_m = bpy.data.materials.new("TimelineCurtain")
        cu_m.use_nodes = True
        cu_m.cycles.emission_sampling = "NONE"
        qtr = cu_m.node_tree
        qtr.nodes.clear()
        qp = node(qtr, "NewGeometry").outputs["Position"]
        qy = node(qtr, "SeparateXYZ", Vector=qp).outputs["Y"]
        qz = node(qtr, "SeparateXYZ", Vector=qp).outputs["Z"]
        bands = mathnode(qtr, "SINE", mathnode(qtr, "ADD", mathnode(qtr, "MULTIPLY", qz, 2.4), mathnode(qtr, "MULTIPLY", qy, 0.08)))
        b_fac = node(qtr, "MapRange", Value=bands, Min=-0.2, Max=1.0, **{"To Min": 0.0, "To Max": 0.18}).outputs[0]
        q_em = node(qtr, "Emission", Color=(1.0, 0.66, 0.22, 1.0), Strength=2.8)
        q_mix = node(qtr, "MixShader", Fac=b_fac)
        qtr.links.new(node(qtr, "BsdfTransparent").outputs[0], q_mix.inputs[1])
        qtr.links.new(q_em.outputs[0], q_mix.inputs[2])
        node(qtr, "OutputMaterial", Surface=q_mix.outputs[0])
        M["tess_curtain"] = cu_m

        # Ultra-delicate translucent crystalline sapphire harmonic filaments (zero opaque matte ribbons!)
        cy_m = bpy.data.materials.new("TessCyan")
        cy_m.use_nodes = True
        cy_m.cycles.emission_sampling = "NONE"
        ytr = cy_m.node_tree
        ytr.nodes.clear()
        y_em = node(ytr, "Emission", Color=(0.68, 0.88, 1.0, 1.0), Strength=12.0)
        y_mix = node(ytr, "MixShader", Fac=0.52)
        ytr.links.new(node(ytr, "BsdfTransparent").outputs[0], y_mix.inputs[1])
        ytr.links.new(y_em.outputs[0], y_mix.inputs[2])
        node(ytr, "OutputMaterial", Surface=y_mix.outputs[0])
        M["tess_cyan"] = cy_m

        M["singularity"] = pbr("SingularityCore", (1.0, 0.80, 0.40), rough=0.1, metal=0.0, emit=22.0)
        M["dust"] = pbr("GoldenDust", (1.0, 0.78, 0.36), rough=0.2, metal=0.0, emit=12.0)

    return M
