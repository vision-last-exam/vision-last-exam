"""Run python3 authoring/test_tolerance.py to exercise the submitted verifier."""

from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


TESTS = Path(__file__).resolve().parents[1] / "tests"
REFERENCE = TESTS / "gt.json"
ORIGIN = json.loads(REFERENCE.read_text(), parse_float=Decimal)["span"]


def offset(dx, dy, dz):
    coords = [str(x + Decimal(d)) for x, d in zip(ORIGIN, (dx, dy, dz))]
    return '{"span":[' + ",".join(coords) + "]}"


class SpanTest(unittest.TestCase):
    def check_reward(self, answer, expected):
        with TemporaryDirectory() as d:
            attempt = Path(d) / "answer.json"
            score = Path(d) / "reward.txt"
            report = Path(d) / "report.json"
            attempt.write_text(answer, encoding="utf-8")
            subprocess.run(
                [sys.executable, "-I", "-B", TESTS / "evaluate.py",
                 attempt, REFERENCE, score, report],
                check=True,
            )
            self.assertEqual(score.read_text().strip(), str(expected))
            self.assertEqual(json.loads(report.read_text())["reward"], expected)

    def test_vertex_centroids_from_review_708(self):
        self.check_reward('{"span":[-118.10430,291.81385,130.95304]}', 0)

    def test_reconstruction(self):
        self.check_reward('{"span":[-121.06164,284.86271,138.23356]}', 1)

    def test_euclidean_boundary(self):
        for delta, reward in [
            ((0, 0, 0), 1),
            ((0, 0, "-4.99999"), 1),
            ((0, 0, -5), 1),
            ((0, 0, "-5.00001"), 0),
            ((3, -4, 0), 1),
            ((3, -4, "0.00001"), 0),
            ((3, 3, 3), 0),
        ]:
            with self.subTest(delta=delta):
                self.check_reward(offset(*delta), reward)

    def test_invalid_json(self):
        self.check_reward('{"span":[', 0)


if __name__ == "__main__":
    unittest.main()
