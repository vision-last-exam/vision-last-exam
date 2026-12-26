"""Binary offline scorer for the air hockey return ledger."""
import argparse
import json
from pathlib import Path
import stat

N = 32


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def load_answer(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected regular file")
    obj = json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=unique_object)
    if type(obj) is not dict or set(obj) != {"turns"}:
        raise ValueError("expected the turns key")
    rows = obj["turns"]
    if type(rows) is not list or len(rows) != N:
        raise ValueError("expected 32 rows")
    for row in rows:
        if type(row) is not list or len(row) != 4 or any(type(i) is not int for i in row):
            raise ValueError("expected integer quadruples")
        if not (row[1] in (9, 13, 17, 21, 25) and 1 <= row[2] <= row[1] and 0 <= row[3] < 640):
            raise ValueError("value out of range")
    ids = {row[0] for row in rows}
    if len(ids) != N or not ids.issubset(range(1, 41)):
        raise ValueError("expected distinct departure numbers")
    return rows


def judge(gt, pred):
    try:
        ans = load_answer(pred)
    except (OSError, ValueError, RecursionError, OverflowError, MemoryError):
        return {"reward": 0, "valid": False}
    pairs = sum(a[0] == b[0] for a, b in zip(ans, gt))
    gaps = sum(a[1] == b[1] for a, b in zip(ans, gt))
    ticks = [abs(a[2] - b[2]) for a, b in zip(ans, gt)]
    columns = [abs(a[3] - b[3]) for a, b in zip(ans, gt)]
    ok = pairs == gaps == N and max(ticks) <= 1 and max(columns) <= 11
    return {
        "reward": int(ok), "valid": True, "pairs_correct": pairs, "gaps_correct": gaps,
        "ticks_within_one": sum(t <= 1 for t in ticks), "ticks_exact": ticks.count(0),
        "columns_within_eleven": sum(x <= 11 for x in columns),
        "max_tick_error": max(ticks), "max_column_error": max(columns),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = judge(load_answer(args.gt), args.pred)
    args.report.write_text(json.dumps(report) + "\n")
    args.reward.write_text(str(report["reward"]) + "\n")
    print(json.dumps(report))
