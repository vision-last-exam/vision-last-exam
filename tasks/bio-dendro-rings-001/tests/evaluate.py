import json
import math
import pathlib
import sys


def _unique_object_pairs(pairs):
    seen = set()
    stripped_seen = set()
    out = {}
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string key")
        ks = k.strip()
        if k in seen or ks in stripped_seen:
            raise ValueError(f"Duplicate or whitespace-colliding key: {k!r}")
        seen.add(k)
        stripped_seen.add(ks)
        out[k] = v
    return out


def _reject_constant(val):
    raise ValueError(f"Invalid JSON constant: {val}")


def _check_finite(obj):
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError("Non-finite float")
    if isinstance(obj, list):
        for item in obj:
            _check_finite(item)
    elif isinstance(obj, dict):
        for v in obj.values():
            _check_finite(v)


def main():
    ans_path = pathlib.Path(sys.argv[1])
    log_dir = pathlib.Path(sys.argv[2])
    gt = json.loads(pathlib.Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    expected_keys = set(gt.keys())

    report = {"reward": 0, "status": "missing", "passed_discs": 0, "total": len(gt)}

    if ans_path.is_file() and not ans_path.is_symlink():
        report["status"] = "invalid"
        try:
            if ans_path.stat().st_size == 0 or ans_path.stat().st_size > 1048576:
                raise ValueError("Empty or oversized file")
            raw = ans_path.read_text(encoding="utf-8")
            pred = json.loads(
                raw,
                object_pairs_hook=_unique_object_pairs,
                parse_constant=_reject_constant,
            )
            _check_finite(pred)
            if not isinstance(pred, dict):
                raise ValueError("Root must be a JSON object")
            if set(pred.keys()) != expected_keys:
                raise ValueError("Key set mismatch")
            for k, v in pred.items():
                if isinstance(v, bool) or not isinstance(v, int):
                    raise ValueError(f"Value for {k} must be an integer")

            passed = sum(1 for k, g in gt.items() if abs(pred[k] - g) <= 1)
            ok = passed == len(gt)
            report.update(
                {
                    "reward": 1 if ok else 0,
                    "status": "accepted" if ok else "rejected",
                    "passed_discs": passed,
                }
            )
        except Exception as exc:
            report["error"] = str(exc)

    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (log_dir / "reward.txt").write_text(f"{report['reward']}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
