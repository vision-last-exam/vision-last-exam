import json, sys, unittest
from hashlib import sha256
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "solution")]
from evaluate import GT, LIMIT, grade, project
from solve import solve


class Sculpture(unittest.TestCase):
    def test_archived_answers(self):
        folder = ROOT / "authoring/blind"
        runs = json.loads((folder / "runs.json").read_bytes())["runs"]
        self.assertEqual(len(runs), 4)
        for row in runs:
            i = row["ordinal"]
            with self.subTest(run=i):
                raw = (folder / f"answer-{i}.json").read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), row["answer_sha256"])
                self.assertEqual(grade(raw), json.loads((folder / f"grading-{i}.json").read_bytes()))

    def test_no_media(self):
        answer = {"sheets": ["0" * 4096] * 64}
        result = grade(json.dumps(answer).encode())
        self.assertTrue(result["valid"])
        self.assertEqual(result["reward"], 0)

    def test_assets(self):
        for k, panel in GT.items():
            a = np.asarray(Image.open(ROOT / f"environment/assets/{k}.png"))
            expected = 3 * panel.repeat(8, axis=0).repeat(8, axis=1)
            self.assertTrue(np.array_equal(a, expected))
        self.assertEqual(sum(t.size for t in GT.values()), 36672)

    def test_witness_and_flip(self):
        witness = solve()
        report = grade(json.dumps(witness).encode())
        self.assertEqual(report["reward"], 1)
        self.assertEqual(report["material"], 72818)
        s = witness["sheets"][-1]
        witness["sheets"][-1] = s[:-1] + ("1" if s[-1] == "0" else "0")
        report = grade(json.dumps(witness).encode())
        self.assertEqual(report["reward"], 0)
        self.assertEqual(report["mismatches"], 6)

    def test_axes(self):
        v = np.zeros((64, 64, 64), np.int64)
        v[61, 62, 63] = 1
        for key, rc in zip("ABCDEF", [(62, 63), (61, 63), (61, 62), (61, 125), (62, 124), (63, 123)]):
            self.assertEqual(np.argwhere(project(v)[key]).tolist(), [list(rc)])

    def test_reject(self):
        good = solve()
        raw = json.dumps(good).encode()
        for bad in [
            b"\xff",
            b"{}",
            b"[]",
            b"",
            b"\xef\xbb\xbf" + raw,
            b" " * LIMIT + raw,
            b'{"sheets":0,' + raw[1:],
        ]:
            self.assertFalse(grade(bad)["valid"])
        for item in [True, None, 0, [], {}, 1.0, "0" * 4095, "2" * 4096, "0" * 4096 + "\n"]:
            good["sheets"][7] = item
            self.assertFalse(grade(json.dumps(good).encode())["valid"])
