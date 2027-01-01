"""Read only already identified public archive members from a pinned GCS object."""

from hashlib import sha256
from pathlib import Path
import bz2
import json
import struct
import subprocess
import sys
import zlib


def fetch(r, folder):
    target = Path(folder) / ("video_" + r["id"] + ".mp4")
    if target.exists():
        assert sha256(target.read_bytes()).hexdigest() == r["sha256"]
        return
    b = subprocess.check_output(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--retry",
            "2",
            "--range",
            r["range"],
            r["url"],
        ]
    )
    assert b[:4] == b"PK\x03\x04"
    fn, extra = struct.unpack("<HH", b[26:30])
    assert b[30 : 30 + fn].decode("ascii") == "videos/" + target.name
    start = 30 + fn + extra
    encoded = b[start : start + r["size"]]
    if r["method"] == 8:
        raw = zlib.decompress(encoded, -15)
    elif r["method"] == 12:
        raw = bz2.decompress(encoded)
    else:
        raise ValueError(r["method"])
    assert len(raw) == r["decoded"]
    assert sha256(raw).hexdigest() == r["sha256"]
    target.write_bytes(raw)


if __name__ == "__main__":
    table = json.loads(Path(__file__).with_name("source_ranges.json").read_text())
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    for r in table:
        if len(sys.argv) == 2 or r["id"] in sys.argv[2:]:
            fetch(r, out)
