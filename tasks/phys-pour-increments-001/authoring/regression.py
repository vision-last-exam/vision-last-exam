"""Run the submitted test.sh against real IDs and adversarial numeric inputs."""

import json
import math
import os
import runpy
import subprocess
import sys
import tempfile
from decimal import Decimal, localcontext
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1] / "tests"
TOL = Decimal(str(runpy.run_path(str(TESTS / "evaluate.py"))["TOLERANCE"]))


def payload(values):
    # Values are unquoted JSON tokens, including intentionally invalid ones.
    return (
        "{" + ",".join(json.dumps(k) + ":" + str(v) for k, v in values.items()) + "}"
    ).encode()


def malformed(gt):
    raw = payload(gt)
    yield from (
        b"",
        b"{",
        b"null",
        b"[]",
        b"{}",
        b"1",
        b"true",
        b"\xff",
        b"[" * 2000 + b"]" * 2000,
    )
    yield raw.ljust(65537)
    yield raw + b"{}"
    yield raw.decode().encode("utf-16")
    yield payload({k: v for k, v in gt.items() if k != "q00"})
    for key in ("extra", "q00", r"q0\u0030", " q00", "q00 "):
        yield ('{"' + key + '":0,').encode() + raw[1:]
    for key in (" q00", "q00 ", "Q00", "q0"):
        yield raw.replace(b'"q00"', json.dumps(key).encode())
    for token in (
        "true",
        "false",
        "null",
        "NaN",
        "Infinity",
        "-Infinity",
        '"1"',
        "[]",
        "{}",
        '{"a":1,"a":2}',
        "1.0.0",
        "01",
        "-0.01",
        "-1e-999",
        "1000." + "0" * 5000 + "1",
        "1001",
        "1e999",
        "1e" + "9" * 5000,
        "-1e-" + "9" * 5000,
        "1" * 5000,
    ):
        yield payload(dict(gt, q00=token))


def exercise(directory):
    env = dict(
        os.environ,
        VLE_WORKSPACE_DIR=str(directory),
        VLE_LOG_DIR=str(directory),
        VLE_PYTHON=sys.executable,
    )
    gt = json.loads(
        (TESTS / "gt.json").read_text(), parse_float=Decimal, parse_int=Decimal
    )
    n = len(gt)
    answer = directory / "answer.json"
    report = directory / "report.json"
    reward = directory / "reward.txt"
    count = 0

    def check(raw=None, hits=None):
        nonlocal count
        if raw is not None:
            answer.write_bytes(raw)
        subprocess.run(
            ["bash", str(TESTS / "test.sh")], check=True, timeout=10, env=env
        )
        count += 1
        data = json.loads(report.read_text())
        assert data["valid_format"] == (hits is not None), count
        score = int(hits == n)
        assert data["reward"] == score and reward.read_text() == f"{score}\n", count
        assert data["correct_points"] == (hits or 0) and data["total_points"] == n, (
            count
        )
        assert data["continuous_score"] == (hits or 0) / n, count
        if hits is not None:
            assert data["items"].keys() == gt.keys()
            assert math.isfinite(data["max_abs_error_ml"])
            assert math.isfinite(data["mean_abs_error_ml"])
        else:
            assert data["items"] == {}
        assert not (directory / "reward.json").exists()
        reward.unlink()
        report.unlink()
        return data["items"]

    check()
    answer.mkdir()
    check()
    answer.rmdir()
    answer.symlink_to(TESTS / "gt.json")
    check()
    answer.unlink()
    os.mkfifo(answer)
    check()
    answer.unlink()
    for raw in malformed(gt):
        check(raw)
    check(payload(gt), n)
    check(payload(dict(reversed(list(gt.items())))), n)
    check(payload(gt).ljust(65536), n)

    for token, expected in (
        ("0", 0),
        ("-0", 0),
        ("0e" + "9" * 5000, 0),
        ("1e-" + "9" * 5000, 0),
        ("1e3", 1000),
    ):
        hits = n - int(abs(gt["q00"] - expected) > TOL)
        check(payload(dict(gt, q00=token)), hits)

    with localcontext() as ctx:
        ctx.prec = 5500
        for name, target in gt.items():
            for sign in (-1, 1):
                center = target + sign * TOL
                for step in (Decimal(0), Decimal("1e-50"), Decimal("-1e-50")):
                    value = center + sign * step
                    if not 0 <= value <= 1000:
                        continue
                    items = check(payload(dict(gt, **{name: value})), n - int(step > 0))
                    assert items[name]["within_tolerance"] == (step <= 0)
                    assert items[name]["at_boundary"] == (step == 0)
            direction = 1 if target < 500 else -1
            x = target + direction * (TOL + Decimal("1e-5000"))
            check(payload(dict(gt, **{name: x})), n - 1)
    return count


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        print("Verifier cases passed:", exercise(Path(temp)))
