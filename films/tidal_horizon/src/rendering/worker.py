"""Headless Blender Cycles frame worker supporting AUTO, OPTIX, CUDA, and CPU backends.

Usage (invoked via dispatcher.py or directly):
    blender -b --python-exit-code 1 -P src/rendering/worker.py -- \\
        --backend AUTO --out-dir ../../build/tidal_horizon/raw 12 109 223
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
import bpy

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import BLEND_FILE, RAW_DIR
from src.scenes.build import configure_scene, setup_frame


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


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description="Build and render explicit Tidal Horizon frames."
    )
    parser.add_argument(
        "--backend", default="AUTO", choices=["AUTO", "OPTIX", "CUDA", "CPU"]
    )
    parser.add_argument("--out-dir", default=str(RAW_DIR))
    parser.add_argument(
        "--yield-if-busy",
        action="store_true",
        help="Stop early if another compute process starts on this GPU.",
    )
    parser.add_argument(
        "--save-blend",
        action="store_true",
        help="Save packed hero snapshot .blend when rendering frame 804.",
    )
    parser.add_argument("frames", nargs="+", type=int)
    args = parser.parse_args(argv)

    scene, active_backend = configure_scene(args.backend)
    out_dir = Path(args.out_dir).resolve()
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
        setup_frame(scene, frame)
        if args.save_blend and frame == 804:
            BLEND_FILE.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_FILE))
        part_path = out_dir / f"{frame:04d}.part.png"
        final_path = out_dir / f"{frame:04d}.png"
        scene.render.filepath = str(part_path)
        bpy.ops.render.render(write_still=True)
        os.replace(part_path, final_path)
        print("FRAME", frame, f"{time.time() - t0:.2f}", flush=True)


if __name__ == "__main__":
    main()
