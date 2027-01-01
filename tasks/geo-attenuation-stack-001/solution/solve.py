"""Threshold the independent local laser hit inventory, not the detector images."""

from pathlib import Path
import json
import sys


def solve():
    visits = json.loads(Path(__file__).with_name("returns.json").read_text())
    stack = bytearray(b"0" * (64**3))
    for index, hits in visits:
        if hits > 0:
            stack[index] = ord("1")
    return {"sheets": [stack[i : i + 4096].decode("ascii") for i in range(0, len(stack), 4096)]}


if __name__ == "__main__":
    (Path(sys.argv[1]) / "answer.json").write_text(json.dumps(solve()) + "\n")
