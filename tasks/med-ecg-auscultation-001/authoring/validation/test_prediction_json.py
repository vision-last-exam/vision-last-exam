#!/usr/bin/env python3
"""Regression cases for nested duplicate JSON fields and invalid labels."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[2]


class PredictionJSON(unittest.TestCase):
    def test_cases(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["bash", str(TASK / "solution/solve.sh")],
                           env=dict(os.environ, VLE_WORKSPACE_DIR=d), check=True)
            oracle = json.loads((Path(d) / "answer.json").read_text(encoding="utf-8"))
        key = next(iter(oracle["clips"]))
        label = oracle["clips"][key]["rhythm"]
        wrong = next(v["rhythm"] for v in oracle["clips"].values() if v["rhythm"] != label)

        def changed(field, value):
            obj = copy.deepcopy(oracle)
            obj["clips"][key][field] = value
            return obj

        canonical = json.dumps(oracle)
        entry = json.dumps(oracle["clips"][key])
        field = json.dumps("rhythm") + ": " + json.dumps(wrong)
        clip_duplicate = json.dumps(key) + ": " + json.dumps({"rhythm": wrong, "audio_sync": "late"})
        original_map = json.dumps(oracle["clips"])
        cases = [
            ("oracle", canonical, 1),
            ("valid normalized label", json.dumps(changed("rhythm", " " + label.upper().replace("_", "-") + " ")), 1),
            ("wrong rhythm", json.dumps(changed("rhythm", wrong)), 0),
            ("duplicate nested rhythm first", canonical.replace(entry, "{" + field + ", " + entry[1:], 1), 0),
            ("duplicate nested rhythm last", canonical.replace(entry, entry[:-1] + ", " + field + "}", 1), 0),
            ("duplicate redundant rhythm", canonical.replace(entry, "{" + json.dumps("rhythm") + ": " + json.dumps(label) + ", " + entry[1:], 1), 0),
            ("duplicate clip first", '{"clips": {' + clip_duplicate + ", " + original_map[1:] + "}", 0),
            ("duplicate clip last", '{"clips": ' + original_map[:-1] + ", " + clip_duplicate + "}}", 0),
            ("duplicate outer field", '{"clips": {}, "clips": ' + original_map + "}", 0),
            ("surrogate rhythm", json.dumps(changed("rhythm", "\ud800")), 0),
            ("surrogate synchronization", json.dumps(changed("audio_sync", "\udfff")), 0),
            ("null rhythm", json.dumps(changed("rhythm", None)), 0),
            ("list synchronization", json.dumps(changed("audio_sync", ["aligned"])), 0),
            ("object rhythm", json.dumps(changed("rhythm", {"guess": label})), 0),
            ("invalid JSON", "{", 0),
            ("missing answer", None, 0),
        ]
        for name, answer, expected in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as d:
                workspace = Path(d)
                log = workspace / "log"
                if answer is not None:
                    (workspace / "answer.json").write_text(answer, encoding="utf-8")
                env = dict(os.environ, VLE_WORKSPACE_DIR=d, VLE_LOG_DIR=str(log),
                           VLE_PYTHON=sys.executable)
                result = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=env,
                                        capture_output=True, text=True, encoding="utf-8",
                                        errors="replace")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual((log / "reward.txt").read_text().strip(), str(expected))
                report = json.loads((log / "report.json").read_text(encoding="utf-8"))
                self.assertEqual(report["reward"], expected)


if __name__ == "__main__":
    unittest.main()
