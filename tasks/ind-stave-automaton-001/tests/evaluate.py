import json
import os
from pathlib import Path


def invalid(*args):
    raise ValueError("invalid")


def unique(items):
    if len(dict(items)) != len(items):
        invalid()
    return dict(items)


def load(path):
    ans = json.loads(path.read_text(encoding="utf-8"),
                     object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid)
    if type(ans) is not dict or set(ans) != {"final", "peak2", "first"}:
        invalid()
    if type(ans["final"]) is not list or len(ans["final"]) != 2:
        invalid()
    if any(type(x) is not int for x in [*ans["final"], ans["peak2"], ans["first"]]):
        invalid()
    return ans


def main():
    workspace = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.getenv("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    gt = load(Path(__file__).with_name("gt.json"))
    try:
        reward = int(load(workspace/"answer.json") == gt)
    except Exception:
        reward = 0
    (logs/"reward.txt").write_text(str(reward)+"\n")
    (logs/"report.json").write_text(json.dumps({"reward": reward})+"\n")


if __name__ == "__main__":
    main()
