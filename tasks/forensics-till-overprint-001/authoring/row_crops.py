"""Build 68 px row crops for OCR. Only the separated positive control reads layers/."""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"


def rectify(image, side):
    if side == "U":
        return image
    h, w = image.shape
    # Invert the printing pass in its original coordinate system, then read R.
    transform = cv.getRotationMatrix2D((w / 2, h / 2), -3.2, 1.0)
    transform[:, 2] += [10, -8]
    back = cv.warpAffine(image, transform, (w, h),
                         flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR, borderValue=251)
    return cv.flip(back, -1)


def prepare(folder, separated=False):
    journal = json.loads((ASSETS / "journal.json").read_text())
    folder.mkdir(parents=True, exist_ok=False)
    for name, entry in journal.items():
        im = cv.imread(str(ASSETS / (name + ".png")), 0)
        if separated:
            sheet = cv.imread(str(HERE / "layers" / (name + ".png")), 0)
            top, check, bottom, _ = np.hsplit(sheet, 4)
            assert np.array_equal(check, im)
        for side in "UR":
            image = (top if side == "U" else bottom) if separated else im
            column = rectify(image, side)
            for row in range(entry[side]["length"]):
                cy = 39 + 68 * row
                box = column[cy - 24:cy + 24, 15:251]
                enlarged = cv.resize(box, None, fx=3, fy=3, interpolation=cv.INTER_CUBIC)
                versions = {
                    "gray": enlarged,
                    "otsu": cv.threshold(enlarged, 0, 255, cv.THRESH_BINARY | cv.THRESH_OTSU)[1],
                    "t160": cv.threshold(enlarged, 160, 255, cv.THRESH_BINARY)[1],
                }
                for variant, pixels in versions.items():
                    tag = f"{name}{side}_{row:02d}_{variant}.png"
                    padded = cv.copyMakeBorder(pixels, 24, 24, 32, 32, cv.BORDER_CONSTANT, value=255)
                    if not cv.imwrite(str(folder / tag), padded):
                        raise OSError(tag)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--separated", action="store_true")
    args = parser.parse_args()
    prepare(args.folder, args.separated)
