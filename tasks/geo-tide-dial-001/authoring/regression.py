"""Run with python3 -B authoring/regression.py from the task root."""
import json
import os
import runpy
import tempfile
from pathlib import Path

tests = Path(__file__).resolve().parents[1] / "tests"
grade = runpy.run_path(str(tests / "evaluate.py"))["grade"]
truth = json.loads((tests / "gt.json").read_bytes())


def encode(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def reverse_keys(obj):
    if isinstance(obj, dict):
        return {k: reverse_keys(obj[k]) for k in reversed(obj)}
    if isinstance(obj, list):
        return [reverse_keys(v) for v in obj]
    return obj


def mutations(obj):
    """Change just one field or its type."""
    if isinstance(obj, dict):
        for k, value in obj.items():
            for changed in mutations(value):
                yield {**obj, k: changed}
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            for changed in mutations(value):
                yield obj[:i] + [changed] + obj[i + 1:]
    elif type(obj) is int:
        yield from (obj + 1, float(obj), bool(obj), str(obj))
    else:
        yield obj + "!"


def main():
    raw = encode(truth)
    key = next(iter(truth))
    nested = truth[key]
    subkey = next(iter(nested))
    duplicate = b"{" + encode(subkey) + b":null," + encode(nested)[1:]
    invalid = [
        b"", b"null", b"[]", b"{" * 4000, b"\xff", raw + b"{}",
        raw.ljust(65537), b'{"a":NaN}', b"[" * 4000 + b"]" * 4000,
        b"{" + encode(key) + b":null," + raw[1:],
        raw.replace(encode(nested), duplicate, 1),
        encode({**truth, "extra": 0}), encode({**truth, " " + key: nested}),
        encode({k: v for k, v in truth.items() if k != key}),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "answer.json"
        assert grade(path, truth)["reward"] == 0
        path.symlink_to(tests / "gt.json")
        assert grade(path, truth)["reward"] == 0
        path.unlink()
        os.mkfifo(path)
        assert grade(path, truth)["reward"] == 0
        path.unlink()
        for good in (raw, encode(reverse_keys(truth)), raw.ljust(65536)):
            path.write_bytes(good)
            assert grade(path, truth)["reward"] == 1
        invalid.extend(map(encode, mutations(truth)))
        for i, bad in enumerate(invalid):
            path.write_bytes(bad)
            assert grade(path, truth)["reward"] == 0, i
    print(f"{6 + len(invalid)} verifier checks passed")


if __name__ == "__main__":
    main()
