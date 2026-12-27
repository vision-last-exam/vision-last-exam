"""Score all three lines twice. The content match alone sets the reward."""

import json
import sys
import unicodedata
from pathlib import Path

KEYS = ("A", "B", "C")


def read(path):
    def lines(pairs):
        if len(pairs) != len(KEYS) or {key for key, _ in pairs} != set(KEYS):
            raise ValueError("expected exactly A, B and C")
        if not all(isinstance(value, str) for _, value in pairs):
            raise TypeError("each transcription must be a string")
        return dict(pairs)

    result = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=lines)
    if not isinstance(result, dict):
        raise TypeError("expected object")
    return result


def content(text):
    text = unicodedata.normalize("NFC", text)
    folded = unicodedata.normalize("NFC", text.casefold())
    return "".join(
        ch for ch in folded
        if not ch.isspace() and not unicodedata.category(ch).startswith("P")
    )


def score(prediction, reference):
    try:
        answer = read(prediction)
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        return {"valid": False, "reward": 0, "strict": 0, "lines": {}}
    lines = {}
    for key in KEYS:
        got, expected = answer[key], reference[key]
        lines[key] = {
            "content": int(content(got) == content(expected)),
            "strict": int(got == expected),
        }
    return {
        "valid": True,
        "reward": min(line["content"] for line in lines.values()),
        "strict": min(line["strict"] for line in lines.values()),
        "lines": lines,
    }


if __name__ == "__main__":
    submitted, reference, log = map(Path, sys.argv[1:])
    report = score(submitted, read(reference))
    log.mkdir(parents=True, exist_ok=True)
    (log / "report.json").write_text(json.dumps(report) + "\n", encoding="utf-8")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n", encoding="utf-8")
