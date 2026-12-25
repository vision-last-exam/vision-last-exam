"""Local smoke and boundary checks through the same entry points Harbor uses."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]


def run():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        workspace = root / "workspace"
        logs = root / "logs"
        shutil.copytree(TASK / "environment/assets", workspace)
        answer = workspace / "answer.json"
        env = dict(os.environ, VLE_LOG_DIR=str(logs), VLE_WORKSPACE_DIR=str(workspace),
                   VLE_PYTHON=sys.executable)

        def check(name, expected):
            subprocess.run(["bash", TASK / "tests/test.sh"], env=env, check=True)
            report = json.loads((logs / "report.json").read_text())
            assert (logs / "reward.txt").read_text().strip() == str(expected), name
            assert report["reward"] == expected, name
            print(name, expected)

        check("missing", 0)
        subprocess.run(["bash", TASK / "solution/solve.sh"], env=env, check=True)
        check("pixels only", 1)
        gt = json.loads((TASK / "tests/gt.json").read_text())
        first, *rest = gt["A"]
        for name, delta, expected in [("exact", 0, 1), ("early", -1, 1), ("late", 1, 1),
                                      ("too early", -2, 0), ("too late", 2, 0)]:
            answer.write_text(json.dumps({**gt, "A": [first + delta, *rest]}))
            check(name, expected)
        for name, value in [
            ("false alarm", {"F": [42]}), ("missed rebound", {"A": [first]}),
            ("reversed", {"A": gt["A"][::-1]}), ("duplicate frame", {"A": [first, first]}),
            ("extra key", {"M": []}), ("boolean", {"A": [True, *rest]}),
            ("float", {"A": [float(first), *rest]}), ("out of bounds", {"B": [108]}),
            ("wrong type", {"C": {}}), ("all empty", dict.fromkeys(gt, [])),
        ]:
            answer.write_text(json.dumps({**gt, **value}))
            check(name, 0)
        for name, text in [("missing key", json.dumps({k: v for k, v in gt.items() if k != "F"})),
                           ("duplicate key", '{"F":[],' + json.dumps(gt)[1:]),
                           ("malformed", "{"), ("non-object", "[]")]:
            answer.write_text(text)
            check(name, 0)


if __name__ == "__main__":
    run()
