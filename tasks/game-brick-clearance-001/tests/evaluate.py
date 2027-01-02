import json
import os
from pathlib import Path


def reject(*_):
    raise ValueError("invalid token")


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        reject()
    return dict(pairs)


def read(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject, parse_float=reject)
    if type(data) is not dict or data.keys() != {"extra"} or type(data["extra"]) is not list:
        reject()
    cells = set()
    for cell in data["extra"]:
        if type(cell) is not list or len(cell) != 3:
            reject()
        if any(type(n) is not int or not 1 <= n <= 3 for n in cell) or tuple(cell) in cells:
            reject()
        cells.add(tuple(cell))
    return cells


if __name__ == "__main__":
    log = Path(os.getenv("VLE_LOG_DIR", "/logs/verifier"))
    log.mkdir(parents=True, exist_ok=True)
    ws = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    try:
        correct = read(ws / "answer.json") == read(Path(__file__).with_name("gt.json"))
        report = {"reward": int(correct), "valid": True}
    except Exception:
        report = {"reward": 0, "valid": False}
    (log / "report.json").write_text(json.dumps(report) + "\n")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
