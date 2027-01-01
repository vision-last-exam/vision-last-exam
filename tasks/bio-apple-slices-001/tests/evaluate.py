"""Binary offline verifier. Malformed submissions receive zero."""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(pairs):
    result = {}
    for key, value in pairs:
        if not key or key != key.strip() or key in result:
            raise ValueError("invalid or repeated key")
        result[key] = value
    return result


def reject(token):
    raise ValueError("non-standard numeric constant")


def load(path):
    if path.stat().st_size > 2**20:
        raise ValueError("file too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject)


def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "incorrect keys"}
    seen = set()
    for row in pred.values():
        if type(row) is not list or len(row) != 2:
            return 0, {"status": "a pair is required"}
        photo, turns = row
        if type(photo) is not str or type(turns) is not int or turns not in range(4):
            return 0, {"status": "invalid pair"}
        seen.add(photo)
    if seen != {row[0] for row in gold.values()}:
        return 0, {"status": "photo IDs must be a permutation"}
    wrong = sorted(k for k in gold if pred[k] != gold[k])
    return int(not wrong), {"correct": len(gold) - len(wrong),
                            "total": len(gold), "incorrect": wrong}


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json")
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (logs / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")
    report = dict(reward=reward, **detail)
    (logs / "report.json").write_text(json.dumps(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
