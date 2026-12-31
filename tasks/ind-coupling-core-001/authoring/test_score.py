import json, sys, unittest
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
from solve import solve, catalog, orientation_table
from evaluate import GT, LIMIT, grade, world, count


class Couplings(unittest.TestCase):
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
        answer = {"core": [[i, 0, 2] for i in range(1000)]}
        result = grade(json.dumps(answer).encode())
        self.assertTrue(result["valid"])
        self.assertEqual(result["reward"], 0)

    @classmethod
    def setUpClass(cls):
        cls.poses = solve(ROOT / "environment/assets")["core"]

    def test_witness(self):
        self.assertEqual(grade(json.dumps({"core": self.poses}).encode())["reward"], 1)
        # A whole-core turn must also pass.
        rot = [2, 3, 1, 0, 4, 5]
        pose = np.rot90(np.asarray(self.poses).reshape(10, 10, 10, 3), -1, axes=(1, 2)).reshape(-1, 3)
        alt = [[int(i), rot[u], rot[v]] for i, u, v in pose]
        self.assertEqual(grade(json.dumps({"core": alt}).encode())["reward"], 1)

    def test_catalog(self):
        self.assertTrue(np.array_equal(GT, catalog(ROOT / "environment/assets")))
        self.assertEqual(GT.tolist(), sorted(GT.tolist()))
        self.assertEqual(int((GT == 0).sum()), 600)
        for n in range(1, 7):
            self.assertEqual(int((GT == n).sum()), int((GT == -n).sum()))

    def test_rotations(self):
        poses = orientation_table()
        self.assertEqual(len({tuple(p) for _, _, p in poses}), 24)
        for u, v, perm in poses:
            self.assertTrue(
                np.array_equal(world([[i, u, v] for i in range(1000)]).reshape(-1, 6), GT[:, perm])
            )

    def test_interfaces(self):
        a = np.zeros((10, 10, 10, 6), int)
        self.assertEqual(count(a), ([900] * 3, [0] * 3))
        self.assertEqual(count(a + 1), ([900] * 3, [200] * 3))
        a[..., :] = [1, -1, 1, -1, 1, -1]
        self.assertEqual(count(a), ([0] * 3, [200] * 3))
        a[4, 4, 4, 0] = 2
        self.assertEqual(count(a)[0], [1, 0, 0])

    def test_invalid(self):
        raw = json.dumps({"core": self.poses}).encode()
        for item in [
            b"",
            b"\xff",
            b"{}",
            b"\xef\xbb\xbf" + raw,
            b" " * LIMIT + raw,
            b'{"core":[],' + raw[1:],
        ]:
            self.assertFalse(grade(item)["valid"])
        for row in (
            [1, 0, 1],
            [1, 0, 0],
            [-1, 0, 2],
            [2, 4, 6],
            [0, 0.0, 2],
            [True, 0, 2],
            [1, "0", 2],
            self.poses[1],
        ):
            data = json.dumps({"core": [row] + self.poses[1:]}).encode()
            self.assertFalse(grade(data)["valid"])
