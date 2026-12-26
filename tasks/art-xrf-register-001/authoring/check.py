"""Check the raster using independent segment enumeration and tie handling."""
import itertools
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ELEMENTS = ("Fe", "Cu", "Pb")
OPS = ["N0", "N1", "N2", "N3", "H0", "H1", "H2", "H3"]


def measure():
    """Recover each strip by exact pixel agreement, without the oracle's distances."""
    pixels = np.asarray(Image.open(ROOT / "environment/assets/plate.png"), dtype=int)
    maps = []
    heights = np.empty((4, 3, 4, 9), int)
    dots = np.all(pixels == [185, 77, 36], axis=-1)
    edges = np.all(pixels == [24, 55, 80], axis=-1)
    least = 10**6
    switches = 0
    for col in range(3):
        x = 68 + 476 * col
        image = pixels[92:500, x : x + 408]
        cells = image.reshape(17, 24, 17, 24, 3)
        assert (cells == cells[:, 0:1, :, 0:1, 0:1]).all()
        maps.append(image[::24, ::24, 0])
        for row in range(4):
            floor = 902 + 330 * row
            previous = None
            for step in range(10):
                left = x + 12 + 40 * step
                pos = np.where(dots[floor - 307 : floor + 8, left])[0] + floor - 307
                centers = pos.reshape(4, 3)
                assert np.all(np.diff(centers, axis=1) == 1)
                assert np.diff(centers[:, 1]).min() >= 4
                y = centers[::-1, 1]
                if previous is None:
                    previous = zero = y
                    continue
                # Compare all 24 ways to connect the markers. Skip two
                # columns at each edge so neighboring segments cannot intrude.
                region = np.s_[floor - 307 : floor + 8, left - 38 : left - 1]
                observed = edges[region]
                strokes = np.empty((4, 4, 315, 37), bool)
                for a, b in itertools.product(range(4), repeat=2):
                    img = Image.new("1", (1488, 1920))
                    draw = ImageDraw.Draw(img)
                    draw.line(
                        (left - 40, int(previous[a]), left, int(y[b])), fill=1, width=2
                    )
                    strokes[a, b] = np.array(
                        img.crop((left - 38, floor - 307, left - 1, floor + 8))
                    )
                errors = []
                for q in itertools.permutations(range(4)):
                    render = strokes[np.arange(4), q].any(0)
                    errors.append((int(np.count_nonzero(observed ^ render)), q))
                (error, order), (second, _) = sorted(errors)[:2]
                assert error == 0 and second > 0
                least = min(least, second)
                previous, prior = y[list(order)], previous
                switches += int(
                    not np.array_equal(np.argsort(previous), np.argsort(prior))
                )
                heights[row, col, :, step - 1] = zero - previous
    print(
        "Strips with crossings", switches, "minimum competing pixel mismatches", least
    )
    return np.array(maps), heights


def lines():
    pts = []
    for y, x in itertools.product(range(17), repeat=2):
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            line = [(x + dx * k, y + dy * k) for k in range(4)]
            if all(0 <= n < 17 for n in line[-1]):
                pts.extend([line, line[::-1]])
    assert len(pts) == 1736
    return np.array(pts)


def sample(maps, xy):
    values = []
    for op in OPS:
        x, y = xy.transpose(2, 0, 1)
        # Convert a reference-frame coordinate into its unregistered location.
        for _ in range(int(op[1])):
            x, y = y, 16 - x
        if op[0] == "H":
            x = 16 - x
        values.append(maps[:, y, x])
    return np.stack(values, axis=1)


