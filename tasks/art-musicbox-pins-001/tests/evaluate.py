#!/usr/bin/env python3
"""Strict deterministic verifier for art-musicbox-pins-001."""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/art-musicbox-pins-001"


def unique_object_fields(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON object key: {k!r}")
        out[k] = v
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def write_outputs(rp: Path, rep: Path, reward: int, report: dict):
    rp.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    rep.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_centers = [tuple(map(float, p)) for p in gt["centers"]]
    tol = float(gt["tolerance_px"])
    report = {"task": TASK, "valid_format": False, "matched": 0, "reward": 0.0, "error": None}
    reward = 0
    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = "prediction file missing"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    try:
        raw = args.pred.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("empty prediction")
        pred = json.loads(raw, object_pairs_hook=unique_object_fields, parse_constant=reject_constant)
        if not isinstance(pred, dict) or set(pred.keys()) != {"count", "centers"}:
            raise ValueError("top-level keys must be exactly count and centers")
        count = pred["count"]
        if isinstance(count, bool) or not isinstance(count, int) or count != gt["count"]:
            raise ValueError("count must equal the exact number of cabochons")
        centers = pred["centers"]
        if not isinstance(centers, list) or len(centers) != gt["count"]:
            raise ValueError("centers must be a list with length equal to count")
        pts = []
        for p in centers:
            if not isinstance(p, list) or len(p) != 2:
                raise ValueError("each center must be [x, y]")
            x, y = p
            if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                raise ValueError("center coordinates must be finite numbers")
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError("center coordinates must be finite")
            pts.append((float(x), float(y)))
        # Brute-force one-to-one assignment: 7! = 5040 is tiny, avoids scipy dependency.
        from itertools import permutations
        best = None
        for perm in permutations(range(len(gt_centers))):
            ok = True
            maxd = 0.0
            for i, j in enumerate(perm):
                dx = pts[i][0] - gt_centers[j][0]
                dy = pts[i][1] - gt_centers[j][1]
                d = math.hypot(dx, dy)
                if d > tol:
                    ok = False
                    break
                if d > maxd:
                    maxd = d
            if ok:
                best = maxd
                break
        report["valid_format"] = True
        if best is not None:
            reward = 1
            report["matched"] = gt["count"]
        else:
            report["error"] = "predicted centers do not match GT one-to-one within tolerance"
    except Exception as exc:
        report["error"] = str(exc)[:240]
    report["reward"] = float(reward)
    write_outputs(args.reward, args.report, reward, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)
