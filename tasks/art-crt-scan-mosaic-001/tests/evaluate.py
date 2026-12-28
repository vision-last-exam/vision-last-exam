#!/usr/bin/env python3
"""Strict deterministic verifier for art-crt-scan-mosaic-001."""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/art-crt-scan-mosaic-001"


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
            raise ValueError("count must equal the exact number of exposures")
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
        pts_sorted = sorted(pts, key=lambda p: p[0])
        # One-to-one sorted assignment; GT centers are well separated (> 200 px).
        maxd = 0.0
        for i, (p, q) in enumerate(zip(pts_sorted, gt_centers)):
            d = math.hypot(p[0] - q[0], p[1] - q[1])
            if d > tol:
                raise ValueError(f"center {i+1} is {d:.1f}px from expected exposure center")
            maxd = max(maxd, d)
        # Reject duplicate predictions (two entries within small distance).
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                if math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) < 5.0:
                    raise ValueError("duplicate predicted centers")
        report["valid_format"] = True
        report["matched"] = gt["count"]
        report["max_distance_px"] = round(maxd, 2)
        reward = 1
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
