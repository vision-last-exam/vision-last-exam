"""Ablate projections, timing, local measurements and the one-to-one constraint.

Run on the author side. Default input is the delivered task only. Optional
--cache stores the raw flow arrays in a separate empty working directory.
"""
import argparse
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import rankdata


def tracks(path, name, cache):
    file = cache / (name + ".npz") if cache else None
    if file and file.exists():
        with np.load(file) as z:
            return z["main"], z["cam"]
    obs = r.measure(path / "environment/assets" / (name + ".mp4"),
                    path / "solution" / (name + ".txt"))
    if file:
        cache.mkdir(parents=True, exist_ok=True)
        np.savez(file, main=obs[0], cam=obs[1])
    return obs


def run(task, cache):
    data = np.loadtxt(task / "environment/assets/motion.csv", skiprows=1, delimiter=",") / 100
    rough = np.sqrt(np.mean(np.diff(data, axis=0)**2, axis=0))
    raw = [tracks(task, name, cache) for name in ("front", "side")]
    obs = [r.acceleration(*o) for o in raw]
    views = r.visual(*obs)
    signals = [r.score_view(v, data) for v in views]
    d = np.mean(signals, axis=0)
    table = {}

    def show(name, tensor, time_search=True):
        s = tensor.max(0) if time_search else tensor[r.LAGS == 0][0]
        picks = s.argmax(1)
        plain = linear_sum_assignment(-s)[1]
        best, constrained = r.assignment(s, rough)
        other = []
        for row, col in enumerate(constrained):
            copy = s.copy()
            copy[row, col] = -100
            other.append(r.assignment(copy, rough))
        runner, alt = max(other, key=lambda x: x[0])
        assert best >= runner - 2e-6
        table[name] = (picks, plain, constrained, best, runner, alt)

    def score(views):
        return np.mean([r.score_view(v, data) for v in views], axis=0)

    show("full", d)
    show("same_origin", d, False)
    for name, single in zip(("front", "side", "orthogonal"), signals):
        show(name, single)
    for index, label in enumerate(("vertical", "force", "shock")):
        # Three projections at three scales for each cue.
        similarities = []
        target = data if index != 2 else abs(data - .5)
        for view in views:
            x = (rankdata(view[index], axis=0) - .5) / len(view[index])
            for fast, slow in ((.8, 0), (.7, 4), (2, 25)):
                a, b = r.smooth(x, fast), r.smooth(target, fast * 10 / 3)
                if slow:
                    a -= r.smooth(a, slow)
                    b -= r.smooth(b, slow * 10 / 3)
                similarities.append(r.lag_scores(a, b))
        show(label, np.mean(similarities, axis=0))

    # Short-track speed can be measured without a gravity or projection model.
    # Give it the same semantic initialization and independent timing search.
    speeds = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for x, room in raw:
            diff = (x - np.nanmedian(room, 1)[:, None, None])
            v = np.nanmedian((diff[..., 1] - diff[..., 0]) / 2, 2)
            speeds.append(np.nan_to_num(np.linalg.norm(v, axis=2)))
    for k, target in [("signed", data), ("absolute", abs(data - .5))]:
        for sigma in (.8, 2., 5.):
            speed_evidence = []
            for x in speeds:
                a = (rankdata(x, axis=0) - .5) / len(x)
                speed_evidence.append(r.lag_scores(r.smooth(a, sigma), r.smooth(target, sigma * 10 / 3)))
            show("speed_" + k + "_" + str(sigma), np.mean(speed_evidence, axis=0))

    for factor in (.9, 1.1):
        changed = [(a / factor, b / factor) for a, b in obs]
        show("gravity_" + str(factor), score(r.visual(*changed)))
    for step in (.25, .5, 1., 2.):
        quantized = [r.acceleration(np.round(x / step) * step, np.round(cam / step) * step)
                     for x, cam in raw]
        show("flow_step_" + str(step), score(r.visual(*quantized)))
    for name, y, x in [("center", 1, 1), ("up", 0, 1), ("down", 2, 1),
                       ("left", 1, 0), ("right", 1, 2)]:
        patch = np.arange(49).reshape(7, 7)[y:y+5, x:x+5].flatten()
        part = [r.acceleration(m[:, :, patch], room) for m, room in raw]
        show("patch_" + name, score(r.visual(*part)))

    # Drop the contribution from each temporal block after smoothing and
    # centering, on the visual clock. Preserve the original time axis.
    original_lag = r.lag_scores
    length = len(views[0][0])
    for i, omitted in enumerate(np.array_split(np.arange(length), 5), 1):
        def masked_lag(x, y):
            t = np.arange((len(x) - 1) * 10 // 3) * .3
            k = t.astype(int)
            a = r.standard(x[k] + (x[k + 1] - x[k]) * (t - k)[:, None])
            a[(t >= omitted[0]) & (t < omitted[-1] + 1)] = 0
            n = r.next_fast_len(2 * max(len(a), len(y)))
            A, B = r.rfft(a, n, axis=0), r.rfft(r.standard(y), n, axis=0)
            cross = r.irfft(A[:, :, None] * B[:, None, :].conj(), n, axis=0)
            return (cross[r.LAGS] / len(y)).astype(np.float32)
        r.lag_scores = masked_lag
        try:
            show("omit_fifth_" + str(i), score(views))
        finally:
            r.lag_scores = original_lag

    gt = np.roll(np.array(json.loads((task / "tests/gt.json").read_bytes())["sensors"]) - 1, 6)
    print("control,independent_hits,distinct_IDs,unconstrained_hits,constrained_hits,score,runner,gap,wrong_positions")
    for name, (p, u, c, best, other, alt) in table.items():
        wrong = np.flatnonzero(np.roll(c != gt, 6)) + 1
        print(name, sum(p == gt), len(set(p)), sum(u == gt), sum(c == gt),
              f"{best:.6f}", f"{other:.6f}", f"{best-other:.6f}",
              " ".join(map(str, wrong)) or "-", sep=",")
    print("Independent IDs in answer order", np.roll(table["full"][0] + 1, 6), file=sys.stderr)
    print("Wiring versus nearest competitor in answer order", file=sys.stderr)
    for k in (2, 5):
        mapping = table["full"][k]
        print(np.roll(mapping + 1, 6), file=sys.stderr)
    print("Bilateral hand terms, anatomical left then right by logger 1 then 11", file=sys.stderr)
    print(d.max(0)[[8, 2]][:, [0, 10]], file=sys.stderr)
    print(r.LAGS[d.argmax(0)[[8, 2]][:, [0, 10]]], file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task", type=Path)
    ap.add_argument("--cache", type=Path)
    a = ap.parse_args()
    sys.path.insert(0, str(a.task.resolve() / "solution"))
    import restore as r
    run(a.task, a.cache)
