"""Offline all-or-nothing grader. Only a bounded regular UTF-8 file is an answer."""
import argparse
import json
import os
from pathlib import Path
import stat

MAX_BYTES = 65536


def reject(_):
    raise ValueError("invalid number")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def read_answer(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("invalid file type")
        data = f.read(MAX_BYTES+1)
    if len(data) > MAX_BYTES:
        raise ValueError("answer too large")
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique,
                      parse_float=reject, parse_constant=reject)


def matches(got, expected):
    # Bound recursion by the trusted target shape. In particular, True != 1.
    if type(got) is not type(expected):
        return False
    if type(expected) is list:
        return len(got) == len(expected) and all(matches(v, e) for v, e in zip(got, expected))
    return got == expected


def evaluate(pred, gt):
    if type(pred) is not dict or pred.keys() != gt.keys():
        return {"reward": 0, "error": "invalid top-level schema"}
    rows = pred["panels"]
    if type(rows) is not list or len(rows) != 12:
        return {"reward": 0, "error": "expected 12 panel rows"}
    complete = takes = active = mutes = routes = delays = 0
    for row, target in zip(rows, gt["panels"]):
        if type(row) is not list or len(row) != 5:
            continue
        complete += matches(row, target)
        delays += matches(row[0], target[0])
        for entry, ref in zip(row[1:], target[1:]):
            ok = matches(entry, ref)
            takes += ok
            if ref[0]:
                active += ok
                routes += bool(type(entry) is list and len(entry) == 2 and matches(entry[0], ref[0]))
            else:
                mutes += ok
    return dict(reward=int(complete == 12), complete_panels=complete, exact_takes=takes,
                correct_delays=delays, correct_mutes=mutes, correct_destinations=routes, exact_live_takes=active)


def main():
    parser = argparse.ArgumentParser()
    for key in ('gt', 'pred', 'reward', 'report'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding='utf-8'))
    try:
        report = evaluate(read_answer(args.pred), gt)
    except (OSError, ValueError, OverflowError, RecursionError, TypeError, MemoryError):
        report = {"reward": 0, "error": "missing or invalid answer"}
    args.report.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    args.reward.write_text(str(report["reward"])+'\n', encoding='ascii')


if __name__ == '__main__':
    main()
