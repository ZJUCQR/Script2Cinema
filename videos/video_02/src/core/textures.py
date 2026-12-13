"""Tileable 7.2 m square material negatives. RGB = reflectance, relief, roughness."""

import cv2
import numpy as np
from src.config import TEXTURES

N = 4096
cv2.setNumThreads(1)


def generate():
    rng = np.random.default_rng(324)
    TEXTURES.mkdir(parents=True, exist_ok=True)

    def noise(w, h=None):
        a = rng.standard_normal((h or w, w), dtype="f")
        return cv2.resize(a, (N, N), interpolation=cv2.INTER_CUBIC)

    def save(name, *maps):
        a = cv2.merge([np.clip(m, 0, 255).astype("uint8") for m in reversed(maps)])
        if not cv2.imwrite(
            str(TEXTURES / (name + ".png")), a, [cv2.IMWRITE_PNG_COMPRESSION, 1]
        ):
            raise IOError(name)

    y, x = np.ogrid[:N, :N]
    x, y = x.astype("f"), y.astype("f")
    seams = np.minimum(abs((x + 512) % 1024 - 512), abs((y + 256) % 512 - 256))
    joint = np.clip((5 - seams) / 3, 0, 1)
    r = np.hypot((x % (1024 / 3)) - 512 / 3, y % 256 - 128)
    cone = np.clip((16 - r) / 4, 0, 1) * (0.78 + 0.22 * np.clip((12 - r) / 7, 0, 1))
    fines = noise(N)
    pores = np.clip((noise(1960) + 0.3 * fines + 0.25 * noise(48) - 1.69) * 1.6, 0, 1)
    paste = sum(noise(2**i) * k for i, k in enumerate((9, 6, 5, 4, 4, 4, 3, 4, 5), 3))
    boards = np.repeat(np.repeat(rng.normal(0, 7, (8, 4)).astype("f"), 512, 0), 1024, 1)
    grain = noise(620, 18) * 3 + noise(150, 8) * 3
    save(
        "cast",
        154 + paste + grain + boards + fines * 5 - 78 * joint - 122 * cone - 54 * pores,
        202 + paste * 0.35 + fines * 4 - 75 * pores - 100 * joint - 185 * cone,
        152 + paste + grain + pores * 60,
    )
    veins = noise(9, 110) * 11 + noise(38, 910) * 6 + noise(64, 31) * 5
    save(
        "tivoli",
        178 + veins + paste * 0.5 - pores * 50,
        172 + veins * 0.6 - pores * 100,
        118 + veins + pores * 70,
    )
    brush = noise(12, N) * 12 + noise(4, 810) * 6
    save(
        "bronze",
        149 + paste * 0.65 + brush,
        128 + brush * 0.5,
        76 + brush + paste * 0.55,
    )


if __name__ == "__main__":
    generate()
