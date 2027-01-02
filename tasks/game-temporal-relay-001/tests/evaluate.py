"""Strict all-or-nothing score. No trajectory or input media is read here."""
import sys, json, stat
from pathlib import Path


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError
    return dict(pairs)


def vec(a, n, l, r):
    return (
        type(a) is list
        and len(a) == n
        and all(type(i) is int and l <= i <= r for i in a)
    )


def parse(p):
    if not stat.S_ISREG(p.lstat().st_mode):
        raise ValueError
    with p.open("rb") as f:
        data = f.read(8193)
    if len(data) > 8192:
        raise ValueError
    o = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if type(o) is not dict or set(o) != {"counts", "pair", "missing"}:
        raise ValueError
    if (
        not vec(o["counts"], 44, 1, 44)
        or not vec(o["pair"], 2, 1, 104)
        or o["pair"][0] >= o["pair"][1]
    ):
        raise ValueError
    z = o["missing"]
    if (
        type(z) is not list
        or any(not vec(v, 2, 0, 43) for v in z)
        or len(set(map(tuple, z))) != len(z)
    ):
        raise ValueError
    z.sort()
    return o


def evaluate(p):
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        o = parse(p)
    except (ValueError, OSError, RecursionError):
        return dict(valid_format=False, reward=0)
    return dict(
        valid_format=True,
        reward=int(o == gt),
        correct_counts=sum(a == b for a, b in zip(o["counts"], gt["counts"])),
        pair_correct=o["pair"] == gt["pair"],
        missing_correct=o["missing"] == gt["missing"],
    )


if __name__ == "__main__":
    r = evaluate(Path(sys.argv[1]))
    log = Path(sys.argv[2])
    (log / "report.json").write_text(json.dumps(r, indent=2) + "\n")
    (log / "reward.txt").write_text(str(r["reward"]) + "\n")