def analyze(pix, signal, tol=0, channels=(0, 1, 2)):
    xy = lines()
    index = signal.argsort(-1, kind="stable")
    # If any two ordered gray values differ in the wrong direction by
    # more than 2*tol, perturbations of size tol cannot restore strict order.
    cond = np.ones((4, 3, 3, 8, len(xy)), bool)
    for i, j in itertools.combinations(range(4), 2):
        cond &= (
            (pix[:, :, :, index[:, :, j]] - pix[:, :, :, index[:, :, i]]) > -2 * tol
        ).transpose(3, 4, 0, 1, 2)
    counts = []
    winner = None
    for names in itertools.permutations(ELEMENTS):
        for op1, op2 in itertools.product(range(8), repeat=2):
            ops = (0, op1, op2)
            allowed = np.ones((4, len(xy)), bool)
            for c in channels:
                mid = names.index(ELEMENTS[c])
                allowed &= cond[:, c, mid, ops[mid]]
            nums = allowed.sum(1)
            counts.append(nums)
            if np.all(nums == 1):
                ids = allowed.argmax(1)
                winner = dict(
                    elements=dict(zip("ABC", names)),
                    align=dict(B=OPS[op1], C=OPS[op2]),
                    tracks={
                        f"T{k}": xy[j, [0, 3]].flatten().tolist()
                        for k, j in enumerate(ids, 1)
                    },
                )
    counts = np.asarray(counts)
    full = int(np.prod(counts, axis=1).sum())
    return full, winner if full == 1 else None, counts


def main():
    maps, h = measure()
    signal = 3 * h[..., 3:6].sum(-1) - h.sum(-1)
    expected = json.loads((ROOT / "tests/gt.json").read_text())
    xy = lines()
    pix = sample(maps, xy)
    margin = int(np.diff(np.sort(signal, axis=-1), axis=-1).min())
    print("Minimum separation in twice net signal", margin)
    assert margin > 24
    full, winner, c = analyze(pix, signal)
    assert full == 1 and winner == expected
    print("Separate fits", c.sum(0), "complete", full)
    for omitted in range(4):
        subtotal = np.delete(c, omitted, axis=1).prod(1)
        print(
            "Drop",
            omitted + 1,
            "registrations",
            np.count_nonzero(subtotal),
            "fits",
            subtotal.sum(),
        )
        assert np.count_nonzero(subtotal) > 1
    for pair in itertools.combinations(range(3), 2):
        sub = analyze(pix, signal, channels=pair)[0]
        print("Channels", pair, "complete fits", sub)
        assert sub > 1
    n, robust, _ = analyze(pix, signal, tol=1)
    assert n == 1 and robust == expected
    selected = []
    for track in expected["tracks"].values():
        (idx,) = np.where((xy[:, [0, 3], :].reshape(-1, 4) == track).all(1))[0]
        for i, op in enumerate(["N0", *[expected["align"][k] for k in "BC"]]):
            selected.append(pix[i, OPS.index(op), idx])
    smallest = np.diff(np.sort(selected, axis=-1), axis=-1).min()
    assert smallest > 2
    print(
        "One-gray-level perturbation candidate bound", n, "minimum actual gap", smallest
    )
    no_crossing = np.sort(h + np.arange(4)[None, None, :, None] * 26, axis=2)
    false = 3 * no_crossing[..., 3:6].sum(-1) - no_crossing.sum(-1)
    print("Vertical ordering without tracing", analyze(pix, false)[0], "fits")
    for name, alternative in [
        ("peak", h.max(-1)),
        ("central", h[..., 3:6].sum(-1)),
        ("gross", h.sum(-1)),
    ]:
        bad = (alternative.argsort(-1, kind="stable") != signal.argsort(-1)).any(-1)
        ties = np.any(np.diff(np.sort(alternative, axis=-1), axis=-1) == 0, axis=-1)
        print(
            name,
            "wrong or tied panels",
            (ties | bad).sum(),
            "fits after stable tie break",
            analyze(pix, alternative)[0],
        )
    print("Sampled correlations")
    for i, j in itertools.combinations(range(3), 2):
        y, x = np.indices((17, 17))
        data = sample(maps, np.stack((x, y), -1))
        print(
            i,
            j,
            [
                round(float(np.corrcoef(maps[i].ravel(), a.ravel())[0, 1]), 3)
                for a in data[j]
            ],
        )


if __name__ == "__main__":
    main()
