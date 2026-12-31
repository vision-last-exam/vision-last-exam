"""Post-hoc framing diagnostics. This is never used by inference or scoring."""

import argparse
import hashlib
from itertools import pairwise
import json
from pathlib import Path
import sys

import numpy as np

from verify import source, frames

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from evaluate import read, metrics
from geometry import marks
from reconstruct import solve, summarize


def inspect_recording(src):
    _, cuts, rows = source(src)
    indices, starts = frames(cuts)
    q = np.array(rows)[indices].reshape(-1, 2, 3)
    camera = np.array(json.loads((ROOT / "solution/camera.json").read_text()))
    xy = np.stack([marks(q[:, s], s, camera)[:, :2] for s in (0, 1)], 1)
    pos = np.concatenate(
        [a + 10 * np.arange((b - a) // 10) for a, b in pairwise(starts[10:])]
    )
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    assert np.array_equal(np.rint(summarize(q, starts[10:])), gt["path"])
    assert len(pos) == 1535 and np.isfinite(xy).all()
    return xy[pos[:, None] + np.arange(10)], gt


def analyze(p, gt, xy, inset):
    inside = ((xy >= inset) & (xy < [320 - inset, 180 - inset])).all(-1)
    wrist_out = ~inside[:, :, :, 1].any(1)
    entire = wrist_out.any(1)
    both = (~inside.any((1, 3))).any(1)
    ref = np.asarray(gt["path"]).reshape(-1, 2, 3)
    pred = np.asarray(p).reshape(-1, 2, 3)
    correct = (np.linalg.norm(pred - ref, axis=2) <= 25).all(1)
    no_credit = correct & ~entire
    # Preserve the set of predictions for each arm but break their association
    # with the exact visual segments. This does not estimate a null p-value.
    shift = []
    for side in (0, 1):
        subset = np.flatnonzero(wrist_out[:, side])
        a, b = pred[subset, side], ref[subset, side]
        counts = [
            int(np.sum(np.linalg.norm(np.roll(a, i, axis=0) - b, axis=1) <= 25))
            for i in range(len(a))
        ]
        shift.append(
            dict(
                arm="LR"[side],
                n=len(subset),
                aligned=counts[0],
                best_nonzero_shift=max(counts[1:]),
                median_nonzero_shift=float(np.median(counts[1:])),
            )
        )
    # Keep every original denominator and give zero position credit for a
    # block if either wrist is outside in all ten frames. No imputed credit.
    blocks = np.array(gt["blocks"])
    starts = np.r_[0, np.cumsum(blocks)]
    by_take = np.add.reduceat(no_credit.astype(int), starts[:-1])
    # An additional counter stress test replaces absent wrists by linear
    # interpolation within a take. Hold endpoints. Never use true positions.
    # The missingness mask itself uses source data, so this is diagnostic only.
    y = pred.copy()
    for lo, hi in pairwise(starts):
        for s in (0, 1):
            known = np.flatnonzero(~wrist_out[lo:hi, s]) + lo
            absent = np.flatnonzero(wrist_out[lo:hi, s]) + lo
            assert len(known) > 0
            for coord in range(3):
                y[absent, s, coord] = np.rint(
                    np.interp(absent, known, pred[known, s, coord])
                )
    changed = metrics(y.reshape(-1, 6).tolist(), gt)
    bad = [
        [t["take"], side]
        for t in changed["takes"]
        for side, k in zip("LR", t["arms"])
        if not k["drift_ok"]
    ]
    return dict(
        inset_pixels=inset,
        timing_check_by_arm=shift,
        either_wrist_out_all_ten=int(entire.sum()),
        same_arm_wrist_and_elbow_out_all_ten=int(both.sum()),
        original_passes_in_out_group=int(correct[entire].sum()),
        position_credit_after_forfeit=int(no_credit.sum()),
        positions_needed=int(np.ceil(0.9 * len(ref))),
        local_pass_after_forfeit=int((4 * by_take >= 3 * blocks).sum()),
        local_min_after_forfeit=float(min(by_take / blocks)),
        interpolated_paired=changed["paired"],
        interpolated_counter_failures=bad,
        out_group_one_based=(np.flatnonzero(entire) + 1).tolist(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--answer", type=Path)
    args = parser.parse_args()
    if args.answer:
        p = read(args.answer)
    else:
        assets = ROOT / "environment/assets"
        p = solve(
            assets / "input.mp4", json.loads((assets / "recorder.json").read_text())
        )["path"]
    xy, gt = inspect_recording(args.source)
    print(
        json.dumps(
            dict(
                method="Model-defined nominal projection, not observed visibility. Center inside [inset, width-inset) and [inset, height-inset). Interpolation and forfeits are separate diagnostics. All blocks count in normal scoring.",
                answer_compact_sha256=hashlib.sha256(
                    json.dumps(dict(path=p), separators=(",", ":")).encode()
                ).hexdigest(),
                paired=metrics(p, gt)["paired"],
                diagnostics=[analyze(p, gt, xy, m) for m in (0, -0.5, 0.5, 1, 2)],
            ),
            indent=2,
        )
    )
