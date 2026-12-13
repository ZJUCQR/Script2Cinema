"""Parallel optical grading, PNG verification, continuity check, and 4x4 contact sheet."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import os
from pathlib import Path
import sys
import time

import cv2 as cv
import numpy as np
from PIL import Image

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import (
    FRAME_COUNT,
    GALLERY_DIR,
    GRADED_DIR,
    PREVIEW_FRAMES,
    RAW_DIR,
    RESOLUTION,
    ensure_dirs,
)
from src.post.optics_hud import finish_frame


def read_bgr(path):
    with Image.open(path) as im:
        if im.size != RESOLUTION:
            raise ValueError(f"Unexpected resolution {im.size} for {path}")
        im.verify()
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))[:, :, ::-1]


def process(frame):
    cv.setNumThreads(1)
    raw = read_bgr(RAW_DIR / f"{frame:04d}.png")
    result = finish_frame(raw, frame)
    GRADED_DIR.mkdir(parents=True, exist_ok=True)
    path = GRADED_DIR / f"{frame:04d}.png"
    tmp = path.with_suffix(".part.png")
    if not cv.imwrite(str(tmp), result, [cv.IMWRITE_PNG_COMPRESSION, 1]):
        raise IOError(tmp)
    if not np.array_equal(read_bgr(tmp), result):
        raise IOError(f"Round-trip verification failed: {tmp}")
    tmp.replace(path)
    return frame


def production(workers=None, force=False):
    ensure_dirs(RAW_DIR, GRADED_DIR)
    workers = workers or min(8, os.cpu_count() or 4)
    done = set()
    if not force:
        done = {
            int(p.stem)
            for p in GRADED_DIR.glob("????.png")
            if p.stem.isdigit() and 1 <= int(p.stem) <= FRAME_COUNT
        }
    with ProcessPoolExecutor(workers) as pool:
        while len(done) < FRAME_COUNT:
            available = {
                int(p.stem)
                for p in RAW_DIR.glob("????.png")
                if p.stem.isdigit() and 1 <= int(p.stem) <= FRAME_COUNT
            }
            todo = sorted(available - done)
            if not todo:
                time.sleep(5)
                continue
            done.update(pool.map(process, todo))
            print(
                time.strftime("%T"),
                len(done),
                "frames graded and round-trip verified",
                flush=True,
            )
    assert done == set(range(1, FRAME_COUNT + 1))


def scan_continuity(source_dir=RAW_DIR):
    """Flag isolated exposure dropouts by comparing every frame against both neighbours."""
    cv.setNumThreads(1)
    paths = sorted(Path(source_dir).glob("????.png"))
    if len(paths) < 3:
        print(f"Need at least 3 frames in {source_dir} for continuity scan.")
        return []

    def sample(p):
        with Image.open(p) as im:
            gray = np.asarray(im.convert("L"))
        dark = (gray < 5).astype("uint8") * 255
        return cv.merge(
            [cv.resize(x, (160, 90), interpolation=cv.INTER_AREA) for x in (gray, dark, gray)]
        )

    with ThreadPoolExecutor(8) as pool:
        arr = np.stack(list(pool.map(sample, paths))).astype("f")
    luma = arr[:, :, :, 0]
    black = arr[:, :, :, 1].mean((1, 2)) / 255
    flagged = []
    for i in range(1, len(luma) - 1):
        f = int(paths[i].stem)
        a, b, c = luma[i - 1 : i + 2]
        err = np.maximum(0, np.minimum(a, c) - b) + np.maximum(0, b - np.maximum(a, c))
        gap = black[i] - max(black[i - 1], black[i + 1])
        shock = err.mean()
        if gap > 0.004 or shock > 6 or (err > 45).mean() > 0.04 or black[i] > 0.07:
            flagged.append((f, float(black[i]), float(gap), float(shock)))
            print(f"{f:4d} dark {black[i]:.3f} delta {gap:+.3f} transient {shock:.2f}")
    print(f"Continuity scan checked {len(paths)} frames; flagged {len(flagged)}")
    return flagged


def build_contact_sheet(image_paths, destination=None):
    destination = Path(destination or (GALLERY_DIR / "contact_sheet.jpg"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet = np.zeros((4 * 360, 4 * 640, 3), "uint8")
    for i, img_path in enumerate(image_paths[:16]):
        bgr = read_bgr(img_path)
        y, x = divmod(i, 4)
        sheet[y * 360 : (y + 1) * 360, x * 640 : (x + 1) * 640] = cv.resize(
            bgr, (640, 360), interpolation=cv.INTER_AREA
        )
    if destination.suffix.lower() in (".jpg", ".jpeg"):
        assert cv.imwrite(str(destination), sheet, [cv.IMWRITE_JPEG_QUALITY, 92])
    else:
        assert cv.imwrite(str(destination), sheet)


def main():
    ensure_dirs(RAW_DIR, GRADED_DIR, GALLERY_DIR)
    parser = argparse.ArgumentParser(description="Apply optical grading and visor HUD.")
    parser.add_argument("--full", action="store_true", help="Grade all 1,080 frames.")
    parser.add_argument(
        "--force", action="store_true", help="Re-grade already existing graded frames."
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="Run neighbor continuity scan on raw frames and exit.",
    )
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("frames", nargs="*", type=int)
    args = parser.parse_args()

    if args.scan:
        scan_continuity(RAW_DIR)
        return
    if args.full:
        production(workers=args.workers, force=args.force)
    else:
        targets = args.frames or PREVIEW_FRAMES
        for frame in targets:
            process(frame)
        graded_previews = [GRADED_DIR / f"{f:04d}.png" for f in PREVIEW_FRAMES]
        if all(p.is_file() for p in graded_previews):
            build_contact_sheet(graded_previews)


if __name__ == "__main__":
    main()
