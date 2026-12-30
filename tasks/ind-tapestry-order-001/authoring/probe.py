"""Additional schema and single-edit rejection checks."""
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def probes(order):
    valid = json.dumps({"order": order})
    yield valid, 1
    for i, j in combinations(range(len(order)), 2):
        test = order.copy()
        test[i], test[j] = test[j], test[i]
        yield json.dumps({"order": test}), 0
    for item in (*[True, None, 1, float("inf"), 1.0], [], {}, "", " A", "X", order[1]):
        yield json.dumps({"order": [item, *order[1:]]}), 0
    for obj in ({"order": order, " order": order}, {"order": order, "extra": 1},
                {"order": order[:-1]}, {"order": order + order[-1:]}):
        yield json.dumps(obj), 0
    yield valid[:-1] + ', "order":' + json.dumps(order) + '}', 0
    yield valid.ljust(65536), 1
    yield valid.ljust(65537), 0


def main():
    tests = Path(sys.argv[1]).resolve()
    ref = json.loads((tests / "gt.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=tmp, VLE_PYTHON=sys.executable)
        for n, (raw, expected) in enumerate(probes(ref["order"]), 1):
            Path(tmp, "answer.json").write_text(raw)
            subprocess.run(["bash", tests / "test.sh"], check=True, env=env)
            assert int(Path(tmp, "reward.txt").read_text()) == expected, n
        print(n, "checks passed")


if __name__ == "__main__":
    main()
