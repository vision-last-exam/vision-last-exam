"""Compare every reported integer, field and sequence with the original records."""

import argparse
import json
import os
from pathlib import Path
import stat

MAX_BYTES = 65536


def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key != key.strip() or key in obj:
            raise ValueError("invalid or duplicate key")
        obj[key] = value
    return obj


def reject_number(token):
    raise ValueError("integer required")


def load_answer(path):
    # Non-blocking open also handles FIFOs without hanging the verifier.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("regular file required")
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    return json.loads(
        data.decode("utf-8"),
        object_pairs_hook=strict_object,
        parse_constant=reject_number,
        parse_float=reject_number,
    )


def matches(pred, gold):
    if type(pred) is not type(gold):
        return False
    if type(gold) is dict:
        return pred.keys() == gold.keys() and all(
            matches(pred[k], gold[k]) for k in gold
        )
    if type(gold) is list:
        return len(pred) == len(gold) and all(matches(x, y) for x, y in zip(pred, gold))
    return type(gold) is int and pred == gold


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()

    gold = json.loads(
        args.gt.read_text(encoding="utf-8"), object_pairs_hook=strict_object
    )
    try:
        passed = matches(load_answer(args.pred), gold)
        reason = "exact" if passed else "wrong schema or values"
    except (OSError, ValueError, RecursionError, OverflowError):
        passed, reason = False, "missing or invalid answer"

    report = {"reward": int(passed), "passed": passed, "reason": reason}
    args.report.write_text(json.dumps(report) + "\n", encoding="utf-8")
    args.reward.write_text(str(int(passed)) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
