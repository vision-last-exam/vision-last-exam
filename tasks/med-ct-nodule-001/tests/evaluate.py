"""Strict, offline point-localization verifier."""
import json
import os
from pathlib import Path


def reject(value):
    raise ValueError("invalid JSON")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            reject(key)
        result[key] = value
    return result


def grade(path):
    try:
        if path.is_symlink() or not path.is_file():
            return 0
        answer = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                            parse_constant=reject)
        if type(answer) is not dict or set(answer) != {"nodule_xyz"}:
            return 0
        xyz = answer["nodule_xyz"]
        if type(xyz) is not list or len(xyz) != 3 or any(type(v) is not int for v in xyz):
            return 0
        x, y, z = xyz
        if not (0 <= x < 384 and 0 <= y < 384 and 0 <= z < 32):
            return 0
    except (ValueError, OSError, RecursionError, OverflowError, MemoryError):
        return 0
    reference = json.loads(Path(__file__).with_name("expected.json").read_text(encoding="utf-8"))
    a, b, c = reference["nodule_xyz"]
    return int((x - a)**2 + (y - b)**2 <= 64 and abs(z - c) <= 2)


if __name__ == "__main__":
    logs = Path(os.getenv("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    reward = grade(Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace")) / "answer.json")
    (logs / "report.json").write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")
    (logs / "reward.txt").write_text(f"{reward}\n", encoding="ascii")
