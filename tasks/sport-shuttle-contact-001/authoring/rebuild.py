"""Rebuild from the unmodified SCONE v1.0 archive. No downloads or extraction."""

import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from PIL import Image


# Official test-flight ID, first source frame (inclusive), in A-L order.
WINDOWS = [
    ("0001594301990996_01", 9),
    ("0001593001925275_01", 57),
    ("0001596012275489_01", 0),
    ("0001590049423425_01", 37),
    ("0001594301776209_01", 16),
    ("0001593002645658_01", 11),
    ("0001595525735010_01", 6),
    ("0001593250115291_01", 32),
    ("0001590416140258_01", 12),
    ("0001593002107811_01", 47),
    ("0001594301263480_01", 17),
    ("0001594302027309_01", 16),
]
SHA256 = "3c6b50efd4d1c806321ab31b734429854b0704e8dbbe7785e118bc446e20accf"
PREFIX = "scone-dataset-v1.0/"


def rebuild(archive, output):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Expected scone-dataset-v1.0.zip from Zenodo 21984503")
    assets = output / "environment/assets"
    assets.mkdir(parents=True, exist_ok=True)
    (output / "tests").mkdir(exist_ok=True)
    (output / "authoring").mkdir(exist_ok=True)
    events, rates = {}, {}
    with ZipFile(archive) as z:
        license_text = z.read(PREFIX + "LICENSE.txt").rstrip() + b"\n"
        (output / "authoring/LICENSE.txt").write_bytes(license_text)
        reader = csv.DictReader(io.TextIOWrapper(z.open(PREFIX + "metadata/clips.tsv")),
                                delimiter="\t")
        clips = {row["clip_id"]: row for row in reader if row["split"] == "test"}
        for name, (clip, first) in zip("ABCDEFGHIJKL", WINDOWS, strict=True):
            rates[name] = int(clips[clip]["frame_rate_fps"])
            folder = PREFIX + "test/" + clip + "/"
            xml = ElementTree.fromstring(z.read(folder + "info.xml"))
            indices = [int(node.text) for node in xml.findall("ground_touch")]
            events[name] = [t - first for t in indices if first <= t < first + 108]
            sheet = Image.new("L", (1632, 1224))
            for i in range(108):
                # The camera is sideways. Use the documented transpose, not a rotation.
                raw = z.read(folder + f"{first + i:02d}.png")
                with Image.open(io.BytesIO(raw)) as im:
                    if im.size != (136, 136) or im.mode != "L":
                        raise ValueError(f"Unexpected patch: {clip}/{first+i}")
                    sheet.paste(im.transpose(Image.Transpose.TRANSPOSE),
                                (136 * (i % 12), 136 * (i // 12)))
            sheet.save(assets / f"{name}.png")
    (assets / "fps.json").write_text(json.dumps(rates, indent=2) + "\n")
    (output / "tests/gt.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    rebuild(Path(sys.argv[1]), Path(sys.argv[2]))
