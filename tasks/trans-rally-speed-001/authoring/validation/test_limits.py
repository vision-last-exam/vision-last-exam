"""Exercise the inclusive 5% relative error limit through the actual shell verifier."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]
FIELD = "speeds_kmh"


class TestLimits(unittest.TestCase):
    def test_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            log = work / "logs"
            env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(log), VLE_PYTHON=sys.executable)
            answer = work / "answer.json"

            def check(expected):
                subprocess.run(["bash", TASK / "tests/test.sh"], env=env, check=True, stdout=subprocess.PIPE)
                self.assertEqual((log / "reward.txt").read_text().strip(), str(expected))
                self.assertEqual(json.loads((log / "report.json").read_text())["reward"], expected)

            check(0)
            subprocess.run(["bash", TASK / "solution/solve.sh"], env=env, check=True)
            check(1)
            values = json.loads(answer.read_text())[FIELD]
            key = next(iter(values))
            ref = Decimal(str(values[key]))
            tolerance = ref * Decimal("0.05")
            # Write a numeric JSON token without a round trip through binary float.
            template = json.dumps({FIELD: {**values, key: "probe"}})
            for sign in (-1, 1):
                for delta in ("-0.00001", "0", "0.00001", "1e-18"):
                    probe = ref + sign * (tolerance + Decimal(delta))
                    with self.subTest(value=probe):
                        answer.write_text(template.replace('"probe"', str(probe)))
                        check(int(Decimal(delta) <= 0))

            answer.write_text(template.replace('"probe"', "1" + "0" * 320))
            check(0)


if __name__ == "__main__":
    unittest.main()
