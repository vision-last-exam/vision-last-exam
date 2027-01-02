"""Shallow controls, including cross-trial supervision unavailable to solvers."""

import json
from pathlib import Path
import sys
import av
import numpy as np
from scipy.optimize import linear_sum_assignment

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
sys.path.insert(0, str(root / "tests"))
import decode as d  # noqa: E402
from evaluate import grade  # noqa: E402


def assign(score):
    # Strongest tick per position and record, then enforce no reuse.
    winners = score.argmax(2)
    _, ids = linear_sum_assignment(-score.max(2).repeat(2, 0))
    return [
        [[int(k) + 1, int(winners[i, k])] for k in row]
        for i, row in enumerate(ids.reshape(12, 2))
    ]


def controls():
    assets = root / "environment/assets"
    imgs, bank = d.read(assets)
    truth = json.loads((root / "tests/gt.json").read_text())["runs"]
    with av.open(str(assets / "decay.avi")) as f:
        assert not f.metadata and len(f.streams) == 1 and not f.streams[0].metadata
        sizes = np.array([x.size for x in f.demux(video=0) if x.size]).reshape(12, 48)
    x = imgs.astype(np.float32)
    rms = np.sqrt((bank**2).mean(1))
    zcr = (bank[:, :-1] * bank[:, 1:] < 0).mean(1)
    out = {}

    def score(name, runs):
        row = grade(runs, truth)
        out[name] = {
            k: row[k]
            for k in [
                "correct_points",
                "correct_ids",
                "correct_sites",
                "correct_runs",
                "reward",
            ]
        }

    for name, values in [
        ("order", np.arange(32)),
        ("rms", rms),
        ("zero_crossings", zcr),
        ("crest", np.abs(bank).max(1)),
    ]:
        order = np.argsort(values)[:24].reshape(12, 2)
        score(name, [[[[int(k) + 1, 0] for k in site] for site in order]] * 12)
    flat, images = d.scans(assets)
    maps = images[:, None].astype(float)
    shutters = d.recover_shutters(flat)
    features = {
        "map_moments": np.c_[
            maps.mean((2, 3)), maps.std((2, 3)), maps.max((2, 3)), maps.min((2, 3))
        ],
        "map_histogram": np.stack(
            [np.histogram(np.log1p(x), 128, (0, 23))[0] for x in maps]
        ),
        "power": images.reshape(12, -1),
        "packet_size": sizes,
        "mean_std": np.c_[x.mean((2, 3)), x.std((2, 3))],
        "histogram": np.stack(
            [np.bincount(movie.ravel(), minlength=256) for movie in imgs]
        ),
        "endpoints": x[:, [0, 1, -1]]
        .reshape(12, 3, 16, 12, 16, 12)
        .mean((3, 5))
        .reshape(12, -1),
        "difference_energy": np.diff(x, axis=1).std((2, 3)),
    }
    labels = np.zeros((12, 12, 32, 16))
    for i, run in enumerate(truth):
        for j, site in enumerate(run):
            for k, tick in site:
                labels[i, j, k - 1, tick] = 1
    for name, F in features.items():
        Z = (F - F.mean(0)) / np.maximum(F.std(0), 1.0e-8)
        K = Z @ Z.T / Z.shape[1] + 1
        for method in ["nearest", "ridge"]:
            guesses = []
            for i in range(12):
                train = np.arange(12) != i
                if method == "nearest":
                    dist = ((Z[train] - Z[i]) ** 2).sum(1)
                    guesses.append(np.asarray(truth)[train][dist.argmin()].tolist())
                else:
                    coef = np.linalg.solve(
                        K[train][:, train] + 0.1 * np.eye(11), K[train, i]
                    )
                    guesses.append(
                        assign(np.einsum("n,nijk->ijk", coef, labels[train]))
                    )
            score(name + "_" + method, guesses)

    matched = []

    # Grant exact installations here to isolate the difficulty of
    # matching individual piano records to these intensity observations.
    def read(f):
        return json.loads((root / "authoring" / f).read_text())

    for frames, run, load in zip(
        maps, read("drives.json"), read("loads.json"), strict=True
    ):
        D, B, L = d.power_dictionary(
            run["speed"], np.array(load["mass"]), np.array(load["spring"]), bank
        )
        A = d.transport(shutters, B)
        q = d.pos(A.T @ A, A.T @ (frames.ravel() / d.COUNTS), assume_a="pos")
        target = np.maximum(q.reshape(16, 144).mean(0), 0) / L
        col = abs(D) ** 2
        corr = (target @ col) / np.linalg.norm(col, axis=0)
        # A single isolated atom changes scale with tick, so the
        # normalized correlation is constant. Fix tied ticks to zero.
        matched.append(
            assign(np.repeat(corr.reshape(12, 32, 16)[:, :, :1], 16, axis=2))
        )
    score("power_matched_filter", matched)
    return dict(rms_range=[float(rms.min()), float(rms.max())], scores=out)


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2))
