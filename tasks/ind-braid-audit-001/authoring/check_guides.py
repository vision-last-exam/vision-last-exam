"""Check every measured fibre seam against every admissible rival and reversal."""

import sys
from pathlib import Path

import numpy as np
from generate import ROOT, relay_record

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from assemble import assemble
from branches import active, factor, pair, parent, rail, summary, undo
from bundles import inverse


def groundtruth(channel):
    track = (
        np.arange(92 * 128 * 4)
        .reshape(92, 128, 2, 2)
        .transpose(0, 2, 1, 3)
        .reshape(184, 256)
    )
    for k in range(2):
        code = np.array(relay_record()[2 * channel + k])
        h, w = code.shape
        sub = track[2 * k : 2 * k + 4 * h, 2 * k : 2 * k + 4 * w]
        blocks = sub.reshape(h, 4, w, 4).transpose(0, 2, 1, 3)
        new = np.empty_like(blocks)
        for (i, j), v in np.ndenumerate(code):
            p = blocks[i, j]
            if v % 8 >= 4:
                p = p[:, ::-1]
            new[divmod(v // 8, w)] = np.rot90(p, v % 4)
        blocks[:] = new
    out = np.zeros(92 * 128, int)
    for j, x in enumerate(
        track.reshape(92, 2, 128, 2).transpose(0, 2, 1, 3).reshape(-1, 2, 2)
    ):
        s = next(
            s
            for s in range(8)
            if np.array_equal(inverse(x, s) % 4, np.arange(4).reshape(2, 2))
        )
        out[x[0, 0] // 4] = 8 * j + s
    return out[active()]


def verify_branches(frames):
    anchors = {
        (s, tile)
        for s, n in enumerate((46 * 64, 45 * 63))
        for tile in range(n)
        if rail(tile, s)
    }
    predictions, conf = pair(*(summary(frames, ch) for ch in (2, 1, 0)))
    for channel, hit in enumerate(predictions, 1):
        exact = groundtruth(channel)
        good = hit == exact
        print(
            "branch",
            channel,
            "correct provisional links",
            good.sum(),
            "out of",
            len(hit),
            "worst incorrect score",
            np.max(conf[~good], initial=-1),
            "strong links",
            (conf >= 0.75).sum(),
        )
        assert np.all(good[conf >= 0.75])
        seen = set(anchors)
        links = [
            ((0, parent(int(p), 0)[0]), (1, parent(int(q) // 8, 1)[0]))
            for p, q in zip(active()[conf >= 0.75], hit[conf >= 0.75], strict=True)
        ]
        while True:
            n = len(seen)
            for a, b in links:
                if a in seen or b in seen:
                    seen.update([a, b])
            if n == len(seen):
                break
        print("reachable vertices", len(seen), "of", 46 * 64 + 45 * 63)
        assert len(seen) == 46 * 64 + 45 * 63
        tables = factor(hit, conf)
        assert tables == relay_record()[2 * channel : 2 * channel + 2]
        undo(frames, 2 - channel, tables)


def verify():
    photos = sorted((ROOT / "environment/assets").glob("*.jpg"))
    frames = assemble(photos)
    # The standard deviation of a triplet is proportional to |U|.
    # This check uses no panel table, phase correction or optical model fit.
    a = np.stack([np.std(frame.astype(np.float32), axis=2) for frame in frames])
    cols = 12 + 24 * np.arange(4, 60)

    def variation(t):
        strip = t[:, 84:132]
        return np.mean((strip[:, :, cols] - strip[:, :, cols - 1]) ** 2, (1, 2))

    v, w = variation(a), variation(a[:, ::-1, ::-1])
    ratio = np.maximum(v, w) / np.minimum(v, w)
    print("smallest rail variance ratio", ratio.min())
    assert np.all(ratio > 1)

    oriented = [
        np.ascontiguousarray(f[::-1, ::-1]) if rev else f
        for f, rev in zip(frames, v > w)
    ]
    verify_branches(oriented)
    print("All four monochrome-stage tables match the manufacturing record")
    a = np.stack([np.std(frame.astype(np.float32), axis=2) for frame in oriented])
    # Apply the manufacturing record one layer at a time. A D4 transform
    # permutes the four edges and possibly reverses their sample order,
    # leaving the complete pool of directed candidate edges unchanged.
    for table in relay_record()[:2][::-1]:
        h, w = np.shape(table)
        start = 12 * (46 - h)
        section = a[:, start : start + 24 * h, start : start + 24 * w]
        tiles = section.reshape(27, h, 24, w, 24).transpose(1, 3, 0, 2, 4)
        original = tiles.copy()
        for (i, j), code in np.ndenumerate(table):
            y, x = divmod(code // 8, w)
            tile = np.rot90(original[y, x], -(code % 4), axes=(1, 2))
            tiles[i, j] = tile[:, :, ::-1] if (code % 8) >= 4 else tile
        # Adjacent rows in this vector form a physical pair of edges.
        horiz = tiles[5:-3, 2:-2]
        vert = tiles[4:-2, 3:-3]
        pairs = np.concatenate(
            [
                np.stack((horiz[:, :-1, :, :, -1], horiz[:, 1:, :, :, 0]), 2).reshape(
                    -1, 27, 24
                ),
                np.stack((vert[:-1, :, :, -1, :], vert[1:, :, :, 0, :]), 2).reshape(
                    -1, 27, 24
                ),
            ]
        )
        ids = np.arange(h * w).reshape(h, w)
        rows = ids[5:-3, 2:-2]
        cols = ids[4:-2, 3:-3]
        ids = np.r_[
            np.stack((rows[:, :-1], rows[:, 1:]), 2).ravel(),
            np.stack((cols[:-1], cols[1:]), 2).ravel(),
        ]
        pairs -= pairs.mean(2, keepdims=True)
        pairs /= np.sqrt((pairs**2).sum((1, 2), keepdims=True))
        flat = pairs.reshape(len(ids), -1)
        other = pairs[:, :, ::-1].reshape(len(ids), -1)
        best = (flat * flat[np.arange(len(ids)) ^ 1]).sum(1)
        rival = []
        for i in range(0, len(ids), 384):
            ix = np.arange(i, min(i + 384, len(ids)))
            direct = flat[ix] @ flat.T
            direct[np.arange(len(ix)), ix ^ 1] = -np.inf
            scores = np.maximum(direct, flat[ix] @ other.T)
            scores[ids[ix, None] == ids[None, :]] = -np.inf
            rival.extend(scores.max(axis=1))
        gap = best - rival
        print(
            "guide",
            h,
            w,
            "edges",
            len(ids),
            "lowest correct",
            best.min(),
            "minimum local gap",
            gap.min(),
        )
        assert gap.min() > 0


if __name__ == "__main__":
    verify()
