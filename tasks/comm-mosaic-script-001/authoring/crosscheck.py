"""Independent exact check with direct white-pixel sums and suffix counts."""
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageOps


def read_chart(path):
    chart = Image.open(path)
    assert chart.size == (4480, 3520) and chart.mode == "L"
    codes = b"".join(bytes([a, b]) for a in range(176, 216) for b in range(161, 255)
                     if (a, b) <= (215, 249))
    symbols = bytes(range(32, 127)).decode("ascii") + codes.decode("gb2312")
    assert len(set(symbols)) == len(symbols) == 3850
    glyphs = []
    for i, char in enumerate(symbols):
        x, y = i % 70 * 64, i // 70 * 64
        tile = chart.crop((x, y, x+64, y+64))
        bounds = ImageOps.invert(tile).getbbox()
        if char == " ":
            assert bounds is None
            continue
        glyphs.append(np.asarray(tile.crop((bounds[0], 0, bounds[2], 64))))
    return symbols[1:], glyphs


def initial_sums(tiles, y):
    # Precompute how much white each glyph contributes from its left edge
    # to the next block boundary, for each possible number of columns left.
    canvas = np.full((len(tiles), 90, 30), 255, np.int32)
    for i, tile in enumerate(tiles):
        canvas[i, y:y+64, :min(30, tile.shape[1])] = tile[:, :30]
    bands = canvas.reshape(-1, 3, 30, 30).sum(2, dtype=np.int32)
    return bands.cumsum(2, dtype=np.int32).transpose(2, 0, 1).copy()


def transcribe(grid, symbols, tiles, top, first):
    width = grid.shape[1]*30
    widths = np.array([tile.shape[1] for tile in tiles])
    minimum = np.maximum(24, widths+7)

    @lru_cache(None)
    def suffix(x, prior):
        # prior contains the white sums strictly to the left of x within
        # this block. A later glyph can only darken an unfinished column.
        col, phase = divmod(x, 30)
        initial = (first[29-phase]+prior+450)//900
        exact = (initial == grid[:, col]).all(axis=1)
        partial = (initial >= grid[:, col]).all(axis=1) & (phase+minimum < 30)
        found = {}
        for i in np.flatnonzero(exact | partial):
            tile, char = tiles[i], symbols[i]
            w = tile.shape[1]
            if x+w > width:
                continue
            patch = np.full((90, 120), 255, np.int32)
            patch[top:top+64, phase:phase+w] = tile
            bands = patch.reshape(3, 30, 120).sum(axis=1)
            correction = np.asarray(prior)-phase*30*255
            sums = bands.reshape(3, 4, 30).sum(axis=2)
            sums[:, 0] += correction
            n = min(4, grid.shape[1]-col)
            ok = ((sums[:, :n]+450)//900 == grid[:, col:col+n]).all(axis=0)
            if x+w > width-30 and ok.all():
                found[char] = 1
            # Equal advances from different g choices are one placement.
            for step in sorted({max(24, w+g) for g in range(7, 14)}):
                for space in ("", " "):
                    nxt = x + step + 24*len(space)
                    closed, offset = divmod(nxt-col*30, 30)
                    if nxt >= width or not ok[:closed].all():
                        continue
                    start = closed*30
                    left = bands[:, start:start+offset].sum(axis=1)
                    if closed == 0:
                        left += correction
                    for rest, count in suffix(nxt, tuple(left)).items():
                        text = char+space+rest
                        found[text] = found.get(text, 0)+count
        return found

    result = {}
    for x in range(24):
        for text, count in suffix(x, (x*30*255,)*3).items():
            result[text] = result.get(text, 0)+count
    suffix.cache_clear()
    return result


def main(folder):
    symbols, tiles = read_chart(folder/"chart.png")
    grids = {}
    for key in "ABC":
        picture = np.asarray(Image.open(folder/f"{key}.png"))
        cells = picture[::48, ::48].astype(np.int32)
        assert cells.shape[0] == 3
        assert np.array_equal(cells.repeat(48, 0).repeat(48, 1), picture)
        grids[key] = cells
    results = {key: {} for key in grids}
    for top in range(9):
        first = initial_sums(tiles, top)
        for key, grid in grids.items():
            for text, n in transcribe(grid, symbols, tiles, top, first).items():
                results[key][text] = results[key].get(text, 0)+n
    print(json.dumps(results, ensure_ascii=False, indent=2))
    if any(len(counts) != 1 for counts in results.values()):
        raise SystemExit("Expected one distinct transcription per target")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
