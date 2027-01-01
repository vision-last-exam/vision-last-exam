"""Deterministic, position-sensitive scoring for paper impressions."""
import argparse
import json
import re
import unicodedata
from pathlib import Path


VARIANTS = str.maketrans("記著陣來蕩盪", "记着阵来荡荡")
LIMIT = 16 * 1024


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def read_answer(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or invalid answer file")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("answer exceeds 16 KiB")
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(obj, dict) or set(obj) != {"A", "B", "C", "D"}:
        raise ValueError("expected exactly A, B, C and D")
    return obj


def normalize(key, value):
    if not isinstance(value, str):
        raise ValueError(f"{key} requires string entries")
    form = "NFKC"
    if key == "D":
        # Expand superscripts before compatibility normalization loses their position.
        value = value.replace("³", "^3")
        # Keep other indices in position. For example, ⁻ˣ must not become −x.
        if any(unicodedata.decomposition(c).startswith(("<super>", "<sub>")) for c in value):
            form = "NFC"
    s = unicodedata.normalize(form, value)
    if key in ("A", "B"):
        s = "".join(c for c in s if not c.isspace()
                    and not unicodedata.category(c).startswith("P"))
        s = s.translate(VARIANTS).lower()
    elif key == "C":
        if not s.isascii() or not s.isdecimal():
            raise ValueError("C requires digit strings")
    else:
        s = "".join(s.split()).replace("−", "-").replace("**", "^")
        s = re.sub(r"\^(?:\{([0-9]+)\}|\(([0-9]+)\))", r"^\1\2", s)
        s = re.sub(r"([a-zA-Z]{2,})\(([a-zA-Z])\)", r"\1\2", s)
    if not s:
        raise ValueError(f"{key} contains an empty entry")
    return s


def normalized_rows(key, rows):
    if not isinstance(rows, list):
        raise ValueError(f"{key} must be an array")
    if key == "B":
        if any(not isinstance(pair, list) or len(pair) != 2 for pair in rows):
            raise ValueError("each B entry must be a pair")
        return [tuple(normalize(key, word) for word in pair) for pair in rows]
    return [normalize(key, row) for row in rows]


def grade(gt, pred_path):
    report = {"reward": 0, "continuous_score": 0.0, "groups": {}}
    expected = {key: normalized_rows(key, rows) for key, rows in gt.items()}
    try:
        pred = read_answer(pred_path)
        submitted = {key: normalized_rows(key, pred[key]) for key in expected}
    except (OSError, ValueError, RecursionError) as exc:
        report["error"] = str(exc)[:160]
        return report

    hits = total = 0
    for key, truth in expected.items():
        rows = submitted[key]
        checks = [a == b for a, b in zip(rows, truth)]
        count = max(len(rows), len(truth))
        checks.extend([False] * (count - len(checks)))
        hits += sum(checks)
        total += count
        report["groups"][key] = {
            "expected_count": len(truth), "submitted_count": len(rows),
            "position_matches": checks, "exact": rows == truth,
        }
    report.update(matched=hits, total=total, continuous_score=hits / total,
                  reward=int(submitted == expected))
    return report


def main():
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    report = grade(gt, args.pred)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
