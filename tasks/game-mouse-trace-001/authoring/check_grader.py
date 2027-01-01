"""Exercise the command-line verifier with synthetic tracks and malformed submissions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


GRADER = Path(__file__).resolve().parents[1] / "tests" / "evaluate.py"


def run(folder, truth, answer, expected, invalid=False):
    folder.mkdir()
    gt = folder / "gt.json"
    pred = folder / "answer.json"
    score = folder / "reward.txt"
    log = folder / "report.json"
    gt.write_text(json.dumps(truth), encoding="utf-8")
    if answer is not None:
        pred.write_bytes(answer if isinstance(answer, bytes) else json.dumps(answer).encode())
    subprocess.run([sys.executable, "-I", "-B", GRADER, "--gt", gt, "--pred", pred,
                    "--reward", score, "--report", log], check=True, timeout=15)
    report = json.loads(log.read_text(encoding="utf-8"))
    assert score.read_text().strip() == str(expected), (folder.name, report)
    assert type(report["reward"]) is int and report["reward"] == expected
    if invalid:
        assert report == {"reward": 0, "invalid": True}, folder.name
    else:
        assert set(report["tracks"]) == set(truth)
        fields = {"position", "change", "vertical_position", "vertical_change"}
        assert all(set(s) == fields for s in report["tracks"].values())
    return report


def check(root):
    z = [0, 0]
    ref = {"a": [z, [2, 0]], "b": [z, [0, 2]]}
    run(root / "perfect", ref, dict(reversed(list(ref.items()))), 1)
    run(root / "stationary", ref, {"a": [z, z], "b": [z, z]}, 0)
    sweep = {"a": [z, [100, 1], [200, 2]]}
    run(root / "no-y", sweep, {"a": [z, [100, 0], [200, 0]]}, 0)
    run(root / "bad-y-motion", sweep, {"a": [z, [100, 2], [200, 0]]}, 0)
    run(root / "bad-y-position", sweep, {"a": [z, [100, -2], [200, 1]]}, 0)
    half = {"a": [z, [1, 0]], "b": [z, [0, 1]]}
    assert run(root / "exact-position", ref, half, 1)["mean_position"] == 0.80
    half["a"][1][0] -= 1e-10
    run(root / "short-position", ref, half, 0)

    # The increment dot product is 26 and the total squared norm is 80.
    fixed = {"c": [z, [3, 2], [6, 4], [6, 4], [6, 4]]}
    bent = {"c": [z, [5, -1], [6, 4], [7, 4], [6, 4]]}
    assert run(root / "exact-change", fixed, bent, 1)["mean_change"] == 0.65
    bent["c"][3][0] += 1e-10
    run(root / "short-change", fixed, bent, 0)

    many = {str(i): [z, [13, 5]] for i in range(6)}
    run(root / "extra-key", many, dict(many, extra=[z, z]), 0, invalid=True)
    result = run(root / "nonpositive", many, {**many, "0": [z, z]}, 0)
    assert result["mean_position"] > 0.8 and result["mean_change"] > 0.65
    run(root / "limit", {"x": [z, [1000000, -1000000]]},
        {"x": [z, [1000000, -1000000]]}, 1)

    encoded = json.dumps(ref).encode()
    cases = [
        None, b"", b"null", [], {}, b"\xff", encoded[:-1], encoded + b" " * 262144,
        b'{"a":null,' + encoded[1:], b'{" a ":null,' + encoded[1:],
        b'{"\\ud800":null,' + encoded[1:], {"a": ref["a"]},
        dict(ref, a=None), dict(ref, a=[z]), dict(ref, a=[z, z, z]),
        dict(ref, a=[[1, 0], [2, 0]]), dict(ref, a=[z, [2]]),
        dict(ref, a=[z, [2, 0, 0]]), dict(ref, a=[z, ["2", 0]]),
        dict(ref, a=[z, [2, False]]), dict(ref, a=[z, [2, None]]),
        dict(ref, a=[z, [2, 1000001]]), dict(ref, a=[z, [2, -1000001]]),
    ]
    for token in (b"NaN", b"Infinity", b"-Infinity", b"1e9999", b"9" * 6000):
        cases.append(encoded.replace(b"2", token, 1))
    for i, value in enumerate(cases):
        run(root / str(i), ref, value, 0, invalid=True)
    print("PASS: exact boundaries, negatives, strict JSON and malformed inputs")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        check(Path(temp))
