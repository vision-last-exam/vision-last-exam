import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
GT = HERE / "ground_truth.json"
SIGNALS = json.loads(GT.read_text(encoding="utf-8"))["signals"]
METRICS = ("mean_snr_db", "min_snr_db", "min_lead_snr_db")


def half_sample_shift(samples):
    indices = np.arange(len(samples))
    return np.sinc(indices[:, None] - indices[None, :] - 0.5) @ samples


class EvaluateRegression(unittest.TestCase):
    def evaluate(self, raw, expected_reward):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            answer, reward, report = root / "answer.json", root / "reward.txt", root / "report.json"
            answer.write_text(raw, encoding="utf-8")
            subprocess.run([sys.executable, HERE / "evaluate.py", answer, GT, reward, report], check=True)
            self.assertEqual(reward.read_text().strip(), str(expected_reward))
            result = json.loads(report.read_text())
            self.assertEqual(result["reward"], expected_reward)
            return result

    def score(self, transform):
        signals = {
            record: {lead: transform(np.asarray(samples)).tolist() for lead, samples in leads.items()}
            for record, leads in SIGNALS.items()
        }
        result = self.evaluate(json.dumps({"signals": signals}), 1)
        self.assertEqual(result["passed_records"], 12)
        return tuple(result[key] for key in METRICS)

    def test_fractional_shift_with_dc(self):
        baseline = self.score(half_sample_shift)
        for offset in (1.0, -2.5):
            with self.subTest(offset=offset):
                scores = self.score(lambda samples: half_sample_shift(samples) + offset)
                np.testing.assert_allclose(scores, baseline, rtol=0, atol=1e-6)

    def test_exact_gt(self):
        self.assertEqual(self.score(lambda samples: samples), (60.0, 60.0, 60.0))

    def test_integer_shift_with_dc(self):
        self.assertEqual(self.score(lambda samples: np.roll(samples, 3) + 1.0), (60.0, 60.0, 60.0))

    def test_malformed_inputs(self):
        raw = json.dumps({"signals": SIGNALS})
        duplicate = '{"signals": {}, ' + raw[1:]
        self.assertEqual(self.evaluate(duplicate, 0)["status"], "invalid_json")
        for value, status in ((10**400, "sample_out_of_range"), (float("nan"), "invalid_sample_value")):
            with self.subTest(status=status):
                data = json.loads(raw)
                data["signals"]["ecg_01"]["I"][0] = value
                self.assertEqual(self.evaluate(json.dumps(data), 0)["status"], status)


if __name__ == "__main__":
    unittest.main()
