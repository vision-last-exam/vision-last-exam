"""Exhaustive ID pair test and malformed input checks."""

from tempfile import TemporaryDirectory
from pathlib import Path
from itertools import product
import json
from evaluate import score


def test_outputs():
    with TemporaryDirectory() as directory:
        p = Path(directory) / "answer.json"
        assert score(p) == 0
        exp = json.loads(Path(__file__).with_name("expected.json").read_text())
        ids = [f"c{i:02}" for i in range(1, 52)]
        accept = []
        for x, y in product(ids, ids):
            obj = dict(zip(exp, [x, y]))
            p.write_text(json.dumps(obj))
            if score(p):
                accept.append(obj)
        assert accept == [exp]
        raw = json.dumps(exp).encode()
        cases = [
            (raw, 1),
            (raw + b" " * (4096 - len(raw)), 1),
            (raw + b" " * (4097 - len(raw)), 0),
            (json.dumps(dict(reversed(list(exp.items())))).encode(), 1),
        ]
        cases.extend(
            (b, 0)
            for b in [
                b"{}",
                b"invalid",
                b"\xff",
                b"null",
                b"NaN",
                b"-Infinity",
                b"Infinity",
                b"[" * 1500 + b"]" * 1500,
                raw.replace(b"c04", b"c04 "),
                raw.replace(b"c27", b"C34"),
                raw.replace(b"c27", b"c00"),
                raw.replace(b'"c27"', b"34"),
                raw.replace(b'"c04"', b'["c04"]'),
                raw.replace(b'"obverse', b'" obverse'),
                raw[:-1] + b',"other":0}',
                raw[:-1] + b',"reverse_match":"c04"}',
                raw[:-1] + b'," reverse_match":"c04"}',
                raw[:-1] + b',"reverse_match ":"c04"}',
                raw + b"{}",
            ]
        )
        for i, (data, reward) in enumerate(cases):
            p.write_bytes(data)
            assert score(p) == reward, i


if __name__ == "__main__":
    test_outputs()
    print("All 2601 pairs and malformed input checks passed.")
