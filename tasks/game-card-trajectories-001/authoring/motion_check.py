"""Replay the registered observations and quantify sensitivity to position errors."""

from pathlib import Path
import json
import sys
import numpy as np
from export import order

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))


def audit():
    from decode import solve, track, recover, costs, origin
    from export import crops
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist
    import av

    raw = json.loads((ROOT / "authoring/centers.json").read_text())
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    result = {}
    for name, (code, _) in order().items():
        data = json.loads((ROOT / "solution/landmarks" / (name + ".json")).read_text())
        with av.open(str(ROOT / "environment/assets" / (name + ".mp4"))) as video:
            video.streams.video[0].thread_count = 1
            planes = np.stack(
                [f.to_ndarray()[:504].copy() for f in video.decode(video=0)]
            )
        count = 16 if name in "ABCDE" else 24
        start = 561 - 9 * count
        scores = costs(planes, start, count, 9)
        path, value, selected = recover(scores)
        _, second, _ = recover(scores, selected)
        assert path == truth[name]["order"]
        sequence = list(range(start))
        for n in path:
            left = start + 9 * (abs(n) - 1)
            sequence.extend(list(range(left, left + 9))[:: 1 if n > 0 else -1])
        sequence.extend(range(561, 570))
        opening, obs = track(planes, data, sequence, start)
        shifts = crops(name)
        recovered = sum(
            origin(planes[int(k)], pat) == shifts[int(k)]
            for k, pat in data["views"].items()
        )

        # Centers are anonymous. A one-pixel displacement may exchange
        # two sorted rows when their horizontal projections coincide.
        deltas = []
        for t, points in obs.items():
            reference = np.asarray(raw[code][str(t)])
            rows, cols = linear_sum_assignment(cdist(points, reference))
            deltas.extend(np.abs(np.asarray(points)[rows] - reference[cols]))
        errors = np.asarray(deltas)

        def outcome(links, scale, sigma=0, seed=0):
            final = solve(obs, links, scale, sigma, seed)[max(obs)]
            return [opening[ord(k) - ord("A")] for k in final]

        scale = 5 if data["shallow"] else 1

        def hits(p):
            return sum(a == b for a, b in zip(p, truth[name]["cards"]))

        pred = outcome(data["links"], scale)
        assert pred == truth[name]["cards"]
        result[name] = dict(
            keyframes=len(obs),
            gap=float(second - value),
            blocks=count,
            exact_crop=recovered,
            max_registration_change=int(errors.max()),
            coordinates_changed=int(np.count_nonzero(errors)),
            centers=hits(outcome([], 1)),
            rectified=hits(outcome([], scale)),
            linked=hits(pred),
            full_matches_per_100={
                sigma: sum(
                    outcome(data["links"], scale, sigma, seed) == truth[name]["cards"]
                    for seed in range(100)
                )
                for sigma in (0.5, 1, 2)
            },
        )
        print(name, result[name], file=sys.stderr, flush=True)
    return result


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
