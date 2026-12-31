"""Offline repack of the three original ZIPs. See PROVENANCE.md for sources."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import zipfile

import numpy as np
from PIL import Image
from scipy import ndimage

# Question, original set, number of scans, SHA-256 of original ZIP.
SETS = [
    ("a", 4, 7, "e46a2e4d34a6cdfad82ea8f4a1787622c7e47f92647dcf53bb0e24c5209c3c8e"),
    ("b", 1, 1, "41f3381c168b6e291bb182db8f1b836d6a19695d51bb327f85a5a6db792af391"),
    ("c", 5, 20, "a05620544267ec362cd746a8bfb585aac498d88d00928629ef871390620fcf3a"),
]
BACKGROUND = (255, 0, 130)
CANVAS = (4676, 3609)


def remove_card(rgb):
    # Only the white inventory card has a solid green-channel area this large.
    mask = rgb[::4, ::4, 1] > 110
    labels, _ = ndimage.label(mask)
    cards = [box for i, box in enumerate(ndimage.find_objects(labels), 1)
             if np.count_nonzero(labels[box] == i) > 15000]
    if len(cards) != 1:
        raise ValueError("Expected exactly one inventory card")
    rows, cols = cards[0]
    x0, y0 = max(0, cols.start * 4 - 8), max(0, rows.start * 4 - 8)
    x1, y1 = cols.stop * 4 + 8, rows.stop * 4 + 8
    rgb[y0:y1, x0:x1] = BACKGROUND
    return x0, y0, x1, y1


def prepare(image):
    rgb = np.array(image.convert("RGB"))
    box = remove_card(rgb)
    # Suppress scanner noise only inside solid magenta backing, away from cuts.
    pink = (rgb[:, :, 0] > 175) & (rgb[:, :, 1] < 67) & (rgb[:, :, 2] > 74)
    rgb[ndimage.minimum_filter(pink, size=7)] = BACKGROUND
    if image.width > CANVAS[0] or image.height > CANVAS[1]:
        raise ValueError("Unexpected scan dimensions")
    output = Image.new("RGB", CANVAS, BACKGROUND)
    output.paste(Image.fromarray(rgb))
    return output, box


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    for group, n, count, digest in SETS:
        archive = args.archives / f"puzzle{n}.zip"
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Wrong archive: {archive}")
        directory = args.destination / group
        directory.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            pages = {}
            for name in z.namelist():
                m = re.fullmatch(rf"puzzle{n}_\((\d+) of {count}\)_400dpi\d*\.tif", name)
                if m:
                    number = int(m[1])
                    if number in pages:
                        raise ValueError("Repeated page number")
                    pages[number] = name
            if set(pages) != set(range(1, count + 1)):
                raise ValueError("Missing or unexpected source pages")
            for number, name in sorted(pages.items()):
                with Image.open(io.BytesIO(z.read(name))) as im:
                    out, box = prepare(im)
                path = directory / f"{number:02}.webp"
                out.save(path, "WEBP", quality=90, method=4)
                print(group, number, box, path.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
