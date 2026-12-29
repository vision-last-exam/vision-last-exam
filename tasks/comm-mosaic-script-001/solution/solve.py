"""Search for up to two distinct strings per offset under the authoring rules.

The four PNGs are the only input files. The constants below implement the
renderer described in authoring/README.md. The short prompt withholds them."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIDE = 30
ADVANCE = 24
AREA = SIDE**2
SYMBOLS = "".join(chr(n) for n in range(33, 127)) + "".join(
    bytes((hi, lo)).decode("gb2312")
    for hi in range(176, 216)
    for lo in range(161, 255)
    if hi < 215 or lo <= 249
)


def alphabet(path):
    # Store ink (255 minus luminance), with the trimmed glyphs left aligned.
    sheet = np.asarray(Image.open(path))
    assert sheet.shape == (55*64, 70*64) and sheet.dtype == np.uint8
    tiles = 255 - sheet.reshape(55, 64, 70, 64).transpose(0, 2, 1, 3).reshape(-1, 64, 64)
    assert not np.any(tiles[0]) and len(tiles) == len(SYMBOLS)+1
    ink = np.zeros_like(tiles[1:])
    widths = []
    for i, tile in enumerate(tiles[1:]):
        start, *_, last = np.flatnonzero(tile.max(axis=0))
        width = last+1-start
        widths.append(int(width))
        ink[i, :, :width] = tile[:, start:last+1]
    # With phase <= 29, gap <= 13 and one optional space, at most four
    # columns close per transition. Ink after those columns must be zero.
    assert max(widths) + (SIDE-1) + 13 + ADVANCE < 5*SIDE
    return ink, widths


def grid(path):
    pixels = np.asarray(Image.open(path))
    cells = pixels[::48, ::48].astype(np.int32)
    assert cells.shape[0] == 3
    assert np.array_equal(cells.repeat(48, axis=0).repeat(48, axis=1), pixels)
    return (255-cells).T


def templates(ink, top):
    """Precompute unrounded ink sums, indexed by horizontal phase and glyph."""
    padded = np.pad(ink, ((0, 0), (top, 3*SIDE-64-top), (0, 0)))
    bands = padded.reshape(len(ink), 3, SIDE, 64).sum(axis=2, dtype=np.int32)
    integral = np.pad(bands.cumsum(axis=2, dtype=np.int32), ((0, 0), (0, 0), (1, 0)))
    bounds = (np.arange(5)*SIDE - np.arange(SIDE)[:, None]).clip(0, 64)
    return np.ascontiguousarray(np.diff(integral[:, :, bounds], axis=-1).transpose(2, 0, 3, 1))


def search(target, widths, table, tol=0):
    """Return up to two distinct texts and counts for one vertical placement."""
    # Rounding half up on white levels gives half DOWN on ink deficits.
    low = (target-tol)*AREA - AREA//2 + 1
    high = (target+tol)*AREA + AREA//2
    width = len(target)*SIDE
    # Before left edge x, all columns < x//SIDE are final. Only one column
    # can have a contribution from a previous glyph. Retain raw sums there.
    front = [{} for _ in range(width)]
    for x in range(24):
        front[x][(0, 0, 0)] = {""}
    minimum = np.maximum(ADVANCE, np.asarray(widths)+7)
    answers, states = set(), 0
    for x, bucket in enumerate(front):
        col, phase = divmod(x, SIDE)
        for tail, prefixes in bucket.items():
            states += 1
            # An advance can be shorter than a block. If the next glyph can
            # start in this column, reject excess ink but allow a deficit.
            a, b = low[col]-tail, high[col]-tail
            first = table[phase, :, 0]
            within_max = (first <= b).all(axis=1)
            complete = (first >= a).all(axis=1)
            ok = within_max & (complete | (phase+minimum < SIDE))
            for idx in np.flatnonzero(ok):
                w = widths[idx]
                end = x+w
                if end > width:
                    continue
                # The carry also counts if this advance closes zero columns.
                blocks = table[phase, idx].copy()
                blocks[0] += tail
                good = 0
                while good < min(4, len(target)-col):
                    v = blocks[good]
                    if (v < low[col+good]).any() or (v > high[col+good]).any():
                        break
                    good += 1
                strings = {p+SYMBOLS[idx] for p in prefixes}
                if end > width-SIDE and col+good == len(target):
                    answers.update(strings)
                    if len(answers) >= 2:
                        return answers, states
                for step in range(max(ADVANCE, w+7), max(ADVANCE, w+13)+1):
                    for space in (False, True):
                        nxt = x + step + space*ADVANCE
                        closed = nxt//SIDE-col
                        if nxt >= width or closed > good:
                            continue
                        tail2 = tuple(blocks[closed]) if closed < 4 else (0, 0, 0)
                        dest = front[nxt].setdefault(tail2, set())
                        # All prefixes in this bucket have identical continuations.
                        for text in strings:
                            if len(dest) < 2:
                                dest.add(text + (" " if space else ""))
    return answers, states


def decode(folder, tol=0):
    ink, widths = alphabet(folder/"chart.png")
    targets = {key: grid(folder/(key+".png")) for key in "ABC"}
    result = {key: {} for key in targets}
    for top in range(9):
        table = templates(ink, top)
        for key, target in targets.items():
            found, states = search(target, widths, table, tol)
            result[key][top] = (sorted(found), states)
    return result


def unique(result):
    answer = {}
    for key, trials in result.items():
        valid = {text for texts, _ in trials.values() for text in texts}
        if len(valid) != 1:
            raise ValueError(f"{key}: {len(valid)} distinct witnesses found")
        answer[key] = valid.pop()
    return answer


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    recovered = unique(decode(workspace))
    (workspace/"answer.json").write_text(json.dumps(recovered, ensure_ascii=False)+"\n", encoding="utf-8")
