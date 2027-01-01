"""Run in the task root. The oracle sees a temporary copy of the challenge inputs."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from text_only import guesses


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    work = folder / "workspace"
    shutil.copytree("environment/assets", work)
    answer = work / "answer.json"
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=tmp)

    def check(label, expected):
        subprocess.run(["bash", "tests/test.sh"], check=True, env=env)
        assert int((folder / "reward.txt").read_text()) == expected, label
        assert json.loads((folder / "report.json").read_text())["reward"] == expected
        print(label, expected)

    check("missing", 0)
    subprocess.run(["bash", "solution/solve.sh"], check=True, env=env)
    check("reference replay", 1)
    correct = json.loads(answer.read_text())
    (key,) = correct
    rows = correct[key]
    for label, content in [
        ("blank", b""),
        ("malformed", b"{"),
        ("invalid encoding", b"\xff"),
        ("deep", b"[" * 1500 + b"]" * 1500),
        ("bad type", b"null"),
        ("duplicate", ('{"' + key + '":[],' + json.dumps(correct)[1:]).encode()),
        ("oversize", b" " * 65537 + json.dumps(correct).encode()),
        ("extra key", json.dumps(dict(correct, extra=True)).encode()),
        ("truncated", json.dumps({key: rows[:-1]}).encode()),
        ("extra row", json.dumps({key: rows + [rows[0]]}).encode()),
        ("reversed", json.dumps({key: rows[::-1]}).encode()),
        ("constant", json.dumps({key: [rows[0]] * len(rows)}).encode()),
        ("zeros", json.dumps({key: [[0] * len(r) for r in rows]}).encode()),
    ]:
        answer.write_bytes(content)
        check(label, 0)
    for j, value in enumerate(rows[0]):
        for bad in (True, float(value), str(value), None, value + 1, value - 1):
            row = rows[0].copy()
            row[j] = bad
            answer.write_text(json.dumps({key: [row] + rows[1:]}))
            check(f"column {j} altered to {bad!r}", 0)
    # The byte limit is inclusive. Reject ambiguous or non-integer JSON.
    correct_bytes = json.dumps(correct).encode()
    for size in [65536, 65537]:
        answer.write_bytes(correct_bytes.ljust(size))
        check("bytes " + str(size), int(size == 65536))
    for token in (
        "NaN",
        "Infinity",
        "-Infinity",
        "1e400",
        "0.0",
        "false",
        "null",
        "1" * 5500,
    ):
        # Start with a valid object and replace just the first integer.
        j = correct_bytes.index(b"[[") + 2
        k = min(
            i
            for i in [correct_bytes.find(b",", j), correct_bytes.find(b"]", j)]
            if i > j
        )
        answer.write_bytes(correct_bytes[:j] + token.encode() + correct_bytes[k:])
        check("invalid number " + token[:12], 0)
    distinct = next(i for i, row in enumerate(rows) if row != rows[0])
    shuffled = rows.copy()
    shuffled[0], shuffled[distinct] = shuffled[distinct], shuffled[0]
    for label, bad in [
        ("duplicate equal", b"{" + correct_bytes[1:-1] + b"," + correct_bytes[1:]),
        ("padded key", json.dumps({key: rows, " " + key + " ": rows}).encode()),
        ("missing key", b"{}"),
        ("object row", json.dumps({key: [{}] + rows[1:]}).encode()),
        ("array root", json.dumps(rows).encode()),
        ("short row", json.dumps({key: [rows[0][:-1]] + rows[1:]}).encode()),
        ("long row", json.dumps({key: [rows[0] + [0]] + rows[1:]}).encode()),
        ("trailing object", correct_bytes + b"{}"),
        ("duplicate item", json.dumps({key: [rows[distinct]] + rows[1:]}).encode()),
        ("swapped items", json.dumps({key: shuffled}).encode()),
    ]:
        answer.write_bytes(bad)
        check(label, 0)

    for label, baseline in guesses(Path("instruction.md").read_text()):
        assert list(baseline) == [key]
        assert [len(r) for r in baseline[key]] == [len(r) for r in rows]
        assert all(type(v) is int for r in baseline[key] for v in r)
        answer.write_text(json.dumps(baseline))
        check(label, 0)

    for i, row in enumerate(rows):

        def submit_variant(tag, new):
            altered = rows.copy()
            altered[i] = new
            answer.write_text(json.dumps({key: altered}))
            check(f"clip {i + 1} {tag}", 0)

        log_id, interval, x, y, z = row
        submit_variant("other direction", [log_id, -interval, x, y, z])
        submit_variant("other interval", [log_id, 3 - abs(interval), x, y, z])
        submit_variant("reflected corner", [log_id, interval, y, x, z])
        submit_variant("rotated valid corner", [log_id, interval, y, z, x])

    for trial in sorted(Path("authoring/frontier").glob("trial-*")):
        prediction = trial / "answer.json"
        log = json.loads((trial / "result.json").read_text())
        assert log["model"] == "gpt-6.3-astra" and log["effort"] == "xhigh"
        assert (
            log["rc"] == 0 and log["input_intact"] and log.get("recorder_intact", True)
        )
        assert not log["web_search"] and log["solver_network"] is False
        assert log["time"] <= 7200
        assert log["instruction_sha256"] == digest("instruction.md")
        # Preserve the hashes of first scoring. Repeat the two evaluations
        # below using the current, independently checked interval grader.
        revision = json.loads(Path("authoring/grading.json").read_text())
        assert log["grader_sha256"] == revision["first_scoring"]
        assert digest("tests/evaluate.py") == revision["current_grader"]
        assert log["input_sha256"] == digest("environment/assets/input.mp4")
        if "recorder_sha256" in log:
            assert log["recorder_sha256"] == digest("environment/assets/recorder.json")
        assert log["gt_sha256"] == digest("tests/gt.json")
        assert log["answer_sha256"] == digest(prediction)
        shutil.copyfile(prediction, answer)
        check(trial.name, log["reward"])
        pred = json.loads(answer.read_bytes())
        assert list(pred) == [key]
        assert [len(r) for r in pred[key]] == [len(r) for r in rows]
        assert all(type(x) is int for r in pred[key] for x in r)
        bad = [
            j + 1
            for j, (a, b) in enumerate(zip(rows, pred[key], strict=True))
            if a != b
        ]
        assert bad == log["wrong_rows_one_based"]
        assert log["correct"] == len(rows) - len(bad)
