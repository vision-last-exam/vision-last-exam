"""Recreate data-bearing pixels from the source HDF5. Text may vary by font."""
import argparse
import hashlib
from pathlib import Path

import h5py
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.stats import rankdata

# Each pair of endpoints is in the local, untransformed 17-by-17 field.
TRACKS = [((11, 10), (11, 7)), ((9, 0), (6, 3)), ((8, 14), (5, 11)), ((9, 6), (12, 6))]
ELEMENTS = ("Fe", "Cu", "Pb")
ENERGIES = (6.404, 8.048, 10.552)


def extract(source):
    with h5py.File(source, "r") as h:
        energy = h["XRF/EnergyVector"][:]
        centers = [int(np.argmin(abs(energy - line))) for line in ENERGIES]
        assert centers == [581, 724, 942]
        cube = h["XRF/Spectra"][24:41, :17, :].astype(np.int64)
    signals = np.stack([cube[:, :, c - 22 : c + 23] for c in centers])
    bands = signals.reshape(3, 17, 17, 3, 15).sum(-1)
    net = 2 * bands[..., 1] - bands[..., 0] - bands[..., 2]
    ranks = rankdata(net.reshape(3, -1), axis=1, method="average").reshape(net.shape)
    gray = np.rint(5 + 245 * (ranks - 1) / 288).astype(np.uint8)
    maps = (gray[2], np.rot90(gray[0], -1), np.rot90(np.fliplr(gray[1]), -1))
    bars = []
    # Per-panel gain makes each line family fit within its panel, with
    # separated markers and the same order as the original data.
    gains = [[169, 214, 214], [150, 220, 135], [145, 174, 222], [220, 222, 222]]
    for (start, end), gain in zip(TRACKS, gains):
        x, y = np.linspace(start, end, 4, dtype=int).T
        bins = signals[:, y, x].reshape(3, 4, 9, 5).sum(-1)
        height = np.rint(
            np.array(gain)[:, None, None] * bins / bins.max((1, 2), keepdims=True)
        ).astype(int)
        signal = (
            2 * height[:, :, 3:6].sum(-1)
            - height[:, :, :3].sum(-1)
            - height[:, :, 6:].sum(-1)
        )
        assert np.array_equal(signal.argsort(-1), gray[:, y, x].argsort(-1))
        assert np.diff(np.sort(signal, axis=-1), axis=-1).min() > 24
        bars.append(height)
    return maps, np.array(bars)


def render(maps, bars, fontfile):
    ink, peak = "#183750", "#b94d24"
    image = Image.new("RGB", (1488, 1920), "#f5f3ed")
    pen = ImageDraw.Draw(image)

    def label(x, y, txt, size=17, anchor="mm", fill=ink):
        pen.text(
            (x, y),
            str(txt),
            font=ImageFont.truetype(fontfile, size),
            fill=fill,
            anchor=anchor,
        )

    label(24, 27, "XRF    /    SIGNAL MAPS", 22, "lm")
    label(1462, 27, "17 × 17 sites     ·     brighter = stronger", 18, "rm")
    for j, m in enumerate(maps):
        left = 68 + 476 * j
        pen.rectangle((left - 1, 91, left + 408, 500), fill=ink)
        label(left - 29, 67, "ABC"[j], 25)
        for k in range(17):
            label(left + k * 24 + 12, 72, k, 14)
            label(left - 20, 104 + k * 24, k, 14)
            for i in range(17):
                v = int(m[k, i])
                x, y = left + i * 24, 92 + k * 24
                pen.rectangle((x, y, x + 23, y + 23), fill=(v, v, v))
    label(24, 536, "XRF    /    FOUR OFFSET SPECTRA PER PANEL", 21, "lm")
    label(1462, 536, "Shaded region = central window", 18, "rm")
    for j, element in enumerate(ELEMENTS):
        label(270 + 476 * j, 574, f"{element}     {ENERGIES[j]:.3f} keV", 20)
    for row in range(4):
        floor = 902 + 330 * row
        label(26, floor - 156, "T" + str(row + 1), 21)
        for col in range(3):
            left = 80 + 476 * col
            pen.rectangle(
                (left - 38, floor - 307, left + 402, floor + 10), fill="white"
            )
            pen.rectangle(
                (left + 140, floor - 307, left + 259, floor + 10), fill="#ecf0ed"
            )
            for i in range(10):
                x = left + i * 40
                pen.line((x, floor - 307, x, floor), fill="#cdd5d9")
            curves = []
            for site in range(4):
                zero = floor - 26 * site
                label(left - 17, zero, site + 1, 14)
                yy = [zero] + [zero - int(v) for v in bars[row, col, site]]
                path = [(left + i * 40, y) for i, y in enumerate(yy)]
                curves.append(path)
                pen.line(path, fill=ink, width=2)
            for path in curves:
                for x, y in path:
                    pen.rectangle((x - 1, y - 1, x + 1, y + 1), fill=peak)
    return image


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("font", help="Path to a sans-serif TrueType font")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.source.open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest()
            == "d9c14b78aa623ccb0e2f85e1f37c6da7a967ab22245a42c84c82eb2cb076b728"
        )
    render(*extract(args.source), args.font).save(args.output)
