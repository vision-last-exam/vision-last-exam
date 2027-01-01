import json
import os
import stat
from itertools import combinations
from pathlib import Path

tests = Path(__file__).resolve().parent
wd = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))


def fields(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate field")
        result[k] = v
    return result


def invalid(_):
    raise ValueError("noninteger")


def read_prediction():
    # Read only a regular submission in the shared workspace.
    path = wd / "answer.json"
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("regular file expected")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("regular file expected")
        src = f.read(65537)
    if len(src) > 65536:
        raise ValueError("too large")
    return json.loads(
        src.decode("utf8"),
        object_pairs_hook=fields,
        parse_constant=invalid,
        parse_float=invalid,
    )


def partition(obj):
    if type(obj) is not dict or set(obj) != {"groups"}:
        raise ValueError("expected only the groups field")
    groups = obj["groups"]
    if type(groups) is not list or len(groups) != 111:
        raise ValueError("group count or type")
    ids = []
    for group in groups:
        if type(group) is not list or len(group) < 2:
            raise ValueError("invalid group")
        if any(type(i) is not int for i in group):
            raise ValueError("expected integer IDs")
        ids.extend(group)
    if sorted(ids) != list(range(1, 253)):
        raise ValueError("expected each probe exactly once")
    return {tuple(sorted(group)) for group in groups}


def score(pred, gt):
    actual, expected = partition(pred), partition(gt)

    def pairs(groups):
        return {pair for group in groups for pair in combinations(group, 2)}

    found, true = pairs(actual), pairs(expected)
    return actual == expected, {
        "exact_groups": len(actual & expected),
        "total_groups": len(expected),
        "probes_in_exact_groups": sum(map(len, actual & expected)),
        "total_probes": 252,
        "correct_links": len(found & true),
        "extra_links": len(found - true),
        "missing_links": len(true - found),
    }


def main():
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads((tests / "gt.json").read_text())
    try:
        obj = read_prediction()
        ok, metrics = score(obj, truth)
    except (
        ArithmeticError,
        ValueError,
        TypeError,
        OSError,
        RecursionError,
        MemoryError,
    ) as exc:
        ok, metrics = False, {"error": type(exc).__name__}
    result = {"reward": int(ok), "metrics": metrics}
    (logs / "report.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    (logs / "reward.txt").write_text(str(int(ok)) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
