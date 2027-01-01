"""Strict, offline verifier for the locker combination."""
import json
import os
import stat
import sys
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def reject_constant(token):
    raise ValueError("Invalid JSON number")


def evaluate(path):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(path, flags)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Regular file required")
            raw = os.read(fd, 4097)
        finally:
            os.close(fd)
        if len(raw) > 4096:
            raise ValueError("Answer too long")
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                         parse_constant=reject_constant)
        if type(obj) is not dict or set(obj) != {"code"}:
            raise ValueError("Wrong keys")
        code = obj["code"]
        if type(code) is not str or len(code) != 8 or set(code) - set("0123456"):
            raise ValueError("Wrong combination format")
        return {"reward": int(obj == gt),
                "correct_digits": sum(a == b for a, b in zip(code, gt["code"]))}
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        return {"reward": 0, "reason": "Invalid or missing answer"}


if __name__ == "__main__":
    result = evaluate(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(result) + "\n")
    Path(sys.argv[3]).write_text(str(result["reward"]) + "\n")
    print(json.dumps(result))
