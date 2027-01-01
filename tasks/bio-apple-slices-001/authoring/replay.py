"""Recreate the 60 public images and keys from the original ZIP (local)."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import numpy as np


def file_number(name):
    return int(Path(name).stem.split("_")[-1])


def replay(archive, output):
    here = Path(__file__).resolve().parent
    capture = json.loads((here / "capture.json").read_text(encoding="utf8"))
    with ZipFile(archive) as z:
        groups = {}
        for name in z.namelist():
            parts = name.split("/")
            if len(parts) == 3 and parts[0] == "slice_photos_crop" and parts[1].isdigit() and name.endswith(".png"):
                groups.setdefault(int(parts[1]), []).append(name)
        fruit = sorted(k for k, paths in groups.items() if len(paths) >= 14)[:6]
        assert fruit == capture["ids"]
        rng = np.random.default_rng(508773)
        numbers = iter(1 + rng.permutation(36))
        axis = np.arange(440) - 219.5
        outside = np.hypot(axis[:, None], axis) > 210
        decoded = {}
        if output:
            output.mkdir(exist_ok=True, parents=True)
        for letter, identifier in zip("ABCDEF", fruit):
            series = sorted(groups[identifier], key=file_number)
            start = (len(series) - 10) // 2
            for j, path in enumerate(series[start:start+10]):
                tag = f"{letter}{j+1:02d}"
                name, turns = tag, 0
                if j % 3:
                    name = f"Q{next(numbers):02d}"
                    turns = int(rng.integers(4))
                    decoded[tag] = [name, turns]
                raw = z.read(path)
                digest = hashlib.sha256(raw).hexdigest()
                assert capture["files"][name] == dict(path=path, sha256=digest, position=tag, ccw=turns)
                img = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_UNCHANGED)
                r, c = img.shape[0]//2, img.shape[1]//2
                crop = img[r-660:r+660, c-660:c+660]
                result = cv.resize(crop, (440, 440), interpolation=cv.INTER_AREA)
                result[outside] = 0
                rotated = np.rot90(result, turns)
                target = name + ".png"
                if output:
                    assert cv.imwrite(str(output / target), rotated, [cv.IMWRITE_PNG_COMPRESSION, 5])
                released = here.parent / "environment" / "assets" / target
                assert np.array_equal(rotated, cv.imread(str(released), -1)), target
        assert decoded == json.loads((here.parent / "tests" / "gt.json").read_text(encoding="utf8"))
        print("60 captures and 36 placements verified.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("archive", type=Path, help="slice_photos_crop.zip from Zenodo 8167285")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    replay(args.archive, args.output)
