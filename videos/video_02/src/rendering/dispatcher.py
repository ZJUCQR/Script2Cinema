"""Remote-only farm. Default invocation renders the sixteen gate frames."""

import argparse, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from src.config import FILM, RAW, TEXTURES, PREVIEW_FRAMES, COUNT

REMOTE = "s2c_v2_render_63"
BLENDER = "/home/eejiajiaguo/blender-4.2.5-linux-x64/blender"


def ssh(command):
    return sp.check_output(["ssh", "211", command], text=True)


def idle():
    rows = ssh(
        "nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader"
    )
    for line in rows.splitlines():
        i, m, u = [int(part.split()[0]) for part in line.split(",")]
        if i and m < 500 and u == 0:
            yield i


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--full", action="store_true")
    p.add_argument(
        "--backend", choices=["OPTIX", "CUDA", "AUTO", "CPU"], default="OPTIX"
    )
    p.add_argument("frames", nargs="*", type=int)
    args = p.parse_args()
    pending = list(range(1, COUNT + 1) if args.full else args.frames or PREVIEW_FRAMES)
    folder = f"{REMOTE}/videos/video_02"
    RAW.mkdir(parents=True, exist_ok=True)
    ssh(f"mkdir -p {folder} {REMOTE}/build/video_02")
    for src, dest in [(FILM / "src", folder), (TEXTURES, REMOTE + "/build/video_02")]:
        sp.run(
            ["rsync", "-a", "--exclude=__pycache__", str(src), "211:" + dest + "/"],
            check=True,
        )

    def render(job):
        gpu, frames = job
        if not frames:
            return []
        print("211", gpu, len(frames), flush=True)
        log = f"{folder}/{gpu}.log"
        try:
            ssh(
                f"cd {folder} && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES={gpu} {BLENDER} -b -t 6 --python-exit-code 1 -P src/rendering/worker.py -- {args.backend} "
                + " ".join(map(str, frames))
                + f" > {gpu}.log 2>&1"
            )
        except sp.CalledProcessError:
            print(ssh(f"tail -24 {log}"))
            raise
        done = [
            int(line.split()[1])
            for line in ssh(f"grep ^FRAME {log} || true").splitlines()
        ]
        if done:
            sp.run(
                [
                    "rsync",
                    "-aI",
                    *[f"211:{REMOTE}/build/video_02/raw/{f:04}.png" for f in done],
                    str(RAW) + "/",
                ],
                check=True,
            )
        return done

    while pending:
        cards = [0] if args.backend == "CPU" else list(idle())
        if not cards:
            raise RuntimeError("No idle cards")
        with ThreadPoolExecutor(len(cards)) as pool:
            done = set(
                f
                for group in pool.map(
                    render, [(g, pending[i :: len(cards)]) for i, g in enumerate(cards)]
                )
                for f in group
            )
        if not done:
            raise RuntimeError("Stopped: workers busy")
        pending = [f for f in pending if f not in done]
        print("Retrieved", len(done), "pending", len(pending), flush=True)


if __name__ == "__main__":
    main()
