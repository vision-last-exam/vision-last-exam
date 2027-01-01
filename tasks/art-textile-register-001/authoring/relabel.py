"""Check invariance to table order and relabeling, with no network access."""

import csv
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(stage):
    task = Path(__file__).resolve().parents[1]
    inputs = task / "environment/assets"
    rng = random.Random(572)
    for path in sorted(inputs.iterdir()):
        if path.suffix == ".jpg":
            shutil.copyfile(path, stage / path.name)
            continue
        with path.open() as stream:
            columns, *rows = csv.reader(stream)
        rng.shuffle(rows)
        for row in rows:
            if path.name == "readings.csv":
                row[1] = str(19 - int(row[1]))
            elif path.name == "targets.csv":
                row[1] = str(4 - int(row[1]))
        with (stage / path.name).open("w", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(columns)
            out.writerows(rows)
    output = subprocess.check_output(
        [sys.executable, str(task / "solution/solve.py"), str(stage)]
    )
    decoded = json.loads(output)
    for name, fields in decoded.items():
        if name != "calibration":
            fields[1] = 19 - fields[1]
            fields[6:] = fields[10:12] + fields[8:10] + fields[6:8]
    assert decoded == json.loads((task / "tests/gt.json").read_text())
    print("All calibration and record fields invariant under relabeling.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        run(Path(scratch))
