"""Headless Blender Cycles frame worker supporting AUTO, OPTIX, CUDA, and CPU backends.

Usage (invoked via dispatcher.py or directly):
    blender -b ../../build/example_1/example_1.blend --python-exit-code 1 -P src/rendering/worker.py -- \\
        --backend AUTO --out-dir ../../build/example_1/raw 30 74 143
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
import bpy


def _gpu_still_free(gpu_id):
    if not gpu_id or not gpu_id.isdigit():
        return True
    try:
        pids = subprocess.check_output(
            [
                "nvidia-smi",
                "-i",
                gpu_id,
                "--query-compute-apps=pid",
                "--format=csv,noheader",
            ],
            text=True,
        )
    except Exception:
        return True
    return all(int(pid) == os.getpid() for pid in pids.split())


def _try_gpu_backend(prefs, backend):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
    except Exception:
        return False
    enabled = 0
    for dev in prefs.devices:
        use = dev.type == backend
        dev.use = use
        enabled += int(use)
    return enabled > 0


def _configure_device(scene, backend):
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


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render explicit frame numbers.")
    parser.add_argument(
        "--backend", default="AUTO", choices=["AUTO", "OPTIX", "CUDA", "CPU"]
    )
    parser.add_argument("--out-dir", default="//raw")
    parser.add_argument(
        "--yield-if-busy",
        action="store_true",
        help="Stop early if another compute process starts on this GPU.",
    )
    parser.add_argument("frames", nargs="+", type=int)
    args = parser.parse_args(argv)

    scene = bpy.context.scene
    active_backend = _configure_device(scene, args.backend)
    out_dir = Path(bpy.path.abspath(args.out_dir))
    out_dir.mkdir(parents=True, exist_ok=True)
    gpu_id = os.environ.get("CUDA_VISIBLE_DEVICES", "")

    for frame in args.frames:
        if (
            args.yield_if_busy
            and active_backend != "CPU"
            and not _gpu_still_free(gpu_id)
        ):
            break
        t0 = time.time()
        scene.frame_set(frame)
        scene.render.filepath = str(out_dir / f"{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("FRAME", frame, f"{time.time() - t0:.2f}", flush=True)


if __name__ == "__main__":
    main()
