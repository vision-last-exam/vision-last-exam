"""Check the inclusive slice-weighted F1 threshold through the shell verifier."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]


class SliceF1Tests(unittest.TestCase):
    def test_slice_weights(self):
        gt = json.loads((TASK / "tests/gt.json").read_text(encoding="utf-8"))
        rows = [r for r in gt["planes"] if r["basis"] in ("draft", "lecture")]
        lecture = [i for i, r in enumerate(rows) if r["basis"] == "lecture"]
        self.assertEqual((len(rows), len(lecture)), (53, 5))

        # Partial counts index the scored slices. Both boundary cases cover
        # 106/3 correct slice equivalents: 35 + 1/3 and 34 + 2/3 + 1/3 + 3/9.
        cases = [
            ("all", 53, {}, 1.0, 1),
            ("below", 35, {}, 35/44, 0),
            ("exact A", 35, {17: 1}, 0.8, 1),
            ("exact B", 34, {17: 2, 35: 1, 36: 3}, 0.8, 1),
            ("above", 35, {17: 2}, 107/133, 1),
        ]
        for name, full, partial, score, reward in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                drafts = [i for i, r in enumerate(rows)
                          if r["basis"] == "draft" and i not in partial]
                selected = lecture + drafts[:full-len(lecture)]
                runs = []
                for i in sorted(selected + list(partial)):
                    row = rows[i]
                    start = row["first"]
                    end = start + partial[i] - 1 if i in partial else row["last"]
                    self.assertLessEqual(end, row["last"])
                    runs.append([start, end, *row["points"][0]])

                root = Path(tmp)
                (root / "answer.json").write_text(json.dumps({"detections": runs}))
                env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=tmp,
                           VLE_PYTHON=sys.executable)
                run = subprocess.run(["bash", str(TASK / "tests/test.sh")],
                                     env=env, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                report = json.loads((root / "report.json").read_text())
                self.assertEqual(report["educator_hits"], 5)
                self.assertEqual((root / "reward.txt").read_text().strip(), str(reward))
                self.assertEqual(report["reward"], reward)
                self.assertIsInstance(report["draft_f1"], float)
                self.assertEqual(report["draft_f1"], score)


if __name__ == "__main__":
    unittest.main()
