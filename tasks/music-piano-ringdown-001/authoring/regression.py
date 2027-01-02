"""Exercise the actual shell entrypoint, including valid but wrong permutations."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

tests = Path(__file__).resolve().parents[1] / "tests"
truth = json.loads((tests / "gt.json").read_text())
runs = truth["runs"]


def encode(rows):
    return json.dumps({"runs": rows}).encode()


def run(folder):
    path = folder / "answer.json"
    count = 0

    def check(raw=None, points=None):
        nonlocal count
        if raw is not None:
            path.write_bytes(raw)
        for name in ("reward.txt", "report.json"):
            (folder / name).unlink(missing_ok=True)
        subprocess.run(
            ["bash", tests / "test.sh"],
            check=True,
            timeout=120,
            env=dict(
                os.environ,
                VLE_PYTHON=sys.executable,
                VLE_WORKSPACE_DIR=str(folder),
                VLE_LOG_DIR=str(folder),
            ),
        )
        report = json.loads((folder / "report.json").read_text())
        reward = int(points == 288)
        assert (folder / "reward.txt").read_bytes() == f"{reward}\n".encode()
        assert report["valid_format"] == (points is not None)
        assert report["correct_points"] == (points or 0)
        assert (
            report["reward"] == reward
            and report["continuous_score"] == (points or 0) / 288
        )
        count += 1

    check()
    for create in (
        lambda: path.symlink_to(tests / "gt.json"),
        lambda: os.mkfifo(path),
        path.mkdir,
    ):
        create()
        check()
        if path.is_dir():
            path.rmdir()
        else:
            path.unlink()
    ok = encode(runs)
    for raw in [
        b"",
        b"{",
        b"null",
        b"[]",
        b"{}",
        b"\xff",
        ok + b"X",
        ok.ljust(65537),
        b"[" * 4096 + b"]" * 4096,
        b'{"runs":[],' + ok[1:],
        b'{"extra":0,' + ok[1:],
        encode(runs[:-1]),
        encode(runs + runs[:1]),
        b"\xef\xbb\xbf" + ok,
        encode([runs[0][1:]] + runs[1:]),
    ]:
        check(raw)
    first = json.dumps(runs[0][0][0]).encode()
    for bad in (
        b"1.0",
        b"-1",
        b"null",
        b"true",
        b'"1"',
        b"{}",
        b"NaN",
        b"Infinity",
        b"-Infinity",
        b"1e300",
        b"9" * 5000,
    ):
        for row in (b"[" + bad + b",1]", b"[1," + bad + b"]"):
            check(ok.replace(first, row, 1))
    for row in ([], [1], [0, 1], [33, 3], [2, 16], [2, -1], [1, 1, 1], runs[0][1][0]):
        check(ok.replace(first, json.dumps(row).encode(), 1))
    check(ok, 288)
    check(ok.ljust(65536), 288)
    check(encode([[s[::-1] for s in run] for run in runs]), 288)
    for trial in runs:
        for site in trial:
            for event in site:
                event[1] ^= 1
                check(encode(runs), 287)
                event[1] ^= 1
    print(count, "checks passed")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(Path(folder))
