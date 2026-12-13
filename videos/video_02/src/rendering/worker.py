"""Headless Blender entry point; evaluate the shared clock once per exposure."""

import sys, os, time, subprocess
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.scenes.build import build
from src.config import RAW


def device(scene, backend):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in (["OPTIX", "CUDA", "CPU"] if backend == "AUTO" else [backend]):
        if kind == "CPU":
            scene.cycles.device = "CPU"
            scene.cycles.denoising_use_gpu = False
            return
        prefs.compute_device_type = kind
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = dev.type == kind
        if any(d.use for d in prefs.devices):
            scene.cycles.device = "GPU"
            print(kind, [d.name for d in prefs.devices if d.use], flush=True)
            return
    raise RuntimeError(backend)


def main():
    backend, *frames = sys.argv[sys.argv.index("--") + 1 :]
    scene, sample = build()
    device(scene, backend)
    RAW.mkdir(parents=True, exist_ok=True)
    gpu_id = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    for f in map(int, frames):
        if scene.cycles.device == "GPU" and gpu_id.isdigit():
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
                    stderr=subprocess.DEVNULL,
                )
                if set(pids.split()) - {str(os.getpid())}:
                    break
            except Exception:
                pass
        start = time.monotonic()
        sample(f)
        scene.render.filepath = str(RAW / f"{f:04}.png")
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    main()
