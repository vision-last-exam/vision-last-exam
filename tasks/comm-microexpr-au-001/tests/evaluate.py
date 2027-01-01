"""Strict offline scorer. Only aggregate diagnostic counts leave the verifier."""

import json
import os
import re
import stat
import sys
from pathlib import Path


def unique(entries):
    out = {}
    for k, v in entries:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def invalid(token):
    raise ValueError("unexpected numeric token")


def read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("expected regular file")
        raw = f.read(16385)
    if len(raw) > 16384:
        raise ValueError("answer too large")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_float=invalid,
        parse_int=invalid,
        parse_constant=invalid,
    )


def score(pred, gt):
    if type(pred) is not dict or set(pred) != set(gt):
        raise ValueError("expected exactly F, G and H")
    hits = 0
    for clip, codes in pred.items():
        if type(codes) is not list or not codes:
            raise ValueError("expected a nonempty array")
        if not all(type(x) is str and re.fullmatch(r"AU[1-9][0-9]*", x) for x in codes):
            raise ValueError("invalid action unit")
        if len(set(codes)) != len(codes):
            raise ValueError("duplicate action unit")
        hits += set(codes) == set(gt[clip])
    return {"reward": int(hits == len(gt)), "correct": hits, "total": len(gt)}


def main():
    gt = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))
    report = {"reward": 0, "status": "invalid or missing answer"}
    try:
        report = score(read(Path(sys.argv[1]) / "answer.json"), gt)
    except (OSError, ValueError, OverflowError, RecursionError, TypeError):
        pass
    d = Path(sys.argv[2])
    d.mkdir(exist_ok=True, parents=True)
    (d / "reward.txt").write_text(str(report["reward"]) + "\n")
    (d / "report.json").write_text(json.dumps(report) + "\n")


if __name__ == "__main__":
    main()
