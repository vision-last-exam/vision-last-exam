"""Audit clip chronology and weak card priors. See red.md for usage."""

import argparse
import hashlib
import json
from pathlib import Path


import av
import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.spatial.distance import pdist, squareform

cv.setNumThreads(1)
LETTERS = "ABCDEFGH"


def decode(path):
    with av.open(str(path)) as video:
        stream = video.streams.video[0]
        stream.thread_count = 1
        assert (stream.width, stream.height) == (896, 504)
        lengths, frames = [], []
        for packet in video.demux(stream):
            if packet.pts is not None:
                lengths.append((packet.pts, packet.size))
            for frame in packet.decode():
                y = frame.to_ndarray(format="gray")
                frames.append(
                    y.reshape(126, 4, 224, 4).mean(axis=(1, 3), dtype=np.float32)
                )
    assert len(lengths) == len(frames) == 570
    return np.array([s for _, s in sorted(lengths)]), np.stack(frames).reshape(570, -1)


def oriented(node):
    return (1 if node % 2 else -1) * ((node + 1) // 2)


def other(node):
    return node + (1 if node % 2 else -1)


def greedy(cost):
    remaining = set(range(1, len(cost) - 1))
    path, tip = [], 0
    while remaining:
        nxt = min(remaining, key=lambda k: (cost[tip, k], k))
        path.append(oriented(nxt))
        tip = other(nxt)
        remaining.remove(tip)
        remaining.remove(nxt)
    return path


def optimal(cost):
    """Minimum-cost path with both ends anchored and every burst traversed once.

    Match exposed frame endpoints. If a solution contains a detached cycle,
    forbid that subtour and optimize again. Internal burst links are fixed.
    """
    stop = len(cost) - 1
    left, right = np.triu_indices(stop + 1, k=1)
    keep = ((left + 1) // 2 != (right + 1) // 2) & ~((left == 0) & (right == stop))
    left, right = left[keep], right[keep]
    degree = np.zeros((stop + 1, len(left)))
    degree[left, np.arange(len(left))] = 1
    degree[right, np.arange(len(left))] = 1
    constraints = [LinearConstraint(degree, 1, 1)]
    while True:
        fit = milp(
            cost[left, right],
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=constraints,
            options={"mip_rel_gap": 0},
        )
        if not fit.success:
            raise RuntimeError(fit.message)
        mate = {}
        for i in np.flatnonzero(fit.x > 0.5):
            a, b = int(left[i]), int(right[i])
            mate[a], mate[b] = b, a
        unseen = set(range(1, stop))
        path, nxt = [], mate[0]
        while nxt != stop:
            path.append(oriented(nxt))
            unseen.difference_update((nxt, other(nxt)))
            nxt = mate[other(nxt)]
        if not unseen:
            return path
        while unseen:
            cycle, nxt = set(), min(unseen)
            while nxt not in cycle:
                cycle.update((nxt, other(nxt)))
                nxt = mate[other(nxt)]
            unseen.difference_update(cycle)
            internal = np.isin(left, list(cycle)) & np.isin(right, list(cycle))
            constraints.append(
                LinearConstraint(internal.astype(float), -np.inf, len(cycle) // 2 - 1)
            )


def cost_matrix(values):
    return squareform(pdist(values, "cityblock")) / values.shape[1]


def offset(a, b, c):
    """Subpixel displacement from a one-dimensional quadratic peak."""
    return 0.5 * (a - c) / (a + c - 2 * b) if a + c < 2 * b else 0.0


def registered_costs(ends, future):
    """Search translations both ways, then symmetrize each seam cost."""
    ends = ends.reshape(-1, 126, 224)
    future = future.reshape(ends.shape)
    corr, mae, velocity = np.zeros((3, len(ends), len(ends)))
    for i, target in enumerate(ends):
        query = target[11:-11, 18:-18].copy()
        h, w = query.shape
        for j, candidate in enumerate(ends):
            r = cv.matchTemplate(candidate, query, cv.TM_CCOEFF_NORMED)
            x, y = cv.minMaxLoc(r)[3]
            corr[i, j] = 1.0 - float(r[y, x])
            dx = offset(*r[y, x - 1 : x + 2]) if 0 < x < r.shape[1] - 1 else 0.0
            dy = offset(*r[y - 1 : y + 2, x]) if 0 < y < r.shape[0] - 1 else 0.0
            center = (x + (w - 1) / 2 + dx, y + (h - 1) / 2 + dy)
            for image, loss in ((ends, mae), (future, velocity)):
                shifted = cv.getRectSubPix(image[j], (w, h), center)
                loss[i, j] = np.abs(image[i, 11:-11, 18:-18] - shifted).mean()
    return [(v + v.T) / 2 for v in (corr, mae, velocity)]


def card_control(number):
    deck = [
        rank + suit for rank in "A 2 3 4 5 6 7 8 9 10 J Q K".split() for suit in "CDHS"
    ]
    cards = []
    for _ in range(4):
        number, index = divmod(number, len(deck))
        cards.append(deck.pop(index))
    return cards


def guess(key, path):
    start, stop = (345, 561) if key in "FGH" else (417, 561)
    length, images = decode(path)
    packets = length[start:stop].reshape(-1, 9)
    tips = [start - 1]
    for i in range(start, stop, 9):
        tips.extend([i, i + 8])
    tips.append(stop)
    inside = np.array(tips) + np.tile([-1, 1], len(tips) // 2)
    ends = images[tips]
    mae = cost_matrix(ends)
    future = ends + 0.5 * (ends - images[inside])
    packets_cost = cost_matrix(np.log1p(length[tips, None]))
    ids = np.arange(1, len(packets) + 1)
    raw = path.read_bytes()
    order = {
        "as_stored": ids.tolist(),
        "file_size": np.roll(ids, len(raw) % len(ids)).tolist(),
        "packet_sum": ((np.argsort(packets.sum(axis=1), kind="stable")) + 1).tolist(),
        "packet_path": optimal(packets_cost),
        "greedy_mae": greedy(mae),
        "optimal_mae": optimal(mae),
        "optimal_velocity": optimal(cost_matrix(future)),
    }
    labels = ("registered", "subpixel_mae", "subpixel_velocity")
    for label, costs in zip(labels, registered_costs(ends, future)):
        order[label + "_greedy"] = greedy(costs)
        order[label + "_optimal"] = optimal(costs)

    # Negative controls for card identities. Never read a visible face label.
    intro = images[0]
    cards = {
        "as_stored": ["AC", "AD", "AH", "AS"],
        "file_size": card_control(len(raw)),
        "packet_sum": card_control(int(packets.sum())),
        "packet_path": card_control(int(length[:9].sum())),
    }
    stats = card_control(
        round(float(intro.mean()) * 1e5) + round(float(intro.std()) * 1e4)
    )
    cards.update(
        dict.fromkeys(("greedy_mae", "optimal_mae", "optimal_velocity"), stats)
    )
    fallback = cards["as_stored"]
    return (
        {
            name: dict(order=seq, cards=cards.get(name, fallback))
            for name, seq in order.items()
        },
        hashlib.sha256(raw).hexdigest(),
    )


def predict(assets):
    attacks = {}
    hashes = {}
    for key in LETTERS:
        result, hashes[key] = guess(key, assets / f"{key}.mp4")
        for name, answer in result.items():
            attacks.setdefault(name, {})[key] = answer
        print(key, "complete", flush=True)
    return {"sha256": hashes, "attacks": attacks}


def score(candidates, truth):
    result = {}
    for method, guesses in candidates["attacks"].items():
        rows = {}
        for key in LETTERS:
            pred, target = guesses[key], truth[key]
            actual, wanted = pred["order"], target["order"]
            assert sorted(map(abs, actual)) == sorted(map(abs, wanted))
            signed = sum(x == y for x, y in zip(actual, wanted))
            unsigned = sum(abs(x) == abs(y) for x, y in zip(actual, wanted))
            direction = sum(x in wanted for x in actual)
            links = set(zip([0] + wanted, wanted + [0]))
            seams = sum(pair in links for pair in zip([0] + actual, actual + [0]))
            cards = sum(
                x == y for x, y in zip(pred["cards"], target["cards"], strict=True)
            )
            rows[key] = dict(
                signed=signed,
                unsigned=unsigned,
                direction=direction,
                seams=seams,
                cards=cards,
                exact_order=int(actual == wanted),
                exact_cards=int(cards == 4),
                exact_take=int(pred == target),
            )
        result[method] = dict(
            totals={k: sum(r[k] for r in rows.values()) for k in rows["A"]},
            by_take=rows,
            reward=int(guesses == truth),
        )
    return {"sha256": candidates["sha256"], "methods": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["predict", "score"])
    parser.add_argument(
        "path", type=Path, help="assets folder for predict, gt.json for score"
    )
    args = parser.parse_args()
    if args.operation == "predict":
        report = predict(args.path)
        output = "red-predictions.json"
    else:
        report = score(
            json.loads(Path("red-predictions.json").read_text()),
            json.loads(args.path.read_text()),
        )
        output = "red-results.json"
        for name, entry in report["methods"].items():
            print(name, entry["totals"])
    Path(output).write_text(json.dumps(report, indent=2) + "\n")
