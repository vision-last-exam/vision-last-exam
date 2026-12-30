#!/usr/bin/env python3
"""Deterministic verifier for geo-forest-datetime-001."""
import argparse
import json
import re
from pathlib import Path


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key.strip() in out:
            raise ValueError(f"duplicate key: {key.strip()}")
        out[key.strip()] = value
    return out


def minutes(raw):
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", raw) if isinstance(raw, str) else None
    if not m or int(m[1]) > 23 or int(m[2]) > 59:
        return None
    return int(m[1]) * 60 + int(m[2])


def main() -> int:
    ap = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        ap.add_argument(f"--{name}", required=True, type=Path)
    a = ap.parse_args()
    gt = json.loads(a.gt.read_text(encoding="utf-8"))
    report = {"task": "vle/geo-forest-datetime-001", "checks": {}, "reward": 0, "error": None}
    try:
        p = json.loads(a.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if not isinstance(p, dict):
            raise ValueError("answer must be a JSON object")
        extra = set(p) - {"month", "solar_time"}
        if extra:
            raise ValueError(f"unexpected keys: {sorted(extra)}")
        t = minutes(p.get("solar_time"))
        terr = None if t is None else (t - minutes(gt["solar_time"]) + 720) % 1440 - 720
        report["checks"] = {
            "month": type(p.get("month")) is int and p["month"] == gt["month"],
            "solar_time": terr is not None and abs(terr) <= gt["time_tolerance_min"],
        }
        report["errors"] = {"solar_time_min": terr}
        report["reward"] = int(all(report["checks"].values()))
    except (OSError, ValueError, RecursionError) as e:
        report["error"] = f"cannot read answer: {e}"
    a.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    a.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
