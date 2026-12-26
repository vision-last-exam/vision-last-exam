#!/usr/bin/env python3
"""Exercise the task's evaluator CLI on oracle, Nop, and malformed predictions."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[2]


def oracle():
    # The bundled solution writes this exact JSON payload via a shell heredoc.
    script = (TASK / "solution/solve.sh").read_text(encoding="utf-8")
    return json.loads(script.split("<<'EOF'", 1)[1].split("\n", 1)[1].rsplit("\nEOF", 1)[0])


def cases():
    answer = oracle()
    first = answer["calls"][0]
    opposite = "left" if first["caller"] == "right" else "right"
    conflict = {**first, "caller": opposite}

    def replace_id(cid):
        obj = copy.deepcopy(answer)
        obj["calls"][0]["call_id"] = cid
        return obj

    yield "oracle", answer, 1
    yield "nop", None, 0
    yield "reversed valid IDs", {"calls": list(reversed(answer["calls"]))}, 1
    yield "incorrect caller", {"calls": [conflict] + answer["calls"][1:]}, 0
    yield "conflict first", {"calls": [conflict] + answer["calls"]}, 0
    yield "conflict last", {"calls": answer["calls"] + [conflict]}, 0
    yield "redundant duplicate", {"calls": answer["calls"] + [first]}, 0
    yield "bool ID", replace_id(True), 0
    yield "fractional ID", replace_id(1.9), 0
    yield "string ID", replace_id("1"), 0
    yield "float ID", replace_id(1.0), 0
    yield "null ID", replace_id(None), 0
    yield "unknown ID", replace_id(13), 0
    yield "missing row", {"calls": answer["calls"][1:]}, 0
    yield "extra malformed row", {"calls": answer["calls"] + [None]}, 0
    yield "extra incomplete row", {"calls": answer["calls"] + [{"call_id": 1}]}, 0
    yield "extra unknown row", {"calls": answer["calls"] + [{"call_id": 13, "caller": "left"}]}, 0
    yield "invalid JSON shape", [], 0


def evaluate(task, answer):
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        pred = temp / "answer.json"
        reward = temp / "reward.txt"
        report = temp / "report.json"
        if answer is not None:
            pred.write_text(json.dumps(answer), encoding="utf-8")
        run = subprocess.run([
            sys.executable, str(task / "tests/evaluate.py"),
            "--gt", str(task / "tests/gt.json"), "--pred", str(pred),
            "--reward", str(reward), "--report", str(report),
        ], capture_output=True, text=True, encoding="utf-8")
        if run.returncode:
            raise AssertionError(run.stdout + run.stderr)
        actual = int(reward.read_text(encoding="utf-8").strip())
        assert json.loads(report.read_text(encoding="utf-8"))["reward"] == actual
        return actual


class CallIDs(unittest.TestCase):
    def test_predictions(self):
        for name, answer, expected in cases():
            with self.subTest(case=name):
                self.assertEqual(evaluate(TASK, answer), expected)


if __name__ == "__main__":
    unittest.main()
