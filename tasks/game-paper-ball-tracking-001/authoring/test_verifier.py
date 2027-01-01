"""Exercise every legal answer and malformed submissions through tests/test.sh."""
import itertools
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


TASK = Path(__file__).resolve().parents[1]


def run(root):
    logs = root / "logs"
    path = root / "answer.json"
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(root), VLE_LOG_DIR=str(logs),
               VLE_PYTHON=sys.executable)

    def check(expected, valid=False):
        subprocess.run(["bash", TASK / "tests/test.sh"], env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=10)
        report = json.loads((logs / "report.json").read_text())
        assert report["valid_format"] is valid
        assert report["reward"] == expected
        assert (logs / "reward.txt").read_text() == f"{expected}\n"

    check(0)
    gt = json.loads((TASK / "tests/gt.json").read_text())
    good = json.dumps(gt)
    wins = 0
    for labels in itertools.product(("left", "center", "right"), repeat=5):
        answer = {"rounds": list(labels)}
        path.write_text(json.dumps(answer))
        expected = int(answer == gt)
        check(expected, valid=True)
        wins += expected
    assert wins == 1
    path.write_text(good.ljust(4096))
    check(1, valid=True)

    malformed = [
        b"", b"\xff", good[:-1], good + good, "null", "true", "[]", "{}",
        good.ljust(4097), "[" * 1500 + "]" * 1500,
        good.replace("rounds", "rounds "), good.replace("rounds", "Rounds"),
        '{"rounds": [], ' + good[1:], r'{"rou\u006eds": [], ' + good[1:],
        json.dumps({**gt, " rounds": gt["rounds"]}), json.dumps({**gt, "other": 0}),
    ]
    for value in (None, 5, {}, "left", gt["rounds"][:-1], gt["rounds"] + ["left"]):
        malformed.append(json.dumps({"rounds": value}))
    for value in ("Left", " left", "left ", "middle", "", None, True, 1, 1.0, [], {},
                  float("nan"), float("inf"), float("-inf")):
        malformed.append(json.dumps({"rounds": [value, *gt["rounds"][1:]]}))
    for raw in malformed:
        path.write_bytes(raw if isinstance(raw, bytes) else raw.encode())
        check(0)
    path.unlink()
    path.symlink_to(TASK / "tests/gt.json")
    check(0)
    path.unlink()
    path.mkdir()
    check(0)
    print(f"1 of 243 valid answers passed. Rejected {len(malformed)} malformed files, "
          "a missing file, a symlink and a directory.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so assertions are enabled")
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
