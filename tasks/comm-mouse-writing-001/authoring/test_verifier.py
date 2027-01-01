"""Check the oracle, empty workspace, normalization and malformed submissions."""
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

TASK = Path(__file__).resolve().parents[1]


def test(workspace):
    logs = workspace / "logs"
    answer = workspace / "answer.json"
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(workspace), VLE_LOG_DIR=str(logs),
               VLE_PYTHON=sys.executable)
    gt = json.loads((TASK / "tests/gt.json").read_text())

    def grade(reward=0, valid=False):
        subprocess.run(["bash", TASK / "tests/test.sh"], env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=10)
        report = json.loads((logs / "report.json").read_text())
        assert (logs / "reward.txt").read_text() == f"{reward}\n"
        assert report["reward"] == reward and report["valid_format"] is valid

    grade()
    subprocess.run(["bash", TASK / "solution/solve.sh"], env=env, check=True, timeout=10)
    grade(1, True)
    for perm in itertools.permutations(gt.values()):
        obj = dict(zip(gt, perm))
        answer.write_text(json.dumps(obj))
        grade(int(obj == gt), True)
    for key in gt:
        answer.write_text(json.dumps({**gt, key: gt[key] + "s"}))
        grade(0, True)
    for value in ("a", gt["round1"].replace(" ", ""), " ".join(gt["round1"].split()[::-1])):
        answer.write_text(json.dumps({**gt, "round1": value}))
        grade(0, True)

    formatted = {k: "  " + v.upper().replace(" ", "\t\n ") + " " for k, v in reversed(list(gt.items()))}
    good = json.dumps(formatted)
    answer.write_text(good.ljust(4096))
    grade(1, True)
    bad = [
        b"", b"\xff", "{}", "null", "[]", good[:-1], good * 2, good.ljust(4097),
        "[" * 1500 + "]" * 1500, good.replace("round1", "Round1"),
        json.dumps({"round1": gt["round1"]}), json.dumps({**gt, "extra": "foo"}),
        json.dumps({**gt, "round1 ": "foo"}), '{"round1": "foo",' + good[1:],
        r'{"rou\u006ed1": "foo",' + good[1:],
    ]
    for value in (None, True, 2, [], {}, float("nan"), float("inf"), -float("inf"),
                  "", " ", "x.", "123", "é", gt["round2"] + "!"):
        bad.append(json.dumps({**gt, "round2": value}))
    for raw in bad:
        answer.write_bytes(raw if isinstance(raw, bytes) else raw.encode())
        grade()
    answer.unlink()
    answer.symlink_to(TASK / "tests/gt.json")
    grade()
    answer.unlink()
    answer.mkdir()
    grade()
    print("Oracle 1, empty workspace 0. Only the correct ordering passed.")
    print(f"Rejected {len(bad)} malformed answers, a symlink and a directory.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
