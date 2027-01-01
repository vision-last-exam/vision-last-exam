"""Exercise the actual verifier with malformed inputs and every single-switch mutation."""

import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
truth = (root / "tests/gt.json").read_bytes()
strokes = json.loads(truth)["strokes"]


def dump(a):
    return json.dumps({"strokes": a}).encode()


with tempfile.TemporaryDirectory() as folder:
    ws = Path(folder)
    answer = ws / "answer.json"
    reward = ws / "reward.txt"
    report = ws / "report.json"

    def trial(data, expected):
        for f in [answer, reward, report]:
            f.unlink(missing_ok=True)
        if data == "link":
            answer.symlink_to(root / "tests/gt.json")
        elif data is not None:
            answer.write_bytes(data)
        subprocess.run(
            ["bash", str(root / "tests/test.sh")],
            check=True,
            timeout=10,
            env=dict(os.environ, VLE_WORKSPACE_DIR=folder, VLE_LOG_DIR=folder),
        )
        assert reward.read_bytes() == str(expected).encode() + b"\n"
        result = json.loads(report.read_bytes())
        assert result["reward"] == expected
        return result

    trial(truth, 1)
    bad = [
        None,
        "link",
        b"",
        b"\xff",
        b"\xe2\x82",
        b"null",
        b"{}",
        b"[]",
        b'{"strokes":',
        truth + b" " * 4096,
        b"[" * 2000 + b"]" * 2000,
        dump(strokes[:3]),
        dump(strokes + ["00"]),
        dump([strokes[0][1:], *strokes[1:]]),
        b'{"strokes":null,' + dump(strokes)[1:],
        b'{" strokes":null,' + dump(strokes)[1:],
        dump(list(reversed(strokes))),
    ]
    for value in [
        True,
        {},
        [],
        None,
        3.0,
        float("nan"),
        float("inf"),
        float("-inf"),
        "",
        "\ud800",
        "1" * 66,
        "１" * 30,
        "a" * 30,
        "0" * 6,
    ]:
        bad.extend([dump(value), dump([value, *strokes[1:]])])
    for payload in bad:
        trial(payload, 0)
    for i, row in enumerate(strokes):
        for j, c in enumerate(row):
            clone = strokes.copy()
            clone[i] = row[:j] + str((int(c) + 1) % 10) + row[j + 1 :]
            r = trial(dump(clone), 0)
            assert [
                r["correct_switches"],
                r["correct_edges"],
                r["correct_pulses"],
                r["correct_returns"],
            ] == [161, 53, 26, 3]
    print("PASS reference,", len(bad), "negative cases and 162 one-switch mutations")
