"""Assemble and pack the complete Cycles scene into build/example_1/example_1.blend.

Usage:
    blender -b --python-exit-code 1 -P src/scenes/build.py
    blender -b --python-exit-code 1 -P src/scenes/build.py -- --macro
"""

import argparse
from pathlib import Path
import random
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import BLEND_FILE, FPS, FRAME_COUNT, RESOLUTION, ensure_dirs
from src.scenes import act1_impact


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build packed Blender Cycles scene.")
    parser.add_argument(
        "--macro",
        action="store_true",
        help="Build Act I only (for re-baking assets/plates/viewport.png).",
    )
    parser.add_argument(
        "--out",
        default=str(BLEND_FILE),
        help="Output .blend path (default: build/example_1/example_1.blend).",
    )
    args = parser.parse_args(argv)

    ensure_dirs()
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU"
    s.cycles.samples = 12
    s.render.use_persistent_data = True
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 12
    s.cycles.denoiser = "OPTIX"
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 9
    s.cycles.transmission_bounces = 7
    s.cycles.transparent_max_bounces = 24
    s.cycles.sample_clamp_indirect = 7
    s.render.resolution_x, s.render.resolution_y = RESOLUTION
    s.render.resolution_percentage = 100
    s.render.fps = FPS
    s.frame_end = FRAME_COUNT
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = 0.32
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Void")
    s.world.color = (0.001, 0.003, 0.008)

    mods = [act1_impact]
    if not args.macro:
        from src.scenes import act2_studio, act3_metropolis

        mods.extend([act2_studio, act3_metropolis])

    for mod, (start_frame, end_frame) in zip(mods, [(1, 270), (271, 540), (541, 1020)]):
        random.seed(start_frame)
        existing = set(s.objects)
        mod.build()
        coll = bpy.data.collections.new(mod.__name__.split(".")[-1])
        s.collection.children.link(coll)
        for obj in set(s.objects) - existing:
            coll.objects.link(obj)
            s.collection.objects.unlink(obj)
            if obj.type == "CAMERA":
                continue
            for frame, hidden in [
                (start_frame - 1, True),
                (start_frame, False),
                (end_frame, False),
                (end_frame + 1, True),
            ]:
                obj.hide_render = hidden
                obj.keyframe_insert("hide_render", frame=frame)

    s.camera = list(s.timeline_markers)[0].camera
    s.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"Saved packed Blender scene to {out_path}")


if __name__ == "__main__":
    main()
