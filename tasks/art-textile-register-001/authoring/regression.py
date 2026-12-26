"""Run from any directory. No API or network required."""

import copy
import json
import os
import runpy
import tempfile
from pathlib import Path


def main():
    tests = Path(__file__).resolve().parents[1] / "tests"
    ev = runpy.run_path(str(tests / "evaluate.py"))
    gt = json.loads((tests / "gt.json").read_text())
    first = next(iter(gt))
    valid = json.dumps(gt)
    checks = [
        (valid, 1),
        (json.dumps(dict(reversed(list(gt.items())))), 1),
        (None, 0),
        ("[]", 0),
        ("null", 0),
        (" ", 0),
        (valid + "x", 0),
        ('{"' + first + '":[],' + valid[1:], 0),
        (json.dumps({**gt, first + " ": gt[first]}), 0),
        (json.dumps({**gt, "spurious": []}), 0),
        ('{"a": NaN}', 0),
        ('{"x": 1e999}', 0),
    ]
    for key, row in gt.items():
        checks.append((json.dumps({k: v for k, v in gt.items() if k != key}), 0))
        checks.append((json.dumps({**gt, key: row + [row[0]]}), 0))
        checks.append((json.dumps({**gt, key: row[:-1]}), 0))
        checks.append((json.dumps({**gt, key: {}}), 0))
        for i, v in enumerate(row):
            for bad in (
                [v + " ", None]
                if type(v) is str
                else [v + 1, float(v), bool(v), str(v)]
            ):
                candidate = copy.deepcopy(gt)
                candidate[key][i] = bad
                checks.append((json.dumps(candidate), 0))
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "answer.json"
        for n, (data, expected) in enumerate(checks):
            if data is None:
                f.unlink(missing_ok=True)
            else:
                f.write_text(data)
            value = ev["inspect_answer"](f, gt)["reward"]
            assert value == expected, (n, value, expected)
        extra = 0

        def check():
            nonlocal extra
            assert ev["inspect_answer"](f, gt)["reward"] == 0
            extra += 1

        f.unlink()
        f.symlink_to(tests / "gt.json")
        check()
        f.unlink()
        os.mkfifo(f)
        check()
        f.unlink()
        f.mkdir()
        check()
        f.rmdir()
        for b in [
            b"\xff",
            b"{" + b"[" + b"[" * 2600,
            valid.encode() + b" " * 4194305,
            b'{"foo":Infinity}',
            b'{"foo":-Infinity}',
        ]:
            f.write_bytes(b)
            check()
    print(len(checks) + extra, "checks passed (2 positive, remainder negative)")


if __name__ == "__main__":
    main()
