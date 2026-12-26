"""Integration tests with local synthetic shell verifiers. No network access."""
import hashlib
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import vle_replay as replay


class TestReplay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / "before"
        self.answer = self.root / "answer.json"
        self.answer.write_bytes(b'{"x":1,"x":2}\r\n')
        self.install(self.root)
        self.install(self.base)

    @staticmethod
    def install(repo, code=None):
        task = repo / "tasks/demo"
        for part in ["tests", "solution"]:
            (task / part).mkdir(exist_ok=True, parents=True)
        (task / "solution/solve.sh").write_text(
            """echo '{"a":1,"b":2}' > "$VLE_WORKSPACE_DIR/answer.json"\n""")
        if code is None:
            code = """set -eu
score=0
if [ -f "$VLE_PRED_FILE" ] && grep -q '"a":1' "$VLE_PRED_FILE"; then score=1; fi
echo "$score" > "$VLE_LOG_DIR/reward.txt"
echo "{\\"reward\\":$score}" > "$VLE_LOG_DIR/report.json"
"""
        (task / "tests/test.sh").write_text(code)

    def run_cli(self, *args, status=0):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            code = replay.main(["--repo", str(self.root), *map(str, args)])
        self.assertEqual(code, status, output.getvalue())
        return json.loads(output.getvalue())

    def test_common_probes_and_fingerprint(self):
        result = self.run_cli("--baseline", self.base, "check", "demo")
        self.assertEqual(result["summary"]["outcomes"], {"pass": 5})
        self.assertEqual(len(set(result["tasks"][0]["verifiers"].values())), 1)
        d = self.root / "tasks/demo"
        original = replay.fingerprint(d)
        (d / "tests/gt.json").write_text("{}")
        self.assertNotEqual(original, replay.fingerprint(d))

    def test_replay_retains_every_byte(self):
        raw = self.answer.read_bytes()
        self.install(self.base, """printf '{"x":1,"x":2}\\r\\n' | cmp - "$VLE_PRED_FILE" || exit 9
echo 1 > "$VLE_LOG_DIR/reward.txt"
echo '{}' > "$VLE_LOG_DIR/report.json"
""")
        with patch.dict(os.environ, VLE_PRED_FILE="/bad", VLE_LOG_DIR="/bad"):
            result = self.run_cli("--baseline", self.base, "replay", "demo", self.answer, "--expected", 0)
        row = result["tasks"][0]["cases"][0]
        self.assertEqual(row["status"], "fixed")
        self.assertEqual(row["answer_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.answer.read_bytes(), raw)
        self.assertNotIn('"x":', json.dumps(result))
        for extra, label in [([], "changed"), (["--expected", 1], "regression")]:
            r = self.run_cli("--baseline", self.base, "replay", "demo", self.answer, *extra, status=1)
            self.assertEqual(r["summary"]["outcomes"], {label: 1})

    def test_trial_timeline_is_inert_and_opt_in(self):
        trial = self.root / "trial"
        for name in ["artifacts", "verifier", "agent"]:
            (trial / name).mkdir(parents=True)
        marker = self.root / "never"
        (trial / "artifacts/answer.json").write_bytes(self.answer.read_bytes())
        (trial / "verifier/reward.txt").write_text("0")
        record = {"task": "demo", "model": "sample", "steps": [{"action": "touch " + str(marker)}]}
        (trial / "agent/trajectory.json").write_text(json.dumps(record))
        result = self.run_cli("replay", "demo", trial)["tasks"][0]
        self.assertEqual(result["step_count"], 1)
        self.assertNotIn("steps", result)
        self.assertNotIn("touch", json.dumps(result))
        detail = self.run_cli("replay", "demo", trial, "--show-steps")
        self.assertIn("touch", json.dumps(detail))
        self.assertFalse(marker.exists())
        self.assertEqual(result["recorded_reward"], 0)
        self.assertEqual(result["cases"][0]["status"], "observed")
        (trial / "answer.json").write_bytes(b'{}')
        self.run_cli("replay", "demo", trial, status=2)

    def test_wrong_historical_score_is_an_observation(self):
        (self.root / "reward.txt").write_text("1")
        self.install(self.base, """echo 1 > "$VLE_LOG_DIR/reward.txt"
echo '{"reward":1.0}' > "$VLE_LOG_DIR/report.json"
""")
        args = ["--baseline", self.base, "replay", "demo", self.root]
        observed = self.run_cli(*args, status=1)["tasks"][0]
        self.assertEqual(observed["recorded_reward"], 1)
        self.assertEqual(observed["cases"][0]["status"], "changed")
        corrected = self.run_cli(*args, "--expected", 0)["tasks"][0]
        self.assertEqual(corrected["recorded_reward"], 1)
        self.assertEqual(corrected["cases"][0]["status"], "fixed")

    def test_timeline_selection_for_replay_and_batch(self):
        path = self.root / "runs.json"
        path.write_text(json.dumps([{"task": "demo", "model": m, "steps": [{"action": m}]}
                                    for m in ["A", "B"]]))
        args = ["replay", "demo", self.answer, "--run", "1"]
        self.run_cli(*args, status=2)
        self.run_cli(*args, "--trajectory", path, status=2)
        direct = self.run_cli(*args, "--trajectory", path, "--model", "B", "--show-steps")
        item = {"id": "one", "task": "demo", "source": self.answer.name,
                "trajectory": path.name, "model": "B", "run": "1"}
        manifest = self.root / "batch.json"
        manifest.write_text(json.dumps({"trials": [item]}))
        batch = self.run_cli("batch", manifest, "--show-steps")
        for report in (direct, batch):
            self.assertEqual(report["tasks"][0]["steps"][0]["action"], "B")

    def test_sidecars_require_explicit_selection(self):
        sidecar = self.root / "mask.png"
        sidecar.write_bytes(b"fixture")
        self.install(self.root, """test -f "$VLE_WORKSPACE_DIR/mask.png" || exit 3
echo 0 > "$VLE_LOG_DIR/reward.txt"
echo '{}' > "$VLE_LOG_DIR/report.json"
""")
        args = ["replay", "demo", self.answer]
        self.run_cli(*args, status=2)
        self.run_cli(*args, "--asset", sidecar)
        self.run_cli(*args, "--asset", sidecar, "--asset", sidecar, status=2)
        self.run_cli(*args, "--asset", self.answer, status=2)

    def test_unusable_runs_are_errors(self):
        for code in ["exit 2", "true", "sleep 4",
                     """echo 0 > "$VLE_LOG_DIR/reward.txt"
echo '{"reward":1}' > "$VLE_LOG_DIR/report.json" """,
                     """echo 0.1 > "$VLE_LOG_DIR/reward.txt"
echo '{}' > "$VLE_LOG_DIR/report.json" """]:
            with self.subTest(code=code):
                self.install(self.root, code)
                data = self.run_cli("--timeout", "0.3", "replay", "demo", self.answer, status=2)
                self.assertEqual(data["summary"]["outcomes"], {"error": 1})
                if "sleep" in code:
                    self.assertIn("timed out", str(data))

    def test_invalid_inputs_and_mismatch(self):
        self.run_cli("replay", "../demo", self.answer, status=2)
        self.run_cli("replay", "demo", self.root / "absent", status=2)
        self.run_cli("replay", "demo", self.answer, "--expected", 1, status=1)
        symlink = self.root / "link"
        symlink.symlink_to(self.answer)
        self.run_cli("replay", "demo", symlink, status=2)
        with self.assertRaises(replay.CheckError):
            replay.obj(b'{"a":0,"a":1}')

    def test_report_reward_is_exact_and_numeric(self):
        for token in ["1.0000000000000000001", "true", '"1"', "NaN", '1,"reward":1']:
            with self.subTest(token=token):
                self.install(self.root, """echo 1 > "$VLE_LOG_DIR/reward.txt"
echo '{"reward":%s}' > "$VLE_LOG_DIR/report.json"
""" % token)
                result = self.run_cli("replay", "demo", self.answer, status=2)
                self.assertEqual(result["summary"]["outcomes"], {"error": 1})

    def test_probes_reject_unusable_oracles(self):
        for name, answer in [
            ("geo-hydraulic-jump-001", {"estimates": {"1": {"renamed": 2}}}),
            ("comm-lipread-address-en-001", {"transcript": "oneword"}),
            ("ind-av-lathe-sync-001", {"mapping": {"video_01": "a", "video_99": "b"}}),
            ("sport-tennis-serve-001", {"serves": {"serve_1": [1, 2]}, "extra": "@x"}),
        ]:
            with self.subTest(task=name), self.assertRaises(ValueError):
                next(replay.cases(Path(name), answer))

    def test_multi_trial_replay(self):
        manifest = self.root / "batch.json"
        item = {"task": "demo", "source": self.answer.name, "expected": 0}
        rows = [dict(item, id="trial-1"), dict(item, id="trial-2")]
        manifest.write_text(json.dumps({"trials": rows}))
        result = self.run_cli("batch", manifest)
        self.assertEqual([r["id"] for r in result["tasks"]], ["trial-1", "trial-2"])
        self.assertEqual(result["summary"]["outcomes"], {"pass": 2})
        for bad in [dict(item, id="trial-1"), dict(item, id="t", source="../answer"),
                    dict(item, id="t", expected=True), dict(item, id="t", repo="/tmp"),
                    dict(item, id="t", run=0), dict(item, id="t", run=""),
                    dict(item, id="t", model=" "), dict(item, id="t", expected=None)]:
            manifest.write_text(json.dumps({"trials": [rows[0], bad]}))
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                replay.main(["batch", str(manifest)])

    def test_reorder_preserves_numbers_and_arrays(self):
        before = b'{"a":[true,{"y":1,"z":2}],"b":1.000000000000000000001}'
        after = b'{"b":1.000000000000000000001,"a":[true,{"z":2,"y":1}]}'
        self.assertEqual(replay.reverse_objects(before), after)


if __name__ == "__main__":
    unittest.main()
