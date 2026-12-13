"""Pavilion 02. Run modules from videos/video_02 with python3 -m src..."""

from pathlib import Path

FILM = Path(__file__).resolve().parents[1]
ROOT = FILM.parents[1]
BUILD = ROOT / "build/video_02"
TEXTURES = BUILD / "textures"
RAW = BUILD / "raw"
GRADE = BUILD / "graded"
GALLERY = FILM / "assets/gallery"
WAV = ROOT / "output/video_02.wav"
VIDEO = WAV.with_suffix(".mp4")
FPS, COUNT, SIZE = 30, 1080, (1920, 1080)
PREVIEW_FRAMES = (
    28,
    166,
    231,
    263,
    282,
    349,
    423,
    483,
    515,
    579,
    643,
    702,
    765,
    846,
    952,
    1034,
)
RATE = 48000
GATE = (23 * RATE, round(23.8 * RATE))
