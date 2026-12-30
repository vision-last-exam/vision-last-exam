"""Offline, strict, binary custody-history verifier."""
import json
import os
from pathlib import Path
import stat

WORK = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
LOG = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))


def reject(*_):
    raise ValueError("non-standard constant or key collision")


def unique(entries):
    out = {}
    for key, value in entries:
        if key in out:
            reject()
        out[key] = value
    return out


def read_answer():
    path = WORK / "answer.json"
    if not stat.S_ISREG(path.lstat().st_mode):
        return None
    with path.open("rb") as handle:
        raw = handle.read(65537)
    if len(raw) > 65536:
        return None
    obj = json.loads(raw.decode("utf-8"), parse_constant=reject, object_pairs_hook=unique)
    if type(obj) is not dict or set(obj) != {"order"}:
        return None
    arr = obj["order"]
    if type(arr) is list and all(type(k) is str for k in arr):
        return arr
    return None


def edges(arr):
    line = arr[:11] + ["X"] + arr[11:]
    return set(zip(line, line[1:]))


def grade(ref):
    ans = read_answer()
    if ans is None or sorted(ans) != sorted(ref):
        return {"reward": 0, "valid": False}
    return {
        "reward": int(ref == ans),
        "valid": True,
        "positions_correct": sum(a == b for a, b in zip(ans, ref)),
        "directed_links_correct": len(edges(ans) & edges(ref)),
        "misplaced": [a for a, b in zip(ans, ref) if a != b],
    }


if __name__ == "__main__":
    LOG.mkdir(parents=True, exist_ok=True)
    ref = json.loads(Path(__file__).with_name("gt.json").read_text())["order"]
    try:
        report = grade(ref)
    except Exception:
        report = {"reward": 0, "valid": False}
    (LOG / "report.json").write_text(json.dumps(report) + "\n")
    (LOG / "reward.txt").write_text(str(report["reward"]) + "\n")
