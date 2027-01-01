"""Black-box checks of the verifier including decimal acceptance edges."""

import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path

task = Path(__file__).resolve().parents[1]
tests = task / "tests"
gt = json.loads((tests / "gt.json").read_text(), parse_float=D, parse_int=D)
s, a = gt["start_seconds"], gt["last_apex_seconds"]
assert gt["start_min"] == s - D("1.1") and gt["start_max"] == s + D("1.1")
assert gt["apex_min"] == a - D("0.1") and gt["apex_max"] == a + D("0.1")
assert gt["max_start"] + gt["duration"] == gt["reference_duration"]


def data(start=s, apex=a):
    return (
        '{"start_seconds": ' + str(start) + ', "last_apex_seconds": ' + str(apex) + "}"
    )


tiny = D("0.000000000000000001")
valid = [
    data(),
    data(s + D("1.1")),
    data(s, a + D("0.1")),
    data(s, a - D("0.1")),
    data(s + D("1.1") - tiny, a - D(".1") + tiny),
    data(str(s * 10) + "e-1"),
]
invalid = [
    None,
    "",
    "{}",
    "[]",
    "NaN",
    "null",
    data(-1),
    data("true"),
    data("null"),
    data('"0"'),
    data('"' + str(s) + '"'),
    data(s, "false"),
    data("NaN"),
    data("Infinity"),
    data("-Infinity"),
    data("1e10000000"),
    data("1e-888888"),
    data("[]"),
    data(s, "{}"),
    data(s, a + D("0.1") + tiny),
    data(s, a - D("0.1") - tiny),
    data(s + D("1.1") + tiny),
    data(s - D("1.1") - tiny),
    data()[:-1] + ',"extra":1}',
    data()[:-1] + ',"start_seconds":1}',
    data()[:-1] + '," start_seconds ":1}',
    data().replace("start_seconds", " start_seconds"),
    data()[:-1] + ',"last_apex_seconds":1}',
    '{"start_seconds": 1}',
    '{"last_apex_seconds": 1}',
    data() + "{}",
    b"\xff",
    data(gt["max_start"] + 1),
    data("1.0", "4.0"),
    data(s, a + D(".1000000000000000000001")),
]
# Test the half-open end explicitly when both values otherwise fall within tolerance.
end = a - gt["duration"]
if gt["start_min"] <= end <= gt["start_max"]:
    invalid.append(data(s - D("1.1")))
    invalid.append(data(end, a))
    valid.append(data(end + tiny, a))
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    pred, reward, report = [
        folder / n for n in ("answer.json", "reward.txt", "report.json")
    ]
    for desired, samples in [(0, invalid), (1, valid)]:
        for blob in samples:
            for p in (pred, reward, report):
                p.unlink(missing_ok=True)
            if blob is not None:
                pred.write_bytes(blob if isinstance(blob, bytes) else blob.encode())
            subprocess.run(
                [
                    sys.executable,
                    str(tests / "evaluate.py"),
                    "--gt",
                    str(tests / "gt.json"),
                    "--pred",
                    str(pred),
                    "--reward",
                    str(reward),
                    "--report",
                    str(report),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                timeout=20,
            )
            assert reward.read_text().strip() == str(desired), (
                blob,
                report.read_text(),
            )
            assert json.loads(report.read_text())["reward"] == desired
print(
    f"PASS: {len(valid)} accepted, {len(invalid)} rejected, all processes exited normally"
)
