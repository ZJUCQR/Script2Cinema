"""Run --scan before grading. Without arguments, verify, encode and decode."""

import argparse, json, os, shutil, subprocess, tempfile, wave
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image
from src.config import (
    RAW,
    GRADE,
    GALLERY,
    VIDEO,
    WAV,
    SIZE,
    COUNT,
    FPS,
    GATE,
    RATE,
    PREVIEW_FRAMES,
)
from src.core.timeline import CUT_TIMES
from src.post.grade import sheet

FF = os.environ.get("FFMPEG_BIN", "/usr/bin/ffmpeg")
PROBE = os.environ.get("FFPROBE_BIN", "/usr/bin/ffprobe")
STILLS = {
    28: "act1_stillness.jpg",
    263: "act1_ripple.jpg",
    349: "act2_waterline.jpg",
    483: "act2_colonnade.jpg",
    579: "act2_corridor.jpg",
    702: "act2_zenith.jpg",
    952: "act3_twilight.jpg",
    1034: "act3_title.jpg",
}


def check(path):
    with Image.open(path) as im:
        assert im.size == SIZE and im.format == "PNG", path
        im.verify()
    with Image.open(path) as im:
        a = np.asarray(im.convert("RGB"))
        return cv2.resize(a, (320, 180), interpolation=cv2.INTER_AREA)


def frames(folder):
    with ThreadPoolExecutor(12) as pool:
        return np.stack(
            list(pool.map(check, [folder / f"{f:04}.png" for f in range(1, COUNT + 1)]))
        )


def scan():
    images = frames(RAW)
    cuts = {round(t * FPS) for t in CUT_TIMES}
    anomalies = []
    diffs = []
    for i, x in enumerate(images):
        if x.std() < 3:
            anomalies.append(i + 1)
        if i and i not in cuts:
            diffs.append(cv2.absdiff(images[i - 1], x).mean())
        if i == 0 or i == COUNT - 1 or i in cuts or i + 1 in cuts:
            continue
        a, b = images[i - 1], images[i + 1]
        # The two neighbours agree with each other but not the central frame.
        residual = np.minimum(cv2.absdiff(a, x), cv2.absdiff(b, x)).astype(
            "f"
        ) - cv2.absdiff(a, b)
        tile = residual.reshape(9, 20, 16, 20, 3).mean((1, 3, 4))
        if residual.mean() > 2 or tile.max() > 29:
            anomalies.append(i + 1)
    print(
        len(images),
        "raw; non-cut RGB MAD p50/p95/max",
        np.percentile(diffs, [50, 95, 100]),
        "review",
        anomalies,
    )
    if anomalies:
        raise SystemExit(1)


def verify_wav():
    with wave.open(str(WAV), "rb") as w:
        assert w.getparams()[:4] == (2, 2, RATE, 36 * RATE)
        pcm = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)
    gate = pcm[slice(*GATE)]
    assert gate.shape == (38400, 2) and not gate.any()
    assert pcm[GATE[0] - 1600 : GATE[0]].any() and pcm[GATE[1] : GATE[1] + 1600].any()
    peak = np.abs(pcm.astype(int)).max()
    assert peak == round(0.85 * 32767)
    print(
        "PCM", pcm.shape, "peak", peak, "gate", GATE, "nonzero", np.count_nonzero(gate)
    )


def ff(*args):
    subprocess.run([FF, "-v", "error", "-xerror", "-y", *args], check=True)


def verify(path):
    info = json.loads(
        subprocess.check_output(
            [PROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path]
        )
    )
    v, a = info["streams"]
    assert (v["width"], v["height"]) == SIZE
    assert (
        v["codec_name"],
        v["pix_fmt"],
        int(v["nb_frames"]),
        v["avg_frame_rate"],
    ) == ("h264", "yuv420p", COUNT, "30/1")
    assert (a["codec_name"], a["channels"], int(a["sample_rate"])) == ("aac", 2, RATE)
    assert all(float(x["duration"]) == 36 for x in [v, a, info["format"]])
    ff("-i", path, "-map", "0", "-f", "null", "-")
    print(
        "Full decode:",
        v["nb_frames"],
        v["avg_frame_rate"],
        v["duration"],
        a["bit_rate"],
        path.stat().st_size,
    )


def gallery():
    selection = "+".join(f"eq(n\\,{f-1})" for f in PREVIEW_FRAMES)
    with tempfile.TemporaryDirectory() as d:
        ff(
            "-i",
            VIDEO,
            "-vf",
            "select=" + selection,
            "-vsync",
            "0",
            Path(d) / "%02d.png",
        )
        paths = [Path(d) / f"{i:02}.png" for i in range(1, 17)]
        sheet(paths)
        for f, path in zip(PREVIEW_FRAMES, paths):
            check(path)
            if f in STILLS:
                with Image.open(path) as im:
                    im.convert("RGB").save(
                        GALLERY / STILLS[f], quality=94, subsampling=0
                    )
    assert len(list(GALLERY.iterdir())) == 9


def master():
    verify_wav()
    frames(GRADE)
    tmp = VIDEO.with_suffix(".encoding.mp4")
    ff(
        "-framerate",
        str(FPS),
        "-start_number",
        "1",
        "-i",
        GRADE / "%04d.png",
        "-i",
        WAV,
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "17",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        tmp,
    )
    verify(tmp)
    tmp.replace(VIDEO)
    gallery()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scan", action="store_true")
    if parser.parse_args().scan:
        scan()
    else:
        master()
