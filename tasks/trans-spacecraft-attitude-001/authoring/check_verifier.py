"""Exercise both valid edge cases and hostile answers through the actual shell entry."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def assess(workspace, logs):
    env = dict(
        os.environ,
        VLE_WORKSPACE_DIR=str(workspace),
        VLE_LOG_DIR=str(logs),
        VLE_PYTHON=sys.executable,
    )
    subprocess.run(
        ["bash", str(ROOT / "tests/test.sh")],
        env=env,
        stdout=subprocess.PIPE,
        check=True,
        timeout=10,
    )
    assert {p.name for p in logs.iterdir()} == {"report.json", "reward.txt"}
    report = json.loads((logs / "report.json").read_text())
    assert (logs / "reward.txt").read_bytes() == f"{report['reward']}\n".encode()
    assert type(report["reward"]) is int and report["reward"] in (0, 1)
    return report


def cases(workspace, logs):
    pred = workspace / "answer.json"
    valid = (ROOT / "tests/gt.json").read_bytes().strip()
    rows = json.loads(valid)["frames"]
    statuses = {}

    def run(label, data, expected=0):
        if data is not None:
            pred.write_bytes(data)
        result = assess(workspace, logs)
        assert result["reward"] == expected, (label, result)
        statuses[label] = result["reward"]

    def encoded(items):
        return json.dumps({"frames": items}, separators=(",", ":")).encode()

    run("oracle", valid, 1)
    run("reverse_record_order", encoded(rows[::-1]))
    run("inclusive_size_limit", valid.ljust(262144), 1)
    run("one_byte_too_many", valid.ljust(262145))
    run("empty", b"")
    run("broken_utf8", valid + b"\xff")
    run("bom", b"\xef\xbb\xbf" + valid)
    run("truncated", valid[:-1])
    run("trailing_object", valid + b"{}")
    run("wrong_container", b"[]")
    run("root_null", b"null")
    run("deep_recursion", b"[" * 8000 + b"]" * 8000)
    run("duplicate_key", b'{"frames":null,' + valid[1:])
    run("escaped_duplicate", b'{"\\u0066rames":null,' + valid[1:])
    run("extra_key", b'{"X":0,' + valid[1:])
    run("missing_key", b"{}")
    run("short", encoded(rows[:-1]))
    run("long", encoded(rows + rows[:1]))
    run("wrong_array_type", encoded({}))
    run("wrong_row_type", encoded([None] + rows[1:]))
    run("wrong_row_length", encoded([{}] + rows[1:]))

    def replace_first(**updates):
        return encoded([{**rows[0], **updates}] + rows[1:])

    def point(v):
        return replace_first(xy=[v] + rows[0]["xy"][1:])

    run("missing_profile", encoded([{"xy": rows[0]["xy"]}] + rows[1:]))
    run("extra_frame_key", replace_first(extra=0))
    run("wrong_profile", replace_first(profile=(rows[0]["profile"] + 1) % 6))
    run("negative_profile", replace_first(profile=-1))
    run("high_profile", replace_first(profile=6))
    run("missing_pair", replace_first(xy=rows[0]["xy"][:-1]))
    run("excess_pair", replace_first(xy=rows[0]["xy"] + [[0, 0]]))
    run("mixed_landmark_order", replace_first(xy=rows[0]["xy"][::-1]))
    for label, v in {
        "short_pair": [10],
        "long_pair": [0, 1, 2],
        "x_negative": [-1, 0],
        "x_high": [592, 0],
        "y_high": [0, 560],
        "y_negative": [0, -1],
        "bad_y": [0, True],
        "bad_x": [False, 2],
        "float_x": [1.0, 2],
        "object": {},
        "null_pair": None,
    }.items():
        run(label, point(v))
    # Use a real profile 1, so coercing a bool, decimal or exponent would pass.
    j = next(i for i, r in enumerate(rows) if r["profile"] == 1)
    out = json.loads(valid)["frames"]
    out[j]["profile"] = "replace"
    mask = encoded(out)
    for label, token in {
        "bool": b"true",
        "false": b"false",
        "string": b'"1"',
        "null": b"null",
        "decimal": b"1.0",
        "exponent": b"1e0",
        "tiny_over": b"1.00000000000000000001",
        "tiny_under": b"0.99999999999999999999",
        "huge_exponent": b"1e9999999999",
        "huge_integer": b"9" * 500,
        "digit_guard": b"9" * 5000,
        "negative": b"-1",
        "nan": b"NaN",
        "inf": b"Infinity",
        "minus_inf": b"-Infinity",
        "nested": b"[1]",
        "leading_zero": b"01",
        "duplicate_inside": b'1,"profile":1',
    }.items():
        run(label, mask.replace(b'"replace"', token))
    x, y = rows[0]["xy"][0]
    run("decimal_true_coordinate", point([float(x), y]))
    run("peak_exact", point([x + 8, y]), 1)
    run("peak_one_squared_pixel_over", point([x + 8, y + 1]))
    xy = [[x + 4, y] for x, y in rows[0]["xy"]]
    run("rms_exact", replace_first(xy=xy), 1)
    xy[0][1] += 1
    run("sum_one_squared_pixel_over", replace_first(xy=xy))
    # Simultaneous exact equality at both bounds is possible with an even
    # multiple of four squared pixels. Use four reference points for each 8 px.
    xy = [pair[:] for pair in rows[0]["xy"]]
    for j in range(4):
        xy[j][0] += 8
    for j in (4, 5):
        xy[j][0] += 4
    if len(xy) == 26:
        for j in (6, 7):
            xy[j][0] += 8
    run("both_exact", replace_first(xy=xy), 1)
    pred.unlink()
    pred.symlink_to(ROOT / "tests/gt.json")
    run("symlink", None)
    pred.unlink()
    pred.mkdir()
    run("directory", None)
    pred.rmdir()
    os.mkfifo(pred)
    run("non_regular_pipe", None)
    pred.unlink()
    return statuses


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        print(json.dumps(cases(Path(d), Path(d) / "log"), indent=2))
