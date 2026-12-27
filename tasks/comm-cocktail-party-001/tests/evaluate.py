"""Exact, case-insensitive transcription over ten clips and four panels per clip."""
import argparse
import json
import os
from pathlib import Path
import stat
import unicodedata

PANELS = ("TL", "TR", "BL", "BR")
CLIPS = tuple(f"clip{i:02d}" for i in range(1, 11))
MAX_BYTES = 16384


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def reject_constant(_):
    raise ValueError("non-finite number")


def read_submission(path):
    # Do not follow links or block on special files, even for a missing prediction.
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("expected a regular file")
        data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("oversized answer")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                     parse_constant=reject_constant)
    if not isinstance(obj, dict) or set(obj) != set(CLIPS):
        raise ValueError("incorrect clips")
    result = {}
    for clip in CLIPS:
        row = obj[clip]
        if not isinstance(row, dict) or set(row) != set(PANELS):
            raise ValueError("incorrect panels")
        text = {}
        for key in PANELS:
            value = row[key]
            if not isinstance(value, str):
                raise ValueError("expected string")
            words = "".join(" " if unicodedata.category(c).startswith("P") else c
                            for c in value).split()
            if len(words) != 6 or not all(w.isascii() and w.isalpha() for w in words):
                raise ValueError("expected six English words")
            text[key] = tuple(w.lower() for w in words)
        if len(set(text.values())) != len(PANELS):
            raise ValueError("repeated instruction within clip")
        result[clip] = text
    return result


def evaluate(pred, gt):
    truth = read_submission(gt)
    try:
        received = read_submission(pred)
    except (OSError, ValueError, RecursionError):
        return {"reward": 0, "continuous_score": 0.0, "valid": False}
    by_clip = {}
    for clip in CLIPS:
        counts = {p: sum(a == b for a, b in zip(received[clip][p], truth[clip][p])) for p in PANELS}
        by_clip[clip] = counts
    counts = [n for row in by_clip.values() for n in row.values()]
    correct_panels = counts.count(6)
    return {"reward": int(received == truth), "valid": True,
            "continuous_score": correct_panels / (len(CLIPS) * len(PANELS)),
            "correct_words": sum(counts), "correct_panels": correct_panels,
            "correct_clips": sum(received[c] == truth[c] for c in CLIPS),
            "words_by_panel": by_clip}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("pred", "gt", "reward", "report"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.pred, args.gt)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))
