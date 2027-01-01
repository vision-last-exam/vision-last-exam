"""Check a one-to-one turn-interval assignment and the directed URF corner."""

import json
from pathlib import Path
import sys


def object_once(pairs):
    if len(pairs) != 1 or pairs[0][0] != "states":
        raise ValueError("expected a single states key")
    return dict(pairs)


def oriented_corner(colors):
    # U/R/F are the positive directions of the three color axes.
    # D/L/B are their negatives. A physical rotation preserves handedness.
    if any(k < 1 or k > 6 for k in colors):
        raise ValueError("invalid sticker")
    axes = [(k - 1) % 3 for k in colors]
    if len(set(axes)) != 3:
        raise ValueError("two stickers from the same axis")
    inversions = sum(x > y for i, x in enumerate(axes) for y in axes[i + 1 :])
    if (inversions + sum(k > 3 for k in colors)) % 2:
        raise ValueError("reflected corner")
    return tuple(colors)


def intervals(data):
    if type(data) is not dict or set(data) != {"states"}:
        raise ValueError("bad root")
    rows = data["states"]
    if type(rows) is not list or len(rows) != 28:
        raise ValueError("expected 28 clips")
    assignment = {}
    for clip, row in enumerate(rows, 1):
        if (
            type(row) is not list
            or len(row) != 5
            or any(type(v) is not int for v in row)
        ):
            raise ValueError("bad row")
        log, interval, *colors = row
        if not 1 <= log <= 14 or abs(interval) not in (1, 2):
            raise ValueError("invalid log interval")
        slot = log, abs(interval)
        if slot in assignment:
            raise ValueError("duplicate log interval")
        # Preserve both clip identity and direction when inverting the map.
        assignment[slot] = (clip if interval > 0 else -clip, oriented_corner(colors))
    return assignment


def main():
    path, logs = map(Path, sys.argv[1:])
    truth = intervals(json.loads(Path(__file__).with_name("gt.json").read_bytes()))
    try:
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=object_once)
        reward = int(intervals(data) == truth)
    except (OSError, ValueError, RecursionError):
        reward = 0
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n")
    (logs / "reward.txt").write_text(str(reward) + "\n")


if __name__ == "__main__":
    main()
