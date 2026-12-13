"""Centralized filesystem paths, timeline constants, and cross-platform lookups."""

import os
from pathlib import Path
import shutil

FILM_DIR = Path(__file__).resolve().parent.parent
ROOT = FILM_DIR.parent.parent
SRC_DIR = FILM_DIR / "src"

ASSETS_DIR = FILM_DIR / "assets"
GALLERY_DIR = ASSETS_DIR / "gallery"
PLATES_DIR = ASSETS_DIR / "plates"

BUILD_DIR = ROOT / "build" / "example_1"
TEXTURES_DIR = BUILD_DIR / "textures"
RAW_DIR = BUILD_DIR / "raw"
GRADED_DIR = BUILD_DIR / "graded"
OUTPUT_DIR = ROOT / "output"

BLEND_FILE = BUILD_DIR / "example_1.blend"
AUDIO_FILE = OUTPUT_DIR / "example_1.wav"
VIDEO_FILE = OUTPUT_DIR / "example_1.mp4"

FPS = 30
FRAME_COUNT = 1020
RESOLUTION = (1920, 1080)
PREVIEW_FRAMES = [
    30,
    74,
    143,
    270,
    293,
    391,
    444,
    532,
    571,
    652,
    720,
    762,
    810,
    906,
    952,
    1005,
]

_FONT_CANDIDATES = {
    "mono": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "C:/Windows/Fonts/consola.ttf",
    ],
    "extralight": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-ExtraLight.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "C:/Windows/Fonts/segoeuil.ttf",
    ],
}


def ensure_dirs(*dirs):
    targets = dirs or (TEXTURES_DIR, RAW_DIR, GRADED_DIR, GALLERY_DIR, OUTPUT_DIR)
    for directory in targets:
        directory.mkdir(parents=True, exist_ok=True)


def find_font(style="extralight"):
    for candidate in _FONT_CANDIDATES.get(style, []):
        if Path(candidate).is_file():
            return candidate
    raise FileNotFoundError(
        f"No matching font found for style '{style}'. Install DejaVu fonts or update src/config.py."
    )


def find_executable(name, env_var=None):
    if env_var and os.environ.get(env_var):
        return os.environ[env_var]
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(
            f"Executable '{name}' not found in PATH"
            + (f" (or set {env_var})" if env_var else "")
        )
    return found
