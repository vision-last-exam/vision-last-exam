"""Local asset, schema, CLI and unprivileged oracle regressions."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import tomllib

from PIL import Image

T = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T / "tests"))
from evaluate import KEY, judge, score

expected = json.loads((T / "tests/expected.json").read_text())
b, c = expected[KEY]


def assets():
    data = json.loads((T / "authoring/provenance.json").read_text())
    directory = T / "environment/assets"
    assert {p.name for p in directory.iterdir()} == {"01.png", "02.png", "03.png", "overview.png"}
    for path in directory.iterdir():
        blob = path.read_bytes()
        assert hashlib.sha256(blob).hexdigest() == data["asset_sha256"][path.name]
        with Image.open(path) as im:
            assert im.size == (2048, 2048) and not im.info
            im.verify()
        assert blob[24:26] == (bytes([8, 2]) if path.stem == "overview" else bytes([16, 0]))
        i = 8
        chunks = []
        while i < len(blob):
            length = struct.unpack_from(">I", blob, i)[0]
            chunks.append(blob[i + 4 : i + 8])
            i += 12 + length
        assert i == len(blob) and set(chunks) == {b"IHDR", b"IDAT", b"IEND"}
    assert tomllib.loads((T / "task.toml").read_text())["metadata"]["image_count"] == 4
    assert 5 <= len((T / "instruction.md").read_text().splitlines()) <= 6
    print("PASS 3 x 16-bit mono + RGB, SHA-256, PNG chunks, TOML, instruction length")


def regress(folder):
    path = folder / "answer.json"
    assert judge(path, expected) == 0
    path.write_text(json.dumps(expected))
    assert judge(path, expected) == 1
    assert score(expected, expected) == 1 and c[0] - b[0] >= 100
    checks = 0
    for i in range(2):
        for x in range(-16, 17):
            for y in range(-16, 17):
                p = [b[:], c[:]]
                p[i][0] += x
                p[i][1] += y
                assert score({KEY: p}, expected) == int(x * x + y * y <= 225)
                checks += 1
    assert score({KEY: [[b[0] + 9, b[1] - 12], [c[0] - 15, c[1]]]}, expected) == 1
    invalid = [
        None,
        False,
        [],
        {},
        1,
        {KEY: [c, b]},
        {KEY: [b, b]},
        {KEY: [b]},
        {KEY: [b, c, c]},
        {KEY: [[True, 0], c]},
        {KEY: [[float(b[0]), b[1]], c]},
        {KEY: [b, [str(c[0]), c[1]]]},
        {KEY: [b, c], "extra": 0},
        {KEY: [[-1, b[1]], c]},
        {KEY: [b, [2048, 1]]},
        {KEY: [b, c + [1]]},
    ]
    bad = [json.dumps(a).encode() for a in invalid]
    raw = json.dumps(expected).encode()
    bad += [
        b"",
        b"\xff",
        b"null",
        b"[]",
        b"{",
        raw + raw,
        raw + b" " * 8200,
        b'{"counter_image_coords_xy":null,' + raw[1:],
    ]
    for blob in bad:
        path.write_bytes(blob)
        assert judge(path, expected) == 0
    print(
        "PASS exact, simultaneous 15 px, 15.03 px rejection,",
        checks,
        "lattice offsets,",
        len(bad),
        "malformed or invalid submissions, missing file",
    )


def oracle(folder):
    path = folder / "answer.json"
    start = time.perf_counter()
    subprocess.run(
        [sys.executable, "-B", T / "solution/solve.py", T / "environment/assets", path],
        check=True,
        timeout=120,
        cwd=folder,
    )
    print("oracle", path.read_text().strip(), "seconds", round(time.perf_counter() - start, 2))
    cmd = [
        sys.executable,
        "-I",
        "-B",
        T / "tests/evaluate.py",
        "--pred",
        path,
        "--report",
        folder / "report.json",
        "--reward",
        folder / "reward.txt",
    ]
    for reward in (1, 0):
        subprocess.run(cmd, check=True, cwd=folder)
        assert json.loads((folder / "report.json").read_text()) == {"reward": reward}
        assert float((folder / "reward.txt").read_text()) == reward
        path.write_text("{")
    print("PASS oracle, verifier CLI, binary rewards")


if __name__ == "__main__":
    assets()
    with tempfile.TemporaryDirectory() as folder:
        regress(Path(folder))
        oracle(Path(folder))
