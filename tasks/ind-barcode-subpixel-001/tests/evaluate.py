#!/usr/bin/env python3
"""Compare twelve EAN-13 codes digit by digit with the codes printed on the labels."""
import argparse
import json
import math
import stat
from pathlib import Path


def distinct(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def bad_constant(token):
    raise ValueError("numbers must be finite")


def load(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError("expected a regular JSON file up to 64 KiB")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct,
                      parse_constant=bad_constant)


def table(obj, field, keys):
    if not isinstance(obj, dict) or set(obj) != {field}:
        raise ValueError("expected only the key " + field)
    rows = obj[field]
    if not isinstance(rows, dict) or set(rows) != set(keys):
        raise ValueError(field + " must have exactly the listed keys")
    return rows


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x) or abs(x) > 1000:
        raise ValueError("expected a finite number")
    return float(x)


def check(value, truth, gt):
    if not isinstance(value, str) or len(value) != 13 or any(c not in "0123456789" for c in value):
        raise ValueError("each code must be a string of 13 digits")
    return {"digits_correct": sum(a == b for a, b in zip(value, truth)), "passed": value == truth}


def judge(path, gt):
    report = {"task": "vle/ind-barcode-subpixel-001", "valid_format": False, "reward": 0, "passed": False,
              "correct": 0, "total": len(gt["codes"]), "per_item": {}, "error": None}
    try:
        rows = table(load(path), "codes", gt["codes"])
        items = {key: check(rows[key], truth, gt) for key, truth in gt["codes"].items()}
    except (OSError, ValueError, RecursionError, OverflowError) as error:
        report["error"] = str(error).encode("ascii", "backslashreplace").decode()[:200]
        return report
    report["valid_format"] = True
    report["per_item"] = items
    report["correct"] = sum(item["passed"] for item in items.values())
    report["passed"] = report["correct"] == report["total"]
    report["reward"] = int(report["passed"])
    return report


def main():
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    result = judge(args.pred, gt)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("reward", "valid_format", "correct", "total", "error")}))


if __name__ == "__main__":
    main()
