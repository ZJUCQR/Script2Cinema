import argparse
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from src.config import GALLERY, GRADE, RAW, COUNT, PREVIEW_FRAMES, SIZE
from src.post.optics import finish


def sheet(paths):
    GALLERY.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGB", (2600, 1584), "#101114")
    pen = ImageDraw.Draw(page)
    font = ImageFont.truetype("DejaVuSansMono.ttf", 15)
    for i, (f, path) in enumerate(zip(PREVIEW_FRAMES, paths, strict=True)):
        x, y = i % 4 * 650 + 5, i // 4 * 396 + 5
        with Image.open(path) as img:
            assert img.size == SIZE
            page.paste(
                img.resize((640, 360), getattr(Image, "Resampling", Image).LANCZOS),
                (x, y),
            )
        pen.text(
            (x + 3, y + 365),
            f"{i+1:02}     /     F {f:04}     /     {(f-1)/30:05.2f} s",
            "#cfbfa9",
            font,
        )
    page.save(GALLERY / "contact_sheet.jpg", quality=95, subsampling=0)


def process(f):
    path = RAW / f"{f:04}.png"
    with Image.open(path) as plate:
        img = cv2.cvtColor(np.asarray(plate), cv2.COLOR_RGB2BGR)
    assert img.shape == (1080, 1920, 3), path
    out = GRADE / path.name
    if not cv2.imwrite(str(out), finish(img, f), [cv2.IMWRITE_PNG_COMPRESSION, 1]):
        raise IOError(out)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--full", action="store_true")
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    GRADE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        paths = list(
            pool.map(process, range(1, COUNT + 1) if args.full else PREVIEW_FRAMES)
        )
    print("Graded", len(paths))
    sheet([GRADE / f"{f:04}.png" for f in PREVIEW_FRAMES])
