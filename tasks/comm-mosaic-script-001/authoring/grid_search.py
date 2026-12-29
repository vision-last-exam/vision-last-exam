"""Check which integer square-mean grids fit each PNG, without reading any labels.

Assume white padding to the next complete block on the right
and bottom, aligned at the upper left, nearest integer (half up) grayscale.
Each resulting cell is displayed as an integer-sized solid square. Derive
display and source sizes from the pixels and the author’s 72px strip. Report
up to two distinct strings per image and candidate. No answer key is used.
"""
from functools import lru_cache
from pathlib import Path
import json
import math
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import alphabet, SYMBOLS


def read_grid(file):
    pixels = np.asarray(Image.open(file), dtype=np.int32)
    y = np.flatnonzero(np.diff(pixels, axis=0).any(axis=1)) + 1
    x = np.flatnonzero(np.diff(pixels, axis=1).any(axis=0)) + 1
    side = math.gcd(*pixels.shape, *y, *x)
    small = pixels[::side, ::side]
    assert np.array_equal(small.repeat(side, 0).repeat(side, 1), pixels)
    return side, (255 - small).T


def finer_displays(d, targets, ink):
    """Consecutive identical cells could disguise a smaller display unit.

    For these images, all finer cases have source cells narrower than the
    minimum glyph advance and nonwhite first columns. Only glyph one can
    touch that column, with start x in [0, b). Test all its cropped prefixes.
    """
    height = d*targets[0].shape[1]
    assert all(np.any(grid[0]) for grid in targets)
    checks = []
    for display in range(1, d):
        if d % display:
            continue
        rows = height//display
        for b in range(1, 73):
            if (72+b-1)//b != rows:
                continue
            assert b <= 24
            counts = dict.fromkeys("ABC", 0)
            for y in range(9):
                glyphs = np.pad(ink[:, :, :b], ((0, 0), (y, rows*b-64-y), (0, 0)))
                bands = glyphs.reshape(len(ink), rows, b, b).sum(2, dtype=np.int32)
                first = (bands.cumsum(2, dtype=np.int32)+(b*b-1)//2)//(b*b)
                for k, grid in zip("ABC", targets):
                    column = np.repeat(grid[0], d//display)
                    counts[k] += int((first == column[None, :, None]).all(1).sum())
            if any(counts.values()):
                raise ValueError("A finer grid survived. Full search is needed for it.")
            checks.append(dict(display=display, source=b, first_column_matches=counts))
    return checks


def search(grid, b, bands, widths, steps):
    cols, rows = grid.shape
    area = b*b
    # Rounding up ties on gray rounds DOWN on ink, including for odd b.
    low = grid*area - (area-1)//2
    high = grid*area + area//2
    last = b*cols
    minimum = np.maximum(24, widths+7)

    @lru_cache(None)
    def suffix(x, carry):
        col, phase = divmod(x, b)
        length = b-phase
        start = bands[:, :, min(length, 64)]
        # Only the current column can have contributions from earlier glyphs.
        ok = np.ones(len(widths), dtype=bool)
        full = ok.copy()
        for r, tail in enumerate(carry):
            ok &= start[:, r] <= high[col, r] - tail
            full &= start[:, r] >= low[col, r] - tail
        ok &= full | (minimum < length)
        found = set()
        for i in np.flatnonzero(ok):
            end = x + int(widths[i])
            if end > last:
                continue
            symbol = SYMBOLS[i]
            # Include blank columns skipped over by a large glyph gap.
            n = min(cols-col, (phase+steps[i][-1][0])//b+1)
            edges = (np.arange(n+1)*b-phase).clip(0, 64)
            sums = np.diff(bands[i][:, edges], axis=1).T
            sums[0] += carry
            matches = ((sums >= low[col:col+n]) & (sums <= high[col:col+n])).all(axis=1)
            closed = next((j for j, good in enumerate(matches) if not good), n)
            if end > last-b and col+closed == cols:
                found.add(symbol)
            for advance, gap in steps[i]:
                nxt = x+advance
                skip = nxt//b-col
                if nxt >= last or skip > closed:
                    break
                tail = tuple(int(v) for v in sums[skip])
                for text in suffix(nxt, tail):
                    found.add(symbol+gap+text)
                    if len(found) >= 2:
                        return tuple(sorted(found))
        return tuple(sorted(found))

    texts = {s for x in range(24) for s in suffix(x, (0,)*rows)}
    suffix.cache_clear()
    return texts


def main(folder):
    sides, targets = zip(*(read_grid(folder / f"{k}.png") for k in "ABC"))
    rows = targets[0].shape[1]
    assert len(set(sides)) == 1 and rows > 1 and all(t.shape[1] == rows for t in targets)
    candidates = [b for b in range(1, 73) if (72+b-1)//b == rows]
    # The chart decoder only trims and indexes individual glyphs.
    ink, widths = alphabet(folder / "chart.png")
    finer = finer_displays(sides[0], targets, ink)
    steps = [sorted({(max(24, w+g)+24*len(s), s) for g in range(7, 14)
                     for s in ("", " ")}) for w in widths]
    widths = np.asarray(widths)
    result = {}
    for b in candidates:
        matches = {k: set() for k in "ABC"}
        for y in range(9):
            canvas = np.pad(ink, ((0, 0), (y, b*rows-64-y), (0, 0)))
            ink_rows = canvas.reshape(len(ink), rows, b, 64).sum(2, dtype=np.int32)
            bands = np.pad(ink_rows.cumsum(2, dtype=np.int32), ((0, 0), (0, 0), (1, 0)))
            for k, grid in zip("ABC", targets):
                if len(matches[k]) < 2:
                    matches[k].update(search(grid, b, bands, widths, steps))
        result[b] = {k: sorted(ss)[:2] for k, ss in matches.items()}

    report = dict(display_cell=sides[0], rows=rows, candidates=candidates, finer_checks=finer,
                  assumptions=__doc__, witnesses_up_to_two=result)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    for k in "ABC":
        valid = [(side, text) for side, found in result.items() for text in found[k]]
        if len(valid) != 1:
            raise SystemExit(f"{k} has {len(valid)} or more matching pairs of size and text")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
