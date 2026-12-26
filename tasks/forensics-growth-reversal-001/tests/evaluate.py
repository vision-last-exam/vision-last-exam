"""Offline, binary VLE verifier. No free-form code execution or remote calls."""
import argparse
import json
import stat
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_number(_):
    raise ValueError("non-finite number")


def parse(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError("answer exceeds 8 KiB")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_constant=invalid_number)


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"expected exactly {sorted(keys)}")


def integer(x, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("expected an integer in the permitted range")


def require_array(xs, n):
    if not isinstance(xs, list) or len(xs) != n:
        raise ValueError(f"expected an array of length {n}")


def score(pred, gt):
    require_keys(pred, {"bounds"})
    vals, target = pred["bounds"], gt["bounds"]
    require_array(vals, len(target))
    for v in vals:
        integer(v, 1, 250)
    if any(a >= b for a, b in zip(vals, vals[1:])):
        raise ValueError("frame numbers must be strictly increasing")
    errors = [abs(a - b) for a, b in zip(vals, target)]
    good = sum(x <= 1 for x in errors)
    return {"reward": int(good == len(errors)), "continuous_score": good / len(errors),
            "absolute_errors": errors, "within_tolerance": good, "total": len(errors)}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        report = score(parse(args.pred), gt)
    except (OSError, ValueError, RecursionError) as exc:
        report = {"reward": 0, "continuous_score": 0.0, "error": str(exc)[:150]}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
