"""Validate the answer schema and scoring boundaries independently of the vision model."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import metrics, read  # noqa: E402
from text_only import guesses  # noqa: E402


def enc(x):
    return json.dumps(x, separators=(",", ":")).encode()


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def summarize(label, rows, truth):
    report = metrics(rows, truth)
    poor = [t["take"] for t in report["takes"] if not t["local_ok"]]
    drifts = [
        [t["take"], side]
        for t in report["takes"]
        for side, arm in zip(("L", "R"), t["arms"])
        if not arm["drift_ok"]
    ]
    print(
        label,
        "paired",
        report["paired"],
        "of",
        report["total"],
        "bad takes",
        poor,
        "drifts",
        drifts,
        "reward",
        report["reward"],
        flush=True,
    )
    return report, poor, drifts


def boundaries():
    # Synthetic zero-motion records test inclusive thresholds, per-take
    # eligibility, pairwise accuracy and the maximum *prefix* error.
    def fixture(n=10):
        return dict(path=[[0] * 6 for _ in range(20 * n)], blocks=[n] * 20)

    f = fixture(20)
    for offset in [25, 26]:
        mixed = [[offset, 0, 0, 0, 0, 0] for _ in f["path"]]
        assert metrics(mixed, f)["reward"] == int(offset == 25)
    mixed = [[0, 0, 0, 26 if i % 20 < 2 else 0, 0, 0] for i, _ in enumerate(f["path"])]
    assert metrics(mixed, f)["reward"] == 1
    mixed[2][3] = 26
    assert metrics(mixed, f)["reward"] == 0
    mixed = [[26 if i < 5 else 0, 0, 0, 0, 0, 0] for i, _ in enumerate(f["path"])]
    assert metrics(mixed, f)["reward"] == 1
    mixed[5][0] = 26
    assert metrics(mixed, f)["reward"] == 0
    # All positions are within tolerance in both versions.
    mixed = [
        [25 if i in (1, 3, 5, 7, 9) else 0, 0, 0, 0, 0, 0]
        for i, _ in enumerate(f["path"])
    ]
    assert metrics(mixed, f)["reward"] == 1
    mixed[11][0] = 1
    assert metrics(mixed, f)["reward"] == 0
    f = fixture(200)
    for t in range(1, 11, 2):
        f["path"][100 + t][0] = 25
    f["path"][115][0] = 1
    y = [v.copy() for v in f["path"]]
    y[:100] = f["path"][100:200]
    y[100:200] = [[0] * 6 for _ in range(100)]
    # Identical final distance cannot repair the 252 mm error at mid-take.
    assert metrics(y, f)["reward"] == 0
    f = fixture(200)
    for t in range(1, 101, 2):
        f["path"][t][0] = 60
    y = [v.copy() for v in f["path"]]
    for t in range(1, 101, 2):
        y[t][0] = 63
    assert metrics(y, f)["reward"] == 1
    y[1][0] = 64
    assert metrics(y, f)["reward"] == 0
    print(
        "inclusive 25 mm, overall 90%, local 75%, 250 mm, 5%, prefix and reset checks passed"
    )


def check(skip_vision=False):
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    data = ROOT / "environment/assets"
    records = json.loads((data / "recorder.json").read_text())
    canonical = enc({"path": gt["path"]})
    boundaries()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        ws = folder / "workspace"
        ws.mkdir()
        logs = folder / "logs"
        logs.mkdir()
        answer = ws / "answer.json"

        def grade(label, content, expected):
            for x in ["reward.txt", "report.json"]:
                (logs / x).unlink(missing_ok=True)
            answer.unlink(missing_ok=True)
            if content is not None:
                answer.write_bytes(content)
            subprocess.run(
                [sys.executable, "-B", ROOT / "tests/evaluate.py", answer, logs],
                check=True,
                timeout=10,
            )
            assert int((logs / "reward.txt").read_text()) == expected, label
            assert json.loads((logs / "report.json").read_text()) == {
                "reward": expected
            }, label

        grade("exact", canonical, 1)
        grade("limit", canonical.ljust(131072), 1)
        bad = [
            None,
            b"",
            b"not json",
            b"\xff",
            b"null",
            b"[]",
            b"{}",
            b'{"path":null}',
            canonical + b"{}",
            canonical.ljust(131073),
            b"[" * 5000 + b"]" * 5000,
            canonical[:-1] + b',"x":0}',
            canonical[:-1] + b',"path":[]}',
            b'{"path":[],' + canonical[1:],
            b'{"\\u0070ath":[],' + canonical[1:],
        ]
        for v in [
            gt["path"][:-1],
            gt["path"] + [gt["path"][0]],
            gt["path"][::-1],
            gt["path"][:1] * len(gt["path"]),
            [r[:-1] for r in gt["path"]],
            [r + [0] for r in gt["path"]],
        ]:
            bad.append(enc({"path": v}))
        for token in [
            b"true",
            b"false",
            b"1.0",
            b"null",
            b'"1"',
            b"NaN",
            b"Infinity",
            b"-Infinity",
            b"1e400",
            b"{}",
            b"[]",
            b"1001",
            b"-1001",
            b"7" * 7001,
        ]:
            bad.append(b'{"path":[[' + token + b"," + canonical.split(b",", 1)[1])
        for i, v in enumerate(bad):
            grade(f"bad {i}", v, 0)
        print("malformed or wrong rejected", len(bad))
        for name, response in guesses(records):
            grade(name, enc(response), 0)
        print("no-video controls rejected")
        if not skip_vision:
            import shutil

            for z in data.iterdir():
                if z.is_file():
                    shutil.copyfile(z, ws / z.name)
            answer.unlink(missing_ok=True)
            subprocess.run(
                ["bash", ROOT / "solution/solve.sh"],
                env={
                    **os.environ,
                    "VLE_WORKSPACE_DIR": str(ws),
                    "VLE_PYTHON": sys.executable,
                },
                check=True,
                timeout=7200,
            )
            got = answer.read_bytes()
            report, _, _ = summarize("reference", read(answer), gt)
            assert report["reward"] == 1
            grade("reference answer", got, 1)
        for trial in sorted((ROOT / "authoring/frontier").glob("trial-*")):
            f = trial / "answer.json"
            log = json.loads((trial / "result.json").read_text())
            for key, path in [
                ("input", data / "input.mp4"),
                ("recorder", data / "recorder.json"),
                ("grader", ROOT / "tests/evaluate.py"),
                ("gt", ROOT / "tests/gt.json"),
                ("instruction", ROOT / "instruction.md"),
                ("answer", f),
            ]:
                assert sha(path) == log[key + "_sha256"]
            assert log["model"] == "gpt-6.3-astra" and log["effort"] == "xhigh"
            assert (
                log["rc"] == 0
                and log["input_intact"]
                and log["recorder_intact"]
                and log["time"] <= 7200
            )
            assert not log["web_search"] and log["solver_network"] is False
            report, poor, drifts = summarize(trial.name, read(f), gt)
            assert (
                log["correct"] == report["paired"] and log["reward"] == report["reward"]
            )
            assert (
                log["takes_below_position"] == poor
                and log["failed_odometer_takes_and_arms"] == drifts
            )
            grade(trial.name, f.read_bytes(), report["reward"])


if __name__ == "__main__":
    check("--skip-vision" in sys.argv)
