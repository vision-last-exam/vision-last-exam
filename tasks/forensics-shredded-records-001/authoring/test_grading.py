"""Run the submission scripts against valid, partial and malformed answers offline."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[1]
GT = json.loads((TASK / "tests/gt.json").read_text(encoding="utf-8"))


class Grading(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=tmp.name, VLE_LOG_DIR=tmp.name)
        self.answer = self.directory / "answer.json"

    def grade(self, expected):
        subprocess.run(["bash", TASK / "tests/test.sh"], env=self.env,
                       check=True, capture_output=True, timeout=10)
        report = json.loads((self.directory / "report.json").read_text())
        self.assertEqual((self.directory / "reward.txt").read_text(), f"{expected}\n")
        self.assertEqual(report["reward"], expected)
        self.assertEqual(set(report["questions"]), set(GT))
        return report["questions"]

    def test_nop_oracle_and_stale_reward(self):
        self.grade(0)
        subprocess.run(["bash", TASK / "solution/solve.sh"], env=self.env, check=True)
        self.assertEqual(json.loads(self.answer.read_text()), GT)
        self.grade(1)
        self.answer.unlink()
        self.grade(0)

    def test_normalization(self):
        names = ["  " + name.lower().replace(" ", "   ") for name in GT["collaborators"]]
        parts = [frag.replace('"', '”').lower() for frag in GT["fragments"]]
        candidate = dict(collaborators=names[::-1], title=GT["title"].upper(),
                         fragments=parts[::-1])
        self.answer.write_text(json.dumps(candidate))
        self.grade(1)

    def test_incomplete_or_ambiguous(self):
        names, parts = GT["collaborators"], GT["fragments"]
        for key, guesses in [
            ("title", ["", None, GT["title"] + " or another", [GT["title"]], True]),
            ("collaborators", [names[:-1], names + ["Extra"], names[:-1] + [names[0]],
                               [*names[:-1], {}], ", ".join(names), []]),
            ("fragments", [None, parts[:2], parts + ["Extra"], [parts[0]] * 3,
                           [p.replace('"', "") for p in parts], ["".join(parts)], [[], 0, {}]]),
        ]:
            for guess in guesses:
                with self.subTest(key=key, guess=guess):
                    self.answer.write_text(json.dumps({**GT, key: guess}))
                    result = self.grade(0)
                    self.assertEqual(result, {k: k != key for k in GT})

    def test_bad_files(self):
        encoded = json.dumps(GT).encode()
        for raw in [b"", b"{", b"[]", b"null", b"{}", b"\xff", b"[" * 2000,
                    b'{"title":"bad",' + encoded[1:], b'{"other":0,' + encoded[1:],
                    b" " * 16384 + encoded, encoded + encoded]:
            with self.subTest(data=raw[:32]):
                self.answer.write_bytes(raw)
                self.grade(0)
        self.answer.unlink()
        self.answer.symlink_to(TASK / "tests/gt.json")
        self.grade(0)


if __name__ == "__main__":
    unittest.main()
