"""Offline, all-or-nothing grading for two reflected-light recordings."""
import argparse
from decimal import Decimal, DecimalException
import json
from pathlib import Path
import stat
import unicodedata


QUESTIONS = ("q1", "q2")
PUNCTUATION = """:.,-–—'‘’"“”《》"""


def normalize(title):
    text = unicodedata.normalize("NFKC", title).casefold()
    return "".join(c for c in text if not c.isspace() and c not in PUNCTUATION)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def read_prediction(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("answer must be a regular file")
    with path.open("rb") as handle:
        data = handle.read(8193)
    if len(data) > 8192:
        raise ValueError("answer exceeds 8 KiB")
    result = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique,
                        parse_float=Decimal, parse_int=Decimal, parse_constant=Decimal)
    if not isinstance(result, dict) or set(result) != set(QUESTIONS):
        raise ValueError("expected q1 and q2 only")
    return result


def check(item, reference, tolerance):
    if not isinstance(item, dict) or set(item) != {"title", "start_s"}:
        return {"title": False, "start_s": False, "error": "invalid question schema"}
    title = item["title"]
    accepted = {normalize(s) for s in [reference["title"], *reference["aliases"]]}
    title_ok = isinstance(title, str) and 1 <= len(title) <= 256 and normalize(title) in accepted
    t = item["start_s"]
    target = reference["start_s"]
    # Compare inclusive bounds before subtraction to avoid rounding into tolerance.
    valid = isinstance(t, Decimal) and t.is_finite() and t >= 0
    time_ok = valid and target - tolerance <= t <= target + tolerance
    return {"title": title_ok, "start_s": time_ok}


def grade(pred_path, gt):
    try:
        prediction = read_prediction(pred_path)
        checks = {q: check(prediction[q], gt[q], gt["tolerance_s"]) for q in QUESTIONS}
    except (OSError, ValueError, RecursionError, DecimalException) as exc:
        return {"reward": 0, "error": type(exc).__name__}
    passed = sum(row["title"] and row["start_s"] for row in checks.values())
    return {"reward": int(passed == len(QUESTIONS)), "checks": checks,
            "questions_correct": passed}


def main():
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + key, required=True, type=Path)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"), parse_float=Decimal,
                    parse_int=Decimal, object_pairs_hook=unique)
    report = grade(args.pred, gt)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
