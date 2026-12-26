"""Exercise the submitted oracle and verifier with isolated, disposable answers."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[1]
ORACLE = TASK / "solution" / "solve.sh"
VERIFIER = TASK / "tests" / "test.sh"


class TestVerifier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / "work"
        self.work.mkdir()
        self.answer = self.work / "answer.json"
        self.logs = Path(tmp.name) / "logs"
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=str(self.work),
                        VLE_LOG_DIR=str(self.logs), VLE_PYTHON=sys.executable)

    def check(self, reward):
        subprocess.run(["bash", str(VERIFIER)], env=self.env, cwd=self.work,
                       capture_output=True, check=True, timeout=10)
        report = json.loads((self.logs / "report.json").read_text())
        self.assertEqual((self.logs / "reward.txt").read_text().strip(), str(reward))
        self.assertEqual(report["reward"], reward)
        return report

    def oracle(self):
        subprocess.run(["bash", str(ORACLE)], cwd=self.work, env=self.env, check=True)
        return json.loads(self.answer.read_text())

    def test_oracle_and_empty_workspace(self):
        self.check(0)
        self.oracle()
        self.assertEqual(self.check(1)["questions_correct"], 2)

    def test_aliases_and_inclusive_edges(self):
        for left, right in [(4652.08, 1.75), (4653.08, 0.75)]:
            self.answer.write_text(json.dumps({
                "q2": {"title": "《復仇者聯盟５》", "start_s": right},
                "q1": {"title": "a chinese odyssey, part i: pandora’s box", "start_s": left},
            }))
            self.check(1)

    def test_either_question_alone_fails(self):
        for key in ("q1", "q2"):
            obj = self.oracle()
            obj[key]["title"] = "The Avengers" if key == "q2" else "A Chinese Odyssey Part Two: Cinderella"
            self.answer.write_text(json.dumps(obj))
            result = self.check(0)
            self.assertEqual(result["questions_correct"], 1)
            self.assertFalse(result["checks"][key]["title"])
        obj = self.oracle()
        self.answer.write_text(json.dumps({"q1": obj["q2"], "q2": obj["q1"]}))
        self.check(0)

    def test_invalid_times(self):
        valid = self.oracle()
        for key, outside in [("q1", "4653.0800000000000000000001"),
                             ("q2", "0.7499999999999999999999")]:
            for literal in (outside, "null", "true", '"1.25"', "1e9999", "NaN", "Infinity", "-1"):
                with self.subTest(key=key, value=literal):
                    text = json.dumps(valid).replace(str(valid[key]["start_s"]), literal)
                    self.answer.write_text(text)
                    self.check(0)

    def test_bad_schema_and_encoding(self):
        obj = self.oracle()
        data = json.dumps(obj).encode()
        for payload in (
            b"{}", b"[]", b"null", b"\xff", b"{", b" " * 8193 + data,
            data.replace(b'"q1":', b'"q1": null, "q1":'),
            data.replace(b'"title":', b'"title": "other", "title":'),
            data.replace(b'"start_s":', b'"start_s": 0, "start_s":'),
            data.replace(b'"q1":', b'"extra":0, "q1":'),
            data.replace(b'"title":', b'"extra":0, "title":'),
            json.dumps({"q1": obj["q1"]}).encode(),
        ):
            with self.subTest(payload=payload[:35]):
                self.answer.write_bytes(payload)
                self.check(0)

    def test_no_symlinks(self):
        path = self.answer.with_suffix(".copy")
        path.write_text(json.dumps(self.oracle()))
        self.answer.unlink()
        self.answer.symlink_to(path)
        self.check(0)


if __name__ == "__main__":
    unittest.main()
