"""Exercise the task's exact judge with archive, baseline and invalid submissions."""

from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import json

here = Path(__file__).resolve().parent
tests = here.parent / "tests"
spec = importlib.util.spec_from_file_location("judge", tests / "evaluate.py")
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)
truth = judge.parse_stamp(json.loads((tests / "gt.json").read_text())["timestamp"])


def check():
    stamps = {
        "08-25 16:00": 1,
        "08-15 15:00": 1,
        "09-04 17:00": 1,
        "08-15 17:00": 1,
        "09-04 15:00": 1,
        "08-14 16:00": 0,
        "09-05 16:00": 0,
        "08-25 17:01": 0,
        "08-25 14:59": 0,
        "08-25 15:60": 0,
        "08-25 24:00": 0,
        "08-32 16:00": 0,
        "8-25 16:00": 0,
        "2013-08-25 16:00": 1,
        "2031-08-25 16:00": 1,
        "07-02 12:06": 0,
        "07-02 13:24": 0,
    }
    for name in ["pilot", "repeat"]:
        stamps[json.loads((here / (name + ".json")).read_text())["submitted"]] = 1
    rows = [
        (json.dumps({"timestamp": stamp}), score) for stamp, score in stamps.items()
    ]
    rows += [
        (bad, 0)
        for bad in [
            "",
            "[]",
            "{}",
            "null",
            "NaN",
            '"08-25 16:00"',
            '{"timestamp":null}',
            '{"timestamp":"08-25 16:00","x":1}',
            '{"timestamp":"08-25 16:00","timestamp":"08-25 16:00"}',
            '{"timestamp":"08-25 16:00"}' + " " * 4096,
            "[" * 1500 + "]" * 1500,
        ]
    ]
    with TemporaryDirectory() as td:
        p = Path(td) / "answer.json"
        assert judge.evaluate(truth, p)["reward"] == 0
        for payload, expected in rows:
            p.write_text(payload)
            assert judge.evaluate(truth, p)["reward"] == expected, payload[:120]
    print(f"{len(rows) + 1} verifier checks passed")


if __name__ == "__main__":
    check()
