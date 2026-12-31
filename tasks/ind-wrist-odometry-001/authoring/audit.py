"""Independent positional accuracy and integrated-error checks on released final answers."""

import json
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import metrics, read  # noqa: E402


def score(pred, reference, cuts):
    error = np.linalg.norm(pred - reference, axis=-1)
    ok = np.all(error <= 25, axis=1)
    bad = np.flatnonzero(~ok)
    details = []
    for take, (a, b) in enumerate(pairwise(cuts), 11):
        drift = []
        for h in (0, 1):

            def meter(p):
                return np.r_[
                    0.0, np.cumsum(np.linalg.norm(np.diff(p[a:b, h], axis=0), axis=1))
                ]

            gt = meter(reference)
            got = meter(pred)
            peak = float(np.max(abs(got - gt)))
            lim = max(250, gt[-1] * 0.05)
            drift.append(dict(peak=peak, limit=lim, ok=bool(peak <= lim)))
        details.append(
            dict(
                take=take,
                count=int(b - a),
                paired=int(ok[a:b].sum()),
                passed=bool(ok[a:b].mean() >= 0.75),
                arms=drift,
            )
        )
    return dict(
        paired=int(ok.sum()),
        total=len(ok),
        failed_windows=(bad + 1).tolist(),
        median_mm=np.median(error, axis=0).tolist(),
        p90_mm=np.percentile(error, 90, axis=0).tolist(),
        takes=details,
    )


def analyze(path):
    ref = json.loads((ROOT / "tests/gt.json").read_text())
    truth = np.asarray(ref["path"]).reshape(-1, 2, 3)
    submit = read(path)
    answer = np.asarray(submit).reshape(-1, 2, 3)
    digest = score(answer, truth, np.r_[0, np.cumsum(ref["blocks"])])
    diag = metrics(submit, ref)
    assert digest["paired"] == diag["paired"]
    for x, y in zip(digest["takes"], diag["takes"], strict=True):
        assert x["passed"] == y["local_ok"] and x["paired"] == y["paired"]
        for u, v in zip(x["arms"], y["arms"], strict=True):
            assert (
                abs(u["peak"] - v["peak_error_mm"]) < 1e-6
                and abs(u["limit"] - v["limit_mm"]) < 1e-6
            )
            assert u["ok"] == v["drift_ok"]
    return digest


def main():
    for d in sorted((ROOT / "authoring/frontier").glob("trial-*")):
        m = analyze(d / "answer.json")
        r = json.loads((d / "result.json").read_text())
        assert (
            m["paired"] == r["correct"]
            and m["failed_windows"] == r["wrong_rows_one_based"]
        )
        print(
            d.name,
            m["paired"],
            "of",
            m["total"],
            "median and p90 mm (L/R)",
            np.round(m["median_mm"], 2),
            np.round(m["p90_mm"], 2),
        )
        for t in m["takes"]:
            print(
                t["take"],
                t["paired"],
                t["count"],
                *[f"{a['peak']:.2f}/{a['limit']:.2f}" for a in t["arms"]],
            )


if __name__ == "__main__":
    main()
