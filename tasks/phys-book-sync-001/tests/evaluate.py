"""Offline exact-match grader for the single synchronized pair."""

import json
from pathlib import Path
import re
import stat
import sys


def parse(pairs):
    if len(pairs) != 1 or pairs[0][0] != "match":
        raise ValueError("expected exactly one match key")
    value = pairs[0][1]
    if not isinstance(value, str) or not re.fullmatch(r"A[123]\+B[123]", value):
        raise ValueError("invalid pair")
    return {"match": value}


def evaluate(path):
    expected = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("expected regular file")
        with path.open("rb") as stream:
            data = stream.read(4097)
        if len(data) > 4096:
            raise ValueError("answer too large")
        answer = json.loads(data.decode("utf-8-sig"), object_pairs_hook=parse)
        if not isinstance(answer, dict):
            raise ValueError("expected object")
    except (OSError, ValueError, RecursionError):
        return {"valid_format": False, "reward": 0}
    return {"valid_format": True, "reward": int(answer == expected)}


if __name__ == "__main__":
    report = evaluate(Path(sys.argv[1]))
    log = Path(sys.argv[2])
    (log / "report.json").write_text(json.dumps(report) + "\n")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
