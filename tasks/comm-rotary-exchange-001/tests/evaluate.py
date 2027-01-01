"""Score the complete dial log. Only aligned switch and pulse counts are diagnostic."""

import json
import sys
from pathlib import Path


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate key")
    return d


def reject(_):
    raise ValueError("unexpected number")


def read(p):
    if p.is_symlink() or not p.is_file():
        raise ValueError("expected regular file")
    with p.open("rb") as f:
        data = f.read(4097)
    if len(data) > 4096:
        raise ValueError("too large")
    obj = json.loads(
        data.decode("utf8"),
        object_pairs_hook=unique,
        parse_int=reject,
        parse_float=reject,
        parse_constant=reject,
    )
    if type(obj) is not dict or set(obj) != {"strokes"}:
        raise ValueError("expected strokes")
    a = obj["strokes"]
    if type(a) is not list or len(a) != 4:
        raise ValueError("expected four returns")
    for s in a:
        if not (
            type(s) is str
            and 6 <= len(s) <= 60
            and len(s) % 6 == 0
            and s.isascii()
            and s.isdecimal()
        ):
            raise ValueError("invalid pulse log")
    if sum(map(len, a)) != 162:
        raise ValueError("wrong pulse count")
    return a


def grade(p, key):
    r = dict(
        reward=0,
        valid_format=False,
        continuous_score=0.0,
        correct_switches=0,
        correct_edges=0,
        correct_pulses=0,
        correct_returns=0,
    )
    try:
        ans = read(p)
    except (UnicodeDecodeError, ValueError, OSError, RecursionError, OverflowError):
        return dict(r, error="missing or malformed log")
    details = []
    for k, (s, t) in enumerate(zip(ans, key), 1):
        missed = [i + 1 for i, v in enumerate(t) if s[i : i + 1] != v]
        r["correct_switches"] += len(t) - len(missed)
        r["correct_edges"] += sum(s[i : i + 3] == t[i : i + 3] for i in range(0, len(t), 3))
        r["correct_pulses"] += sum(s[i : i + 6] == t[i : i + 6] for i in range(0, len(t), 6))
        r["correct_returns"] += int(s == t)
        details.append(
            dict(
                stroke=k,
                submitted_pulses=len(s) // 6,
                pulse_count_error=(len(s) - len(t)) // 6,
                wrong_or_missing_switches=missed,
            )
        )
    return dict(
        r,
        reward=int(ans == key),
        valid_format=True,
        continuous_score=r["correct_switches"] / 162,
        details=details,
    )


if __name__ == "__main__":
    pred, truth, reward, report = map(Path, sys.argv[1:])
    row = grade(pred, read(truth))
    report.write_text(json.dumps(row, indent=2) + "\n")
    reward.write_text(str(row["reward"]) + "\n")
