"""Headless Blender 4.2 scene configuration, per-frame assembly, and snapshot export.

Usage:
    blender -b --python-exit-code 1 -P src/scenes/build.py
    blender -b --python-exit-code 1 -P src/scenes/build.py -- --frame 804
"""

import argparse
from pathlib import Path
import sys
import bpy

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import BLEND_FILE, BUILD_DIR, FPS, FRAME_COUNT, RESOLUTION, ensure_dirs
from src.core import stage
from src.core.timeline import pose, radians

CUT_TIMES = (10, 23, 23.75, 24.8, 26.4)


def _try_gpu_backend(prefs, backend):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
    except Exception:
        return False
    enabled = 0
    for dev in prefs.devices:
        use = dev.type == backend
        dev.use = use
        enabled += int(use)
    return enabled > 0


def configure_device(scene, backend="AUTO"):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if backend == "AUTO":
        for candidate in ("OPTIX", "CUDA"):
            if _try_gpu_backend(prefs, candidate):
                scene.cycles.device = "GPU"
                scene.cycles.denoiser = (
                    "OPTIX" if candidate == "OPTIX" else "OPENIMAGEDENOISE"
                )
                return candidate
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        return "CPU"

    if backend == "CPU":
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        return "CPU"

    if not _try_gpu_backend(prefs, backend):
        raise RuntimeError(
            f"No Cycles {backend} devices available: {[(d.name, d.type) for d in prefs.devices]}"
        )
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX" if backend == "OPTIX" else "OPENIMAGEDENOISE"
    return backend


def configure_scene(backend="AUTO"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("Miller")
    sc.render.engine = "CYCLES"
    active_backend = configure_device(sc, backend)
    sc.cycles.samples = 12
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.07
    sc.render.image_settings.compression = 8
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.use_motion_blur = True
    sc.frame_end = FRAME_COUNT
    sc.render.use_persistent_data = False
    sc.render.fps = FPS
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = RESOLUTION
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.file_format = "PNG"
    return sc, active_backend


def setup_frame(sc, frame):
    t = (frame - 1) / FPS
    bpy.data.batch_remove(list(bpy.data.objects))
    bpy.data.orphans_purge(do_recursive=True)
    camera = bpy.data.cameras.new("65 mm")
    camera.clip_end = 90000
    camera.clip_start = 0.035
    cam = sc.camera = stage.obj("POV", camera)
    sc.render.motion_blur_shutter = 0.18 if t >= 26.4 else 0.32
    lens = 30
    for dt in (-0.5, 0.5, 0):
        sample = t + dt / FPS
        if any(min(t, sample) < cut <= max(t, sample) for cut in CUT_TIMES):
            sample = t
        pos, yaw, pitch, roll, lens = pose(sample)
        cam.location = pos
        cam.rotation_euler = (radians(90 + pitch), radians(roll), -radians(yaw))
        cam.rotation_mode = "YXZ"
        cam.keyframe_insert("location", frame=frame + dt)
        cam.keyframe_insert("rotation_euler", frame=frame + dt)
    sc.frame_set(frame)
    camera.lens = lens
    stage.setup(t, cam.location)
    return cam


def save_snapshot(sc, frame=804, out_path=None):
    ensure_dirs(BUILD_DIR)
    setup_frame(sc, frame)
    target = Path(out_path) if out_path else BLEND_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    print(f"Saved packed scene snapshot (frame {frame}) to {target}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Build and pack a hero snapshot .blend for Tidal Horizon."
    )
    parser.add_argument("--frame", type=int, default=804, help="Snapshot frame number.")
    parser.add_argument(
        "--out", default=str(BLEND_FILE), help="Output .blend path."
    )
    args = parser.parse_args(argv)
    sc, _ = configure_scene("CPU")
    save_snapshot(sc, frame=args.frame, out_path=args.out)


if __name__ == "__main__":
    main()
