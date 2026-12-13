"""Parallel optical grading, PNG verification, and 4x4 contact sheet assembly."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import os
from pathlib import Path
import sys
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import (
    BLEND_FILE,
    FPS,
    FRAME_COUNT,
    GALLERY_DIR,
    GRADED_DIR,
    PREVIEW_FRAMES,
    RAW_DIR,
    ensure_dirs,
    find_font,
)
from src.post.optics import finish


def process(frame):
    cv2.setNumThreads(1)
    raw_path = RAW_DIR / f"{frame:04d}.png"
    with Image.open(raw_path) as plate:
        plate.verify()
    with Image.open(raw_path) as plate:
        src = cv2.cvtColor(np.asarray(plate.convert("RGB")), cv2.COLOR_RGB2BGR)
    assert src.shape == (1080, 1920, 3), raw_path
    img = finish(src, frame)
    assert img.std() > 2, frame

    GRADED_DIR.mkdir(parents=True, exist_ok=True)
    dest = GRADED_DIR / f"{frame:04d}.png"
    tmp = dest.with_suffix(".tmp.png")
    assert cv2.imwrite(str(tmp), img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    with Image.open(tmp) as plate:
        plate.verify()
    assert np.array_equal(img, cv2.imread(str(tmp)))
    tmp.replace(dest)
    return frame


def production(workers=None, force=False):
    ensure_dirs(RAW_DIR, GRADED_DIR)
    workers = workers or min(10, os.cpu_count() or 4)
    stamp = hashlib.sha256(BLEND_FILE.read_bytes()).hexdigest()[:16]
    journal = RAW_DIR / f".render-{stamp}"
    done = set()
    if not force:
        done = {
            int(p.stem)
            for p in GRADED_DIR.glob("????.png")
            if p.stem.isdigit() and 1 <= int(p.stem) <= FRAME_COUNT
        }
    with ProcessPoolExecutor(workers) as pool:
        while len(done) < FRAME_COUNT:
            if journal.exists():
                available = set(map(int, journal.read_text().split()))
            else:
                available = {
                    int(p.stem)
                    for p in RAW_DIR.glob("????.png")
                    if p.stem.isdigit() and 1 <= int(p.stem) <= FRAME_COUNT
                }
            batch = sorted(available - done)
            if not batch:
                time.sleep(4)
                continue
            done.update(pool.map(process, batch))
            print("Raw and graded PNGs verified:", len(done), flush=True)
    assert done == set(range(1, FRAME_COUNT + 1))


def build_contact_sheet(image_paths, destination=None):
    destination = Path(destination or (GALLERY_DIR / "contact_sheet.jpg"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", (2600, 1592), "#060b11")
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(find_font("mono"), 16)
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    for i, (frame, img_path) in enumerate(zip(PREVIEW_FRAMES, image_paths)):
        x = 5 + i % 4 * 650
        y = 6 + i // 4 * 398
        im.paste(
            Image.open(img_path).convert("RGB").resize((640, 360), resampling), (x, y)
        )
        draw.text(
            (x + 6, y + 365),
            f"{i + 1:02d}    /    F {frame:04d}     {(frame - 1) / FPS:05.2f}s",
            "#91bece",
            font=font,
        )
    if destination.suffix.lower() in (".jpg", ".jpeg"):
        im.save(destination, "JPEG", quality=92, optimize=True)
    else:
        im.save(destination)


def main():
    ensure_dirs(RAW_DIR, GRADED_DIR, GALLERY_DIR)
    parser = argparse.ArgumentParser(description="Apply screen-space optical grading.")
    parser.add_argument("--full", action="store_true", help="Grade all 1,020 frames.")
    parser.add_argument(
        "--force", action="store_true", help="Re-grade already existing graded frames."
    )
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("frames", nargs="*", type=int)
    args = parser.parse_args()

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
