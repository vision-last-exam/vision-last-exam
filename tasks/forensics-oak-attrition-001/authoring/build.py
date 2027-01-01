"""Assemble the three anonymous oak image series in the archive."""

from pathlib import Path
import json, random, io, sys, zipfile, re
from PIL import Image


def build(src, out):
    a = out / "assets"
    a.mkdir(parents=True, exist_ok=False)
    rng = random.Random(513007)
    manifest = {}
    for label, glob in (
        ("M", "*MRI.zip"),
        ("X", "before*CT.zip"),
        ("Y", "after*CT.zip"),
    ):
        z = zipfile.ZipFile(next(src.glob(glob)))
        names = sorted(
            f
            for f in z.namelist()
            if Path(f).name.startswith("C02-") and f.endswith(".tif")
        )
        assert len(names) == (39 if label == "M" else 40)
        rng.shuffle(names)
        manifest[label] = names
        for i, name in enumerate(names, 1):
            if label == "X":
                continue
            im = Image.open(io.BytesIO(z.read(name)))
            assert im.size in ((3384, 1902), (3396, 1910))
            view = (
                im.crop((492, 0, 2892, 1800))
                .convert("L")
                .resize((640, 480), Image.Resampling.LANCZOS)
            )
            Image.frombytes("L", view.size, view.tobytes()).save(
                a / f"{label}{i:02}.webp", quality=93, method=6
            )
    ids = {k: [Path(f).name[:8] for f in v] for k, v in manifest.items()}
    assert len(set(ids["X"])) == len(set(ids["Y"])) == 40
    assert set(ids["X"]) == set(ids["Y"])
    assert len(set(ids["M"])) == 39 and set(ids["M"]) < set(ids["X"])
    (absent,) = set(ids["X"]) - set(ids["M"])
    # Air-dried oak rows in samples.pdf, block order within the treatment.
    dried = ["C02-Dg07", "C02-Dg08", "C02-Dg09", "C02-Dh02", "C02-Dh06"]
    assert absent in dried
    answer = {
        "wet": {
            f"Y{j + 1:02}": (ids["M"].index(ref) + 1 if ref in ids["M"] else None)
            for j, ref in enumerate(ids["Y"])
            if ref in dried
        }
    }
    print(absent, answer, sum(f.stat().st_size for f in a.iterdir()))
    (out / "correspondence.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    )
    (out / "gt.json").write_text(json.dumps(answer) + "\n")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
