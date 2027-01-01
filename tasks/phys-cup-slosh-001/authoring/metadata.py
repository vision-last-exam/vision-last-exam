"""Rank complete motion logs and compressed file lengths without decoding pixels."""
import csv
import json
from pathlib import Path


def metadata_only(assets):
    # Give the baseline full command data, including duration and the peak vertical load.
    def signature(path):
        with path.open(encoding="utf-8") as f:
            a = [list(map(float, row)) for row in list(csv.reader(f))[1:]]
        return a[-1][0], max(abs(b[-1]) for b in a)

    ids = [f.stem for f in sorted((assets / "motion").glob("*.csv"), key=lambda f:(signature(f), f.stem))]
    ans = {}
    for side in "LR":
        paths = sorted((assets / "strips").glob(side+"*.png"), key=lambda p:(p.stat().st_size,p.name))
        ans.update({f.stem:k for f,k in zip(paths, ids)})
    return ans


if __name__ == "__main__":
    print(json.dumps(metadata_only(Path(__file__).resolve().parents[1] / "environment" / "assets")))
