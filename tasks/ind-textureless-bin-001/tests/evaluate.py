#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path

VALID_PARTS = {f"part_{i:02d}" for i in range(1, 31)}

def reject_bad_keys(pairs):
    out = {}
    seen = set()
    for k, v in pairs:
        if k != k.strip():
            raise ValueError(f"Whitespace-padded key: {k!r}")
        if k in out or k.strip() in seen:
            raise ValueError(f"Duplicate key: {k!r}")
        seen.add(k.strip())
        out[k] = v
    return out

def reject_const(tok):
    raise ValueError(f"Non-finite constant: {tok!r}")

def write_out(rp, rep, reward, report):
    rp.parent.mkdir(parents=True, exist_ok=True)
    rep.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(f"{reward}\n", encoding="utf-8")
    rep.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_bins = json.loads(args.gt.read_text(encoding="utf-8"))["bins"]
    expected_bins = set(gt_bins.keys())
    err = None
    per_bin = {}
    exact_bins = 0
    total_abs_err = 0

    try:
        if not args.pred.is_file():
            raise FileNotFoundError(f"Prediction file not found: {args.pred}")
        raw = args.pred.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("Empty prediction file")
        pred = json.loads(raw, object_pairs_hook=reject_bad_keys, parse_constant=reject_const)
        if type(pred) is not dict or set(pred.keys()) != {"bins"}:
            raise ValueError("Top-level JSON must have exact key {'bins'}")
        pbins = pred["bins"]
        if type(pbins) is not dict or set(pbins.keys()) != expected_bins:
            raise ValueError(f"'bins' must have exact keys {sorted(expected_bins)}")
        for bid in sorted(expected_bins):
            entry = pbins[bid]
            if type(entry) is not dict:
                raise ValueError(f"bins.{bid} must be an object")
            parsed = {}
            for pid, cnt in entry.items():
                if pid not in VALID_PARTS:
                    raise ValueError(f"Invalid part_id {pid!r} in {bid}")
                if type(cnt) is not int or cnt < 1:
                    raise ValueError(f"Count for {bid}.{pid} must be a positive integer >= 1")
                parsed[pid] = cnt
            gt_map = gt_bins[bid]
            ok = (parsed == gt_map)
            keys_all = set(parsed) | set(gt_map)
            l1 = sum(abs(parsed.get(k, 0) - gt_map.get(k, 0)) for k in keys_all)
            total_abs_err += l1
            if ok:
                exact_bins += 1
            per_bin[bid] = {"exact_match": ok, "l1_count_error": l1, "pred_total": sum(parsed.values()), "gt_total": sum(gt_map.values())}
    except Exception as exc:
        err = str(exc)

    all_pass = (err is None) and (exact_bins == len(expected_bins))
    reward = 1 if all_pass else 0
    report = {
        "reward": reward,
        "error": err,
        "summary": {
            "exact_bins": exact_bins,
            "total_bins": len(expected_bins),
            "total_l1_count_error": total_abs_err,
            "all_passed": all_pass,
        },
        "bins": per_bin,
    }
    write_out(args.reward, args.report, reward, report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
