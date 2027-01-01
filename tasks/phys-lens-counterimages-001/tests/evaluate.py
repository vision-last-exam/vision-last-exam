import json
import os
from pathlib import Path


def fail(_):
    raise ValueError("nonfinite constant")


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def unpack(obj, order):
    if type(obj) is not dict or obj.keys() != order.keys():
        raise ValueError("invalid root")
    used = set()
    result = {}
    for view, keys in order.items():
        rows = obj[view]
        if type(rows) is not list or len(rows) != len(keys):
            raise ValueError("wrong count")
        for row in rows:
            if type(row) is not list or not all(type(x) is int for x in row):
                raise ValueError("invalid row")
            j, x, y = row
            if (view, j) in result or j not in keys or (x, y) in used:
                raise ValueError("invalid assignment")
            if not (0 <= x <= 1023 and 0 <= y <= 1023):
                raise ValueError("out of bounds")
            result[view, j] = (x, y)
            used.add((x, y))
    return result


def check(raw, gt):
    if not 0 < len(raw) <= 8192:
        return 0
    try:
        obj = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=fail
        )
        truth = {(v, k): (x, y) for v, rows in gt.items() for k, x, y in rows}
        order = {v: [k for k, x, y in rows] for v, rows in gt.items()}
        ans = unpack(obj, order)
        return int(
            truth.keys() == ans.keys()
            and all(
                (x - ans[t][0]) ** 2 + (y - ans[t][1]) ** 2 <= 4.5**2
                for t, (x, y) in truth.items()
            )
        )
    except (ValueError, RecursionError, OverflowError, TypeError):
        return 0


if __name__ == "__main__":
    answer = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json"
    log = Path(os.getenv("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(exist_ok=True, parents=True)
    gt = json.loads(Path(__file__).with_name("gt.json").read_text(encoding="utf-8"))
    reward = 0
    try:
        if answer.is_file() and not answer.is_symlink():
            with answer.open("rb") as file:
                reward = check(file.read(8193), gt)
    except OSError:
        pass
    (log / "reward.txt").write_text(str(reward))
    (log / "report.json").write_text(json.dumps({"reward": reward}))
