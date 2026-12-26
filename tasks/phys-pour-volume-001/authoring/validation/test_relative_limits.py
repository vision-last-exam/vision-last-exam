"""Run with Python 3.11+ from any directory. No media or network required."""
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[2]
GT = json.loads((TASK / "tests/gt.json").read_text(), parse_float=Decimal)["pours_g"]


def submission(changes):
    # Preserve the submitted decimal tokens, including sub-float differences.
    fields = [f'"{key}":{changes.get(key, value)}' for key, value in GT.items()]
    return '{"pours_g":{' + ",".join(fields) + "}}"


class RelativeLimits(unittest.TestCase):
    def check_reward(self, raw, expected):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            env = dict(
                os.environ,
                VLE_WORKSPACE_DIR=tmp,
                VLE_LOG_DIR=tmp,
                VLE_PYTHON=sys.executable,
            )
            if raw == "oracle":
                subprocess.run(
                    ["bash", TASK / "solution/solve.sh"], cwd=tmp, env=env, check=True
                )
            elif raw is not None:
                (folder / "answer.json").write_text(raw)
            run = subprocess.run(
                ["bash", TASK / "tests/test.sh"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual((folder / "reward.txt").read_text().strip(), str(expected))
            report = json.loads(
                (folder / "report.json").read_text(), parse_constant=self.fail
            )
            self.assertEqual(report["reward"], expected)
            self.assertEqual(report["passed"], bool(expected))

    def test_oracle_and_missing(self):
        self.check_reward("oracle", 1)
        self.check_reward(None, 0)

    def test_each_pour_both_directions(self):
        for key, mass in GT.items():
            for sign in (-1, 1):
                edge = mass * (1 + sign * Decimal("0.15"))
                for step in ("-0.001", "0", "0.001", "1e-18"):
                    with self.subTest(key=key, sign=sign, step=step):
                        value = edge + sign * Decimal(step)
                        self.check_reward(
                            submission({key: value}), int(Decimal(step) <= 0)
                        )

    def test_mean_independent_of_maximum(self):
        for sign in (-1, 1):
            for rates in (["0.10"] * 6, ["0.12", "0.08"] * 3, ["0.12", "-0.08"] * 3):
                for step in ("-0.001", "0", "0.001", "1e-18"):
                    with self.subTest(sign=sign, rates=rates, step=step):
                        values = {
                            k: v * (1 + sign * Decimal(r))
                            for (k, v), r in zip(GT.items(), rates)
                        }
                        values["1"] += sign * Decimal(step)
                        self.check_reward(submission(values), int(Decimal(step) <= 0))

    def test_extreme_and_invalid_inputs(self):
        for literal in (
            "1" + "0" * 320,
            "1e10000",
            "1e-100000000",
            "true",
            '"105.1"',
            "null",
            "-1",
        ):
            with self.subTest(value=literal):
                self.check_reward(submission({"1": literal}), 0)
        for large in ("1e308", str(sys.float_info.max)):
            with self.subTest(all_six=large):
                self.check_reward(submission(dict.fromkeys(GT, large)), 0)
        self.check_reward(submission({"1": "120865e-3"}), 1)


if __name__ == "__main__":
    unittest.main()
