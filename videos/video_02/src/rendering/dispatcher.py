"""Local and optional remote SSH multi-GPU Cycles frame dispatcher for Video 02.

Examples:
    # Render 16 preview keyframes locally (auto-detects OptiX -> CUDA -> CPU)
    python3 -m src.rendering.dispatcher

    # Render all 1,080 frames across local GPUs 0 and 1
    python3 -m src.rendering.dispatcher --full --gpus 0,1

    # Render selected frames on CPU
    python3 -m src.rendering.dispatcher --backend CPU 12 223 804

    # Optional remote SSH multi-GPU farm
    python3 -m src.rendering.dispatcher --full --remote-host gpu-node --remote-blender ~/blender/blender
"""

import argparse
import concurrent.futures
import os
from pathlib import Path
import subprocess as sp
import sys
import threading
import time

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import (
    FRAME_COUNT,
    MAPS_DIR,
    PREVIEW_FRAMES,
    RAW_DIR,
    SRC_DIR,
    ensure_dirs,
    find_executable,
)

WORKER_SCRIPT = Path(__file__).resolve().parent / "worker.py"


def _ensure_maps():
    for map_name in ("surge.jpg", "foam.jpg", "sky.jpg"):
        path = MAPS_DIR / map_name
        if not path.is_file():
            raise FileNotFoundError(
                f"Procedural map '{path}' not found. Run 'python3 -m src.core.textures' first."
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
        info = sp.check_output(cmd, text=True, stderr=sp.DEVNULL)
    except Exception:
        return []
    excluded = set(exclude)
    ids = []
    for line in info.splitlines():
        if not line.strip():
            continue
        idx, mem, util = [part.strip() for part in line.split(",")]
        if int(idx) in excluded:
            continue
        if int(mem.split()[0]) < 500 and int(util.split()[0]) == 0:
            ids.append(idx)
    return ids


def _journal_path():
    return RAW_DIR / ".render-video_02"


def _filter_remaining(seq, full):
    journal = _journal_path()
    if full and journal.exists():
        done = set(map(int, journal.read_text().split()))
        return [
            f for f in seq if f not in done or not (RAW_DIR / f"{f:04d}.png").is_file()
        ], journal
    return list(seq), journal


def _run_local_worker(cmd, env, journal, journal_lock, full, quiet=False):
    completed = []
    proc = sp.Popen(cmd, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
    assert proc.stdout is not None
    tail = []
    for line in proc.stdout:
        tail.append(line.rstrip())
        if len(tail) > 30:
            tail.pop(0)
        if line.startswith("FRAME "):
            frame_num = int(line.split()[1])
            completed.append(frame_num)
            if full:
                with journal_lock:
                    with journal.open("a") as stream:
                        stream.write(f"{frame_num}\n")
            if not quiet:
                print(line.rstrip(), flush=True)
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(
            f"Blender worker exited with code {ret}:\n" + "\n".join(tail)
        )
    return completed


def _dispatch_local(seq, backend, blender_bin, gpus, threads, full):
    pending, journal = _filter_remaining(seq, full)
    if not pending:
        print("All requested frames already rendered.")
        return

    journal_lock = threading.Lock()
    detected_gpus = gpus if gpus is not None else _query_idle_gpus()
    if backend == "CPU" or (backend == "AUTO" and not detected_gpus):
        cmd = [
            blender_bin,
            "-t",
            str(threads),
            "-b",
            "--python-exit-code",
            "1",
            "-P",
            str(WORKER_SCRIPT),
            "--",
            "--backend",
            "CPU",
            "--out-dir",
            str(RAW_DIR),
            *map(str, pending),
        ]
        print(f"CPU render: {len(pending)} frame(s)", flush=True)
        _run_local_worker(cmd, os.environ.copy(), journal, journal_lock, full)
        return

    gpu_list = detected_gpus or ["0"]
    chunks = [pending[i :: len(gpu_list)] for i in range(len(gpu_list))]

    def run_gpu(gpu_id, chunk):
        if not chunk:
            return []
        env = os.environ.copy()
        env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
        cmd = [
            blender_bin,
            "-t",
            str(threads or 8),
            "-b",
            "--python-exit-code",
            "1",
            "-P",
            str(WORKER_SCRIPT),
            "--",
            "--backend",
            backend,
            "--out-dir",
            str(RAW_DIR),
            *map(str, chunk),
        ]
        print(f"{backend} GPU {gpu_id}: {len(chunk)} frame(s)", flush=True)
        return _run_local_worker(cmd, env, journal, journal_lock, full, quiet=full)

    with concurrent.futures.ThreadPoolExecutor(len(gpu_list)) as pool:
        futures = [
            pool.submit(run_gpu, gpu_id, chunk)
            for gpu_id, chunk in zip(gpu_list, chunks)
        ]
        for fut in concurrent.futures.as_completed(futures):
            fut.result()


def _dispatch_remote(
    seq, host, remote_dir, remote_blender, backend, exclude, threads, full
):
    pending, journal = _filter_remaining(seq, full)
    if not pending:
        print("All requested frames already rendered.")
        return

    sp.run(["ssh", host, f"mkdir -p {remote_dir}/raw {remote_dir}/maps"], check=True)
    sp.run(
        [
            "rsync",
            "-a",
            "--exclude=__pycache__",
            str(SRC_DIR),
            f"{host}:{remote_dir}/",
        ],
        check=True,
    )
    sp.run(
        ["rsync", "-a", f"{MAPS_DIR}/", f"{host}:{remote_dir}/maps/"],
        check=True,
    )

    def run_worker(gpu_id, chunk):
        frame_args = " ".join(map(str, chunk))
        cmd = (
            f"cd {remote_dir} && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES={gpu_id} "
            f"PYTHONPATH={remote_dir} VIDEO02_MAPS_DIR={remote_dir}/maps "
            f"{remote_blender} -t {threads or 8} -b --python-exit-code 1 "
            f"-P src/rendering/worker.py -- --backend {backend} --out-dir raw "
            f"--yield-if-busy {frame_args} > gpu{gpu_id}.log 2>&1 && grep ^FRAME gpu{gpu_id}.log"
        )
        result = sp.check_output(["ssh", host, cmd], text=True)
        completed = [
            int(row.split()[1])
            for row in result.splitlines()
            if row.startswith("FRAME ")
        ]
        if completed:
            sp.run(
                [
                    "rsync",
                    "-aI",
                    *[f"{host}:{remote_dir}/raw/{f:04d}.png" for f in completed],
                    f"{RAW_DIR}/",
                ],
                check=True,
            )
        if not full:
            print(result, flush=True)
        return completed

    active = {}
    count = 0
    total = len(pending)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        while pending or active:
            if pending:
                avail = [g for g in _query_idle_gpus(host, exclude) if g not in active]
                for j, gpu_id in enumerate(avail):
                    if not pending:
                        break
                    chunk_size = min(30, max(1, len(pending) // (len(avail) - j)))
                    chunk, pending = pending[:chunk_size], pending[chunk_size:]
                    print(
                        f"{host} {backend} GPU {gpu_id}: frames {chunk[0]}-{chunk[-1]}",
                        flush=True,
                    )
                    active[gpu_id] = (pool.submit(run_worker, gpu_id, chunk), chunk)
            if not active:
                time.sleep(15)
                continue
            concurrent.futures.wait(
                [job for job, _ in active.values()],
                timeout=15,
                return_when=concurrent.futures.FIRST_COMPLETED,
            )
            for gpu_id, (job, chunk) in list(active.items()):
                if not job.done():
                    continue
                del active[gpu_id]
                completed = job.result()
                count += len(completed)
                if full and completed:
                    with journal.open("a") as stream:
                        stream.writelines(f"{f}\n" for f in completed)
                pending.extend(f for f in chunk if f not in completed)
                print(f"Transferred {count} of {total}", flush=True)


def main():
    ensure_dirs(RAW_DIR)
    _ensure_maps()
    parser = argparse.ArgumentParser(description="Render Video 02 Cycles frames.")
    parser.add_argument("--full", action="store_true", help="Render all 1,080 frames.")
    parser.add_argument(
        "--backend", default="AUTO", choices=["AUTO", "OPTIX", "CUDA", "CPU"]
    )
    parser.add_argument(
        "--blender-bin",
        default=None,
        help="Path to Blender 4.2 executable (defaults to BLENDER_BIN env or PATH).",
    )
    parser.add_argument(
        "--gpus",
        default=None,
        help="Comma-separated local GPU indices (e.g. 0 or 0,1).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=0,
        help="Blender CPU thread count (0 = auto).",
    )
    parser.add_argument(
        "--remote-host",
        default=os.environ.get("RENDER_HOST"),
        help="Optional SSH host for multi-GPU remote rendering.",
    )
    parser.add_argument(
        "--remote-dir",
        default=os.environ.get("RENDER_REMOTE_DIR", "~/script2cinema_video02_render"),
    )
    parser.add_argument(
        "--remote-blender",
        default=os.environ.get("REMOTE_BLENDER_BIN", "blender"),
    )
    parser.add_argument(
        "--exclude-gpus",
        default="",
        help="Comma-separated remote GPU indices to skip.",
    )
    parser.add_argument("frames", nargs="*", type=int)
    args = parser.parse_args()

    seq = range(1, FRAME_COUNT + 1) if args.full else (args.frames or PREVIEW_FRAMES)
    if args.remote_host:
        exclude = [int(x) for x in args.exclude_gpus.split(",") if x.strip()]
        _dispatch_remote(
            seq,
            args.remote_host,
            args.remote_dir,
            args.remote_blender,
            args.backend,
            exclude,
            args.threads,
            args.full,
        )
    else:
        blender_bin = args.blender_bin or find_executable("blender", "BLENDER_BIN")
        gpus = (
            [x.strip() for x in args.gpus.split(",") if x.strip()]
            if args.gpus
            else None
        )
        _dispatch_local(seq, args.backend, blender_bin, gpus, args.threads, args.full)


if __name__ == "__main__":
    main()
