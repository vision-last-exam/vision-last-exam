"""Exact, all-or-nothing grading for the five paper-ball rounds."""
import argparse
import json
from pathlib import Path

LABELS = ("left", "center", "right")
MAX_BYTES = 4096


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def read_rounds(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("file too large")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(obj, dict) or obj.keys() != {"rounds"}:
        raise ValueError("expected only the rounds key")
    rounds = obj["rounds"]
    if not isinstance(rounds, list) or len(rounds) != 5 or any(v not in LABELS for v in rounds):
        raise ValueError("expected five position labels")
    return rounds


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    expected = read_rounds(args.gt)
    report = {"total_rounds": len(expected), "valid_format": False, "reward": 0}
    try:
        predicted = read_rounds(args.pred)
    except (OSError, ValueError, RecursionError, OverflowError):
        report["error"] = "missing or invalid answer.json"
    else:
        report["valid_format"] = True
        report["exact_round_matches"] = sum(p == g for p, g in zip(predicted, expected))
        report["reward"] = int(predicted == expected)

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
