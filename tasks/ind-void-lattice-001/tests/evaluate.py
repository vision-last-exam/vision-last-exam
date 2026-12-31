#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def no_duplicate_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate key {k!r}")
        out[k] = v
    return out


def reject_constant(name):
    raise ValueError(f"non-finite number {name}")


def correct(pred, gt):
    if type(pred) is not dict or set(pred) != {"missing"}:
        return False
    sites = pred["missing"]
    if type(sites) is not list or len(sites) != len(gt["missing"]):
        return False
    if not all(type(site) is list and len(site) == 3 and
               all(type(c) is int and 0 <= c < 24 for c in site) for site in sites):
        return False
    return sorted(sites) == sorted(gt["missing"])

def main():
    parser = argparse.ArgumentParser()
    for field in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        pred = json.loads(args.pred.read_text(encoding="utf-8"),
                          object_pairs_hook=no_duplicate_keys, parse_constant=reject_constant)
        reward = int(correct(pred, gt))
    except (OSError, ValueError, RecursionError):
        reward = 0
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(str(reward) + "\n")
    args.report.write_text(json.dumps({"reward": reward, "passed": bool(reward)}) + "\n")


if __name__ == "__main__":
    main()
