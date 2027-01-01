"""Offline all-or-nothing verifier. Record counts are diagnostics only."""

import argparse
import json
import stat
from pathlib import Path


def check_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def reject_constant(value):
    raise ValueError("invalid numeric literal")


def parse(text):
    return json.loads(
        text, object_pairs_hook=check_keys, parse_constant=reject_constant
    )


def inspect_answer(path, truth):
    fields = sum(len(row) for row in truth.values())
    report = dict(
        reward=0,
        reason="missing or unreadable answer",
        records=len(truth),
        correct_records=0,
        fields=fields,
        correct_fields=0,
        incorrect_records=[],
    )
    try:
        mode = path.lstat().st_mode
        if not stat.S_ISREG(mode):
            return report
        # Neither task ever requires more than a few kilobytes of JSON.
        with path.open("rb") as f:
            b = f.read(4 * 1024 * 1024 + 1)
        if len(b) > 4 * 1024 * 1024:
            report["reason"] = "oversize input"
            return report
        pred = parse(b.decode("utf-8"))
    except OSError:
        return report
    except (ValueError, RecursionError, OverflowError):
        report["reason"] = "invalid UTF-8, malformed JSON or duplicate key"
        return report
    if type(pred) is not dict:
        report["reason"] = "expected JSON object"
        return report
    keys_match = pred.keys() == truth.keys()
    for key, target in truth.items():
        row = pred.get(key)
        complete = False
        if type(row) is list:
            hits = sum(type(x) is type(y) and x == y for x, y in zip(row, target))
            report["correct_fields"] += hits
            complete = len(row) == len(target) == hits
        if complete:
            report["correct_records"] += 1
        else:
            report["incorrect_records"].append(key)
    full = keys_match and not report["incorrect_records"]
    report["reward"] = int(full)
    report["reason"] = (
        "all records correct"
        if full
        else "wrong record keys"
        if not keys_match
        else "incorrect record(s) or field type"
    )
    return report


def main():
    ap = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        ap.add_argument("--" + name, type=Path, required=True)
    args = ap.parse_args()
    truth = parse(args.gt.read_text(encoding="utf-8"))
    if (
        type(truth) is not dict
        or not truth
        or any(type(row) is not list or not row for row in truth.values())
    ):
        raise ValueError("verifier truth must be a nonempty object of nonempty arrays")
    result = inspect_answer(args.pred, truth)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
