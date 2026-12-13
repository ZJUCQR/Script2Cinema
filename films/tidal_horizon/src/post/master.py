"""Verify graded frames and audio, encode output/tidal_horizon.mp4, and build contact sheet."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image

FILM_DIR = Path(__file__).resolve().parents[2]
if str(FILM_DIR) not in sys.path:
    sys.path.insert(0, str(FILM_DIR))

from src.config import (
    AUDIO_FILE,
    DURATION_SEC,
    FPS,
    FRAME_COUNT,
    GALLERY_DIR,
    GRADED_DIR,
    OUTPUT_DIR,
    PREVIEW_FRAMES,
    RAW_DIR,
    RESOLUTION,
    VIDEO_FILE,
    ensure_dirs,
    find_executable,
)
from src.post.grade import build_contact_sheet

EXPECTED = set(range(1, FRAME_COUNT + 1))


def _check_png(file_path):
    with Image.open(file_path) as image:
        assert image.size == RESOLUTION and image.format == "PNG", file_path
        image.verify()
    with Image.open(file_path) as image:
        image.load()


def verify_inputs():
    for root in (RAW_DIR, GRADED_DIR):
        files = [root / f"{f:04d}.png" for f in sorted(EXPECTED)]
        with ThreadPoolExecutor(10) as pool:
            list(pool.map(_check_png, files))
        print(root.name, len(files), "verified", flush=True)
    with wave.open(str(AUDIO_FILE), "rb") as w:
        assert (w.getnframes(), w.getframerate(), w.getnchannels()) == (
            DURATION_SEC * 48000,
            48000,
            2,
        )
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)
        assert not a[26 * 48000 : int(26.4 * 48000)].any()
        assert 0.849 < np.abs(a.astype(float)).max() / 32768 < 0.851


def encode(ffmpeg_bin):
    tmp = VIDEO_FILE.with_name("tidal_horizon.encoding.mp4")
    subprocess.run(
        [
            ffmpeg_bin,
            "-v",
            "error",
            "-y",
            "-framerate",
            str(FPS),
            "-start_number",
            "1",
            "-i",
            str(GRADED_DIR / "%04d.png"),
            "-i",
            str(AUDIO_FILE),
            "-r",
            str(FPS),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "17",
            "-preset",
            "slow",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(tmp),
        ],
        check=True,
    )
    tmp.replace(VIDEO_FILE)


def verify_output(ffmpeg_bin, ffprobe_bin):
    report = json.loads(
        subprocess.check_output(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(VIDEO_FILE),
            ]
        )
    )
    streams = {s["codec_type"]: s for s in report["streams"]}
    video, audio = streams["video"], streams["audio"]
    assert (
        video["width"],
        video["height"],
        video["pix_fmt"],
        video["codec_name"],
        video["nb_frames"],
        video["avg_frame_rate"],
    ) == (1920, 1080, "yuv420p", "h264", str(FRAME_COUNT), f"{FPS}/1")
    assert (audio["channels"], audio["sample_rate"], audio["codec_name"]) == (
        2,
        "48000",
        "aac",
    )
    assert all(
        abs(float(x["duration"]) - DURATION_SEC) < 0.05
        for x in (video, audio, report["format"])
    )
    result = subprocess.run(
        [ffmpeg_bin, "-v", "error", "-i", str(VIDEO_FILE), "-f", "null", "-"],
        check=True,
        capture_output=True,
    )
    assert not result.stderr, result.stderr
    pcm = np.frombuffer(
        subprocess.check_output(
            [ffmpeg_bin, "-v", "error", "-i", str(VIDEO_FILE), "-vn", "-f", "f32le", "-"]
        ),
        "<f4",
    )
    peak = float(np.abs(pcm).max())
    assert peak < 1.0, peak
    print(
        "Full decode passed:",
        video["nb_frames"],
        audio["sample_rate"],
        report["format"]["duration"],
        VIDEO_FILE.stat().st_size,
        f"AAC peak {peak:.4f}",
        flush=True,
    )


def update_contact_sheet(ffmpeg_bin):
    selection = "+".join(f"eq(n\\,{f - 1})" for f in PREVIEW_FRAMES)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        subprocess.run(
            [
                ffmpeg_bin,
                "-v",
                "error",
                "-y",
                "-i",
                str(VIDEO_FILE),
                "-vf",
                "select=" + selection,
                "-vsync",
                "0",
                str(tmp / "extract_%02d.png"),
            ],
            check=True,
        )
        extracted = [
            tmp / f"extract_{i:02d}.png" for i in range(1, len(PREVIEW_FRAMES) + 1)
        ]
        for img_path in extracted:
            _check_png(img_path)
        build_contact_sheet(extracted, GALLERY_DIR / "contact_sheet.jpg")


def main():
    ensure_dirs(OUTPUT_DIR)
    parser = argparse.ArgumentParser(
        description="Verify and master output/tidal_horizon.mp4."
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify existing output/tidal_horizon.mp4 without re-encoding.",
    )
    args = parser.parse_args()

    ffmpeg_bin = find_executable("ffmpeg", "FFMPEG_BIN")
    ffprobe_bin = find_executable("ffprobe", "FFPROBE_BIN")
    if args.verify_only:
        verify_output(ffmpeg_bin, ffprobe_bin)
        return
    verify_inputs()
    encode(ffmpeg_bin)
    verify_output(ffmpeg_bin, ffprobe_bin)
    update_contact_sheet(ffmpeg_bin)


if __name__ == "__main__":
    main()
