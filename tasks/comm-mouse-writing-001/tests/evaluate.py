"""Grade the three mouse-written transcriptions offline."""
import argparse
import json
from pathlib import Path
import re

ROUNDS = ("round1", "round2", "round3")
MAX_BYTES = 4096


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def normalize(text):
    if not isinstance(text, str):
        raise ValueError("Expected a string")
    words = " ".join(text.split())
    if not re.fullmatch(r"[a-zA-Z]+(?: [a-zA-Z]+)*", words):
        raise ValueError("Expected English words")
    return words.lower()


def read_answer(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("File too large")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(obj, dict) or set(obj) != set(ROUNDS):
        raise ValueError("Expected exactly three round keys")
    return {key: normalize(obj[key]) for key in ROUNDS}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    expected = read_answer(args.gt)
    report = {"valid_format": False, "total_rounds": len(ROUNDS), "reward": 0}
    try:
        actual = read_answer(args.pred)
    except (ValueError, OSError, RecursionError, OverflowError):
        report["error"] = "missing or invalid answer.json"
    else:
        report["valid_format"] = True
        report["exact_round_matches"] = sum(actual[k] == expected[k] for k in ROUNDS)
        report["reward"] = int(actual == expected)
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
