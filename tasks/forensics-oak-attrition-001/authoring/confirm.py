"""Verify coverage from all central directory entries, independently of image similarity."""

import json, sys, zipfile, io, re
from PIL import Image
from pathlib import Path
from collections import Counter


def confirm(src):
    root = Path(__file__).resolve().parents[1]
    lookup = json.loads((root / "authoring/correspondence.json").read_text())
    ids = {}
    for file in sorted(src.glob("*conservation*.zip")):
        z = zipfile.ZipFile(file)
        k = "M" if "MRI" in file.name else ("Y" if "after" in file.name else "X")
        rows = {}
        for n in z.infolist():
            if n.is_dir():
                continue
            assert n.filename.endswith(".tif")
            m = re.search(r"C02-(D[a-z][0-9]{2})_", n.filename)
            if not m:
                continue
            specimen = m[1]
            assert specimen not in rows
            i = lookup[k].index(n.filename) + 1
            rows[specimen] = i
            if k == "X":
                continue
            panel = Image.open(io.BytesIO(z.read(n)))
            original = (
                panel.crop((492, 0, 2892, 1800))
                .convert("L")
                .resize((640, 480), Image.Resampling.LANCZOS)
            )
            actual = Image.open(root / f"environment/assets/{k}{i:02}.webp").convert(
                "L"
            )
            assert actual.size == original.size
            from PIL import ImageChops, ImageStat

            error = ImageStat.Stat(ImageChops.difference(original, actual)).mean[0]
            assert error < 3.5, (k, i, error)
        assert len(rows) == len(lookup[k]) and set(rows.values()) == set(
            range(1, len(rows) + 1)
        )
        ids[k] = rows
    assert set(ids) == set("MXY") and list(map(lambda k: len(ids[k]), "MXY")) == [
        39,
        40,
        40,
    ]
    coverage = Counter(x for block in ids.values() for x in block)
    assert Counter(coverage.values()) == Counter({3: 39, 2: 1})
    (missing,) = [spec for spec, n in coverage.items() if n == 2]
    assert missing not in ids["M"]

    import hashlib

    assert (
        hashlib.sha256((src / "samples.pdf").read_bytes()).hexdigest()
        == "3a25ad830577f6ebc8fca2bee6eb409996cf9f9f325edf563d4a055dadd67f68"
    )
    # Oa-Air-1 through Oa-Air-5, copied from samples.pdf. Audit by CT volume as well as ID.
    original = dict(
        Dg07=(36861, 15458),
        Dg08=(35287, 15048),
        Dg09=(35091, 14040),
        Dh02=(35401, 18107),
        Dh06=(34195, 16568),
    )
    answer = {}
    for specimen, (wet, dry) in original.items():
        alias = f"Y{ids['Y'][specimen]:02}"
        answer[alias] = ids["M"].get(specimen)
        print(
            specimen,
            alias,
            answer[alias],
            "volume loss %",
            round(100 * (1 - dry / wet), 2),
        )
    assert {"wet": answer} == json.loads((root / "tests/gt.json").read_text())
    print("unrepresented", missing, "119 identifiers, 79 published images checked")


if __name__ == "__main__":
    confirm(Path(sys.argv[1]))
