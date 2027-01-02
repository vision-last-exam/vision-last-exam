"""Offline, deterministic, binary VLE verifier: chick-embryo cohort sexing (5 A/B cohort answers)."""
import argparse
import json
import stat
from pathlib import Path

PAIRS = [f"pair_{i}" for i in range(1, 6)]
LETTERS = {"A", "B"}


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
    if not data.strip():
        raise ValueError("empty answer")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_constant=invalid_number)


def score(pred, gt):
    if type(pred) is not dict or set(pred) != {"female_cohort"}:
        raise ValueError("expected exactly ['female_cohort']")
    fc = pred["female_cohort"]
    if type(fc) is not dict or set(fc) != set(PAIRS):
        raise ValueError("female_cohort must have exactly pair_1..pair_5")
    per = {}
    for k in PAIRS:
        v = fc[k]
        if type(v) is not str or v not in LETTERS:
            raise ValueError(f"female_cohort.{k} must be the exact string 'A' or 'B'")
        per[k] = {"pred": v, "pass": v == gt["female_cohort"][k]}
    npass = sum(1 for v in per.values() if v["pass"])
    return {"reward": int(npass == len(PAIRS)), "continuous_score": npass / len(PAIRS),
            "pairs_passed": npass, "per_pair": per}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        gt = json.loads(args.gt.read_text(encoding="utf-8"))
        report = score(parse(args.pred), gt)
    except Exception as exc:  # any malformed input -> reward 0, never crash
        report = {"reward": 0, "continuous_score": 0.0, "pairs_passed": 0, "error": str(exc)[:180]}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
