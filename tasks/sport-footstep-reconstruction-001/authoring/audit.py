"""Ablations of the visual solver, local geometry and search constraints."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import reconstruct as rec


def main():
    assets = ROOT / "environment/assets"
    data = json.loads((assets / "records.json").read_text())
    packets = data["packets"]
    geometry = rec.local_steps(packets)
    expected = np.array(json.loads((ROOT / "tests/gt.json").read_text())["heels_mm"])
    truth = np.argsort(json.loads((ROOT / "authoring/permutation.json").read_text()))

    def errors(order):
        return np.linalg.norm(rec.integrate(geometry, order) - expected, axis=1)

    def report(name, order=None):
        e = np.linalg.norm(expected, axis=1) if order is None else errors(order)
        rms = np.sqrt(np.mean(e**2))
        hits = "-" if order is None else str(np.sum(order == truth))
        print(f"{name:30} {hits:>3} {rms:10.3f} {e.max():10.3f} "
              f"{int(rms <= 135 and e.max() <= 270):3}", flush=True)

    print("Method                          hit     RMS mm     max mm   R")
    report("Prompt only, origin")
    report("Packet file order", np.arange(len(packets)))
    by_foot = [[i for i, r in enumerate(packets) if r["stance"] == side]
               for side in "RL"]
    report("Stable foot interleave", np.column_stack(by_foot).ravel())
    rng = np.random.default_rng(104729)
    passed, best = 0, np.inf
    for _ in range(10_000):
        order = np.column_stack([rng.permutation(ids) for ids in by_foot]).ravel()
        e = errors(order)
        rms = np.sqrt(np.mean(e**2))
        best = min(best, rms)
        passed += int(rms <= 135 and e.max() <= 270)
    print(f"Random alternating orders: {passed}/10000 pass, best RMS {best:.3f} mm")
    flow = rec.read_video(assets / "walk.mp4")
    by_side = rec.costs(data, flow)
    combined = by_side.sum(axis=0)
    median = rec.costs(data, flow[:, :, :2]).sum(axis=0)
    report("Median flow only", rec.search(data, median))
    for side, cost in zip(rec.SIDES, by_side):
        report(f"{side} camera only", rec.search(data, cost))
    for width in (1, 512, 1024, 2048, 4096):
        report(f"Two cameras, width {width}", rec.search(data, combined, width))
    finalists = rec.search(data, combined, alternatives=True)
    best = np.array(finalists[0][-1])
    print("Displaced footfalls:", (rec.CAL + np.flatnonzero(best != truth)).tolist())
    print("Two lowest costs in the final expansion:", [f[0] for f in finalists[:2]])
    report("Next retained finalist", np.array(finalists[1][-1]))
    report("Known sensor order", truth)


if __name__ == "__main__":
    main()
