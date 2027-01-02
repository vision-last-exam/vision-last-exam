"""Offline binary verifier for two handwritten phrases."""

import json
import os
from pathlib import Path
import stat
import sys
import unicodedata


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def reject(token):
    raise ValueError("invalid numeric input")


def read_answer(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected regular file")
        data = stream.read(16385)
    if len(data) > 16384:
        raise ValueError("file too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject, parse_constant=reject)


def normalize(label):
    if type(label) is not str:
        raise ValueError("expected a transcription")
    return "".join(c for c in label.casefold()
                   if not c.isspace() and not unicodedata.category(c).startswith("P"))


def score(answer, reference):
    if type(answer) is not dict or answer.keys() != reference.keys():
        raise ValueError("expected exactly one label per image")
    correct = {key: normalize(answer[key]) == normalize(value)
               for key, value in reference.items()}
    return {"reward": int(all(correct.values())), "correct": correct,
            "hits": sum(correct.values()), "total": len(correct)}


def main(workspace, logs):
    reference = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))
    try:
        report = score(read_answer(workspace / "answer.json"), reference)
    except (OSError, ValueError, RecursionError, OverflowError):
        report = {"reward": 0, "status": "invalid or missing answer"}
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "report.json").write_text(json.dumps(report) + "\n")
    (logs / "reward.txt").write_text(str(report["reward"]) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
