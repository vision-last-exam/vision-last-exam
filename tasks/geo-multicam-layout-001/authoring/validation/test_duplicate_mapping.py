#!/usr/bin/env python3
"""Offline regression for the frozen camera-pin bijection verifier."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[2]


class MappingTests(unittest.TestCase):
    def test_shell_verifier_controls(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            oracle = root / "oracle"
            oracle.mkdir()
            env = dict(os.environ, VLE_WORKSPACE_DIR=str(oracle))
            subprocess.run(["bash", str(TASK / "solution" / "solve.sh")], env=env, check=True)
            reference = json.loads((oracle / "answer.json").read_text(encoding="utf-8"))
            mapping = reference["mapping"]
            first, second = list(mapping)[:2]
            wrong = mapping[second]
            good_fields = ",".join(f"{json.dumps(k)}:{json.dumps(v)}" for k, v in mapping.items())
            bad_field = f"{json.dumps(first)}:{json.dumps(wrong)}"
            same_field = f"{json.dumps(first)}:{json.dumps(mapping[first])}"
            swapped = {**mapping, first: mapping[second], second: mapping[first]}

            def literal_duplicate(fields):
                return '{"mapping":{' + ",".join(fields) + "}}"

            controls = {
                "oracle": (json.dumps(reference), 1),
                "missing_answer": (None, 0),
                "malformed_json": ('{"mapping":', 0),
                "wrong_valid_bijection": (json.dumps({"mapping": swapped}), 0),
                "missing_key": (json.dumps({"mapping": {k: v for k, v in mapping.items() if k != first}}), 0),
                "extra_unknown_key": (json.dumps({"mapping": {**mapping, "photo_99": wrong}}), 0),
                "unique_whitespace_compat": (json.dumps({"mapping": {f" {k} ": f" {v} " for k, v in mapping.items()}}), 1),
                "contradictory_alias_first": (json.dumps({"mapping": {f" {first}": wrong, **mapping}}), 0),
                "contradictory_alias_last": (json.dumps({"mapping": {**mapping, f" {first}": wrong}}), 0),
                "redundant_alias": (json.dumps({"mapping": {**mapping, f" {first}": mapping[first]}}), 0),
                "contradictory_literal_first": (literal_duplicate([bad_field, good_fields]), 0),
                "contradictory_literal_last": (literal_duplicate([good_fields, bad_field]), 0),
                "redundant_literal": (literal_duplicate([good_fields, same_field]), 0),
            }
            for name, (raw, expected) in controls.items():
                with self.subTest(control=name):
                    run = root / name
                    run.mkdir(exist_ok=True)
                    pred = run / "answer.json"
                    if raw is not None:
                        pred.write_text(raw, encoding="utf-8")
                    logs = run / "logs"
                    result = subprocess.run(
                        ["bash", str(TASK / "tests" / "test.sh")],
                        env=dict(os.environ, VLE_WORKSPACE_DIR=str(run), VLE_PRED_FILE=str(pred),
                                 VLE_LOG_DIR=str(logs), VLE_PYTHON=sys.executable),
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual((logs / "reward.txt").read_text(encoding="utf-8").strip(), str(expected))
                    json.loads((logs / "report.json").read_text(encoding="utf-8"))
                    print(f"{name}: exit=0 reward={expected}")


if __name__ == "__main__":
    unittest.main()
