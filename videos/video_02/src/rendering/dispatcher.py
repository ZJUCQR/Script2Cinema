"""Local and optional remote SSH multi-GPU Cycles frame dispatcher.

Examples:
    # Render 16 preview keyframes locally (auto-detects OptiX -> CUDA -> CPU)
    python3 -m src.rendering.dispatcher

    # Render all 1,080 frames across local GPUs 0 and 1
    python3 -m src.rendering.dispatcher --full --gpus 0,1

    # Render selected frames on CPU
    python3 -m src.rendering.dispatcher --backend CPU 28 349 952

    # Optional remote SSH multi-GPU farm
    python3 -m src.rendering.dispatcher --full --remote-host gpu-node --remote-blender /path/to/blender
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import COUNT, FILM, PREVIEW_FRAMES, RAW, TEXTURES

WORKER_SCRIPT = Path(__file__).resolve().parent / "worker.py"


def _find_blender(override=None):
    cand = override or os.environ.get("BLENDER_BIN") or shutil.which("blender")
    if cand:
        return cand
    raise FileNotFoundError(
        "Blender executable not found. Add 'blender' to PATH or set BLENDER_BIN."
    )


def _query_idle_gpus(remote_host=None, exclude=()):
    cmd = [
        "nvidia-smi",
        "--query-gpu=index,memory.used,utilization.gpu",
        "--format=csv,noheader",
    ]
    if remote_host:
        cmd = ["ssh", remote_host, " ".join(cmd)]
    try:
        rows = sp.check_output(cmd, text=True, stderr=sp.DEVNULL)
    except Exception:
        return []
    excluded = set(exclude)
    ids = []
    for line in rows.splitlines():
        if not line.strip():
            continue
        idx, mem, util = [int(part.split()[0]) for part in line.split(",")]
        if idx not in excluded and mem < 500 and util == 0:
            ids.append(str(idx))
    return ids


def _dispatch_local(pending, backend, blender_bin, gpus, threads):
    RAW.mkdir(parents=True, exist_ok=True)
    detected = gpus if gpus is not None else _query_idle_gpus()
    if backend == "CPU" or (backend == "AUTO" and not detected):
        cmd = [
            blender_bin,
            "-b",
            *(["-t", str(threads)] if threads else []),
            "--python-exit-code",
            "1",
            "-P",
            str(WORKER_SCRIPT),
            "--",
            "CPU",
            *map(str, pending),
        ]
        print(f"CPU render: {len(pending)} frame(s)", flush=True)
        sp.run(cmd, check=True)
        return

    gpu_list = detected or ["0"]
    chunks = [pending[i :: len(gpu_list)] for i in range(len(gpu_list))]

    def run_gpu(gpu_id, chunk):
        if not chunk:
            return
        env = os.environ.copy()
        env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
        cmd = [
            blender_bin,
            "-b",
            "-t",
            str(threads or 6),
            "--python-exit-code",
            "1",
            "-P",
            str(WORKER_SCRIPT),
            "--",
            backend,
            *map(str, chunk),
        ]
        print(f"{backend} GPU {gpu_id}: {len(chunk)} frame(s)", flush=True)
        sp.run(cmd, env=env, check=True)

    with ThreadPoolExecutor(len(gpu_list)) as pool:
        futs = [pool.submit(run_gpu, g, c) for g, c in zip(gpu_list, chunks)]
        for fut in as_completed(futs):
            fut.result()


def _dispatch_remote(pending, host, remote_dir, remote_blender, backend, exclude, threads):
    RAW.mkdir(parents=True, exist_ok=True)
    folder = f"{remote_dir}/videos/video_02"
    sp.run(["ssh", host, f"mkdir -p {folder} {remote_dir}/build/video_02"], check=True)
    for src, dest in [(FILM / "src", folder), (TEXTURES, f"{remote_dir}/build/video_02")]:
        sp.run(
            ["rsync", "-a", "--exclude=__pycache__", str(src), f"{host}:{dest}/"],
            check=True,
        )

    def render(job):
        gpu, frames = job
        if not frames:
            return []
        print(host, gpu, len(frames), flush=True)
        log = f"{folder}/{gpu}.log"
        sp.run(
            [
                "ssh",
                host,
                f"cd {folder} && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES={gpu} "
                f"{remote_blender} -b -t {threads or 6} --python-exit-code 1 "
                f"-P src/rendering/worker.py -- {backend} "
                + " ".join(map(str, frames))
                + f" > {gpu}.log 2>&1",
            ],
            check=True,
        )
        out = sp.check_output(["ssh", host, f"grep ^FRAME {log} || true"], text=True)
        done = [int(line.split()[1]) for line in out.splitlines()]
        if done:
            sp.run(
                [
                    "rsync",
                    "-aI",
                    *[f"{host}:{remote_dir}/build/video_02/raw/{f:04}.png" for f in done],
                    str(RAW) + "/",
                ],
                check=True,
            )
        return done

    remaining = list(pending)
    while remaining:
        cards = ["0"] if backend == "CPU" else _query_idle_gpus(host, exclude)
        if not cards:
            raise RuntimeError(f"No idle GPUs available on {host}")
        with ThreadPoolExecutor(len(cards)) as pool:
            done = {
                f
                for group in pool.map(
                    render,
                    [(g, remaining[i :: len(cards)]) for i, g in enumerate(cards)],
                )
                for f in group
            }
        if not done:
            raise RuntimeError("Stopped: remote workers returned zero frames")
        remaining = [f for f in remaining if f not in done]
        print("Retrieved", len(done), "pending", len(remaining), flush=True)


def main():
    p = argparse.ArgumentParser(description="Render Cycles frames.")
    p.add_argument("--full", action="store_true", help="Render all 1,080 frames.")
    p.add_argument(
        "--backend", choices=["AUTO", "OPTIX", "CUDA", "CPU"], default="AUTO"
    )
    p.add_argument(
        "--blender-bin",
        default=None,
        help="Path to Blender 4.2 executable (defaults to BLENDER_BIN env or PATH).",
    )
    p.add_argument(
        "--gpus",
        default=None,
        help="Comma-separated local GPU indices (e.g. 0 or 0,1).",
    )
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--remote-host", default=os.environ.get("RENDER_HOST"))
    p.add_argument(
        "--remote-dir",
        default=os.environ.get("RENDER_REMOTE_DIR", "~/script2cinema_render"),
    )
    p.add_argument(
        "--remote-blender",
        default=os.environ.get("REMOTE_BLENDER_BIN", "blender"),
    )
    p.add_argument("--exclude-gpus", default="")
    p.add_argument("frames", nargs="*", type=int)
    args = p.parse_args()

    pending = list(range(1, COUNT + 1) if args.full else (args.frames or PREVIEW_FRAMES))
    if args.remote_host:
        exclude = [int(x) for x in args.exclude_gpus.split(",") if x.strip()]
        _dispatch_remote(
            pending,
            args.remote_host,
            args.remote_dir,
            args.remote_blender,
            args.backend,
            exclude,
            args.threads,
        )
    else:
        blender_bin = _find_blender(args.blender_bin)
        gpus = (
            [x.strip() for x in args.gpus.split(",") if x.strip()]
            if args.gpus
            else None
        )
        _dispatch_local(pending, args.backend, blender_bin, gpus, args.threads)


if __name__ == "__main__":
    main()
