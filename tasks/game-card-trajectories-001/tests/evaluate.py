"""Offline exact grader. Invalid submissions receive zero."""

import json
import os
from pathlib import Path
import stat
import sys

import re

CARD = re.compile(r"(?:10|[2-9AJQK])[CDHS]")
LIMIT = 65536


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate key")
        result[k] = v
    return result


def invalid(token):
    raise ValueError("expected integers only")


def load(path, truth):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("not a regular file")
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("oversize")
    obj = json.loads(
        data.decode("utf-8"),
        object_pairs_hook=unique,
        parse_float=invalid,
        parse_constant=invalid,
    )
    if type(obj) is not dict or obj.keys() != truth.keys():
        raise ValueError("take keys")
    for k, entry in obj.items():
        if type(entry) is not dict or set(entry) != {"cards", "order"}:
            raise ValueError("fields")
        row = entry["cards"]
        path = entry["order"]
        n = len(truth[k]["order"])
        if (
            type(path) is not list
            or len(path) != n
            or not all(type(x) is int for x in path)
            or sorted(map(abs, path)) != list(range(1, n + 1))
        ):
            raise ValueError("signed permutation")
        if type(row) is not list or len(row) != 4:
            raise ValueError("take length")
        if (
            not all(type(x) is str and CARD.fullmatch(x) for x in row)
            or len(set(row)) != 4
        ):
            raise ValueError("cards")
    return obj


def evaluate(pred, truth):
    try:
        obj = load(pred, truth)
    except (ValueError, OSError, OverflowError, RecursionError) as e:
        return dict(
            valid_format=False,
            reason=type(e).__name__,
            correct_cards=0,
            correct_order=0,
            order_accuracy=0.0,
            correct_takes=0,
            card_accuracy=0.0,
            items={},
            reward=0,
        )
    items = {}
    for key, target in truth.items():
        goal = target["cards"]
        row = obj[key]["cards"]
        chrono = target["order"]
        path = obj[key]["order"]
        indices = {abs(x): i for i, x in enumerate(chrono)}
        errors = [abs(i - indices[abs(x)]) for i, x in enumerate(path)]
        order_hits = [a == b for a, b in zip(chrono, path)]
        boundaries = set(zip([0] + chrono, chrono + [0]))
        hits = [x == y for x, y in zip(row, goal)]
        distances = [
            abs(goal.index(x) - k) if x in goal else None for k, x in enumerate(row)
        ]
        items[key] = dict(
            position_matches=hits,
            correct_order=sum(order_hits),
            signed_matches=order_hits,
            absolute_rank_error=errors,
            mean_rank_error=sum(errors) / len(errors),
            correct_directions=sum(x in chrono for x in path),
            correct_directed_joins=sum(
                pair in boundaries for pair in zip([0] + path, path + [0])
            ),
            complete=obj[key] == target,
            correct_cards=sum(hits),
            correct_set=set(row) == set(goal),
            absolute_slot_error=distances,
        )
    n = sum(item["correct_cards"] for item in items.values())
    count = sum(item["correct_order"] for item in items.values())
    return dict(
        valid_format=True,
        correct_order=count,
        order_accuracy=count / 152,
        items=items,
        correct_cards=n,
        correct_takes=sum(item["complete"] for item in items.values()),
        card_accuracy=n / 32,
        reward=int(obj == truth),
    )


if __name__ == "__main__":
    pred, gt, reward, report = map(Path, sys.argv[1:])
    result = evaluate(pred, json.loads(gt.read_text()))
    reward.write_text(str(result["reward"]) + "\n")
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
