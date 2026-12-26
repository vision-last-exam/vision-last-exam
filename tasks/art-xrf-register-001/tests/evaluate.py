"""Score a complete map registration without reading the stimulus."""
import json
from pathlib import Path
import stat
import sys


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Repeated key")
    return values


def fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError("Unexpected fields")


def parse(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a file")
    with path.open("rb") as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError("Oversize answer")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    fields(obj, ["elements", "align", "tracks"])
    fields(obj["elements"], "ABC")
    fields(obj["align"], "BC")
    fields(obj["tracks"], ["T1", "T2", "T3", "T4"])
    names = list(obj["elements"].values())
    if not all(type(v) is str for v in names) or sorted(names) != ["Cu", "Fe", "Pb"]:
        raise ValueError("Expected element permutation")
    ops = [f"{prefix}{k}" for prefix in "NH" for k in range(4)]
    if any(v not in ops for v in obj["align"].values()):
        raise ValueError("Invalid operation")
    for path in obj["tracks"].values():
        if (
            type(path) is not list
            or len(path) != 4
            or any(type(v) is not int or not 0 <= v <= 16 for v in path)
        ):
            raise ValueError("Invalid coordinates")
        x, y, u, v = path
        if (x, y) == (u, v) or abs(x - u) not in (0, 3) or abs(y - v) not in (0, 3):
            raise ValueError("Invalid segment")
    return obj


def evaluate(path):
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        proposed = parse(path)
    except (OSError, ValueError, RecursionError):
        return dict(valid_format=False, reward=0)
    exact = {
        k: sum(proposed[k][key] == v for key, v in section.items())
        for k, section in truth.items()
    }
    return dict(valid_format=True, correct=exact, reward=int(proposed == truth))


if __name__ == "__main__":
    result = evaluate(Path(sys.argv[1]))
    logs = Path(sys.argv[2])
    (logs / "reward.txt").write_text(str(result["reward"]) + "\n")
    (logs / "report.json").write_text(json.dumps(result, indent=2) + "\n")
