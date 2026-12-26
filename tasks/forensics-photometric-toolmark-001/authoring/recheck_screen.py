"""Recreate the labeled selection audit from the 210 physical measurements."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path

import cv2
import numpy as np

from build_assets import check_catalog, encode_clip, get
from reference_solver import calibrate, signature, similarities


HERE = Path(__file__).parent
BARRELS = np.arange(1, 11)
VISIBLE = ~np.isin(BARRELS, [2, 7])


def rows(name):
    with (HERE / name).open() as f:
        return list(csv.DictReader(f))


def extract(cache, row, field):
    mid = row["measurement_id"]
    raw = get(cache, mid + ".x3p", "BulletMeasurement/DownloadMeasurement/" + mid)
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == row["x3p_sha256"]
    clip = cache / f"{mid}-field-{field}.h264"
    encode_clip(raw, mid, clip, field)
    reader = cv2.VideoCapture(str(clip))
    try:
        frames = []
        for _ in range(18):
            ok, frame = reader.read()
            assert ok
            frames.append(frame[:, :, 0])
        assert not reader.read()[0]
    finally:
        reader.release()
    stack = np.stack(frames)
    return np.stack([signature(stack, parity) for parity in (None, 0, 1)])


def margin(reference, query, labels, visible_only):
    select = VISIBLE if visible_only else np.ones(10, bool)
    keep = np.repeat(select, 6)
    matrix = np.vstack([reference[keep][:, keep], query[:, keep]])
    normalized, threshold = calibrate(matrix)
    values = normalized[sum(keep):].reshape(len(labels), -1, 6).max(2)
    correct = labels[:, None] == BARRELS[select]
    if visible_only:
        values = np.column_stack([values, np.full(len(labels), threshold)])
        correct = np.column_stack([correct, ~correct.any(1)])
    return values[correct] - np.where(correct, -np.inf, values).max(1)


def screen(cache, output):
    cv2.setNumThreads(1)
    cache.mkdir(parents=True, exist_ok=True)
    pool = rows("candidate_screen.csv")
    assert len(pool) == len({r["measurement_id"] for r in pool}) == 210
    assert len({r["bullet_id"] for r in pool}) == 35
    for row in pool:
        check_catalog(cache, row)
    controls = [r for r in pool if r["bullet"] == "1"]
    pending = [r for r in pool if r["bullet"] != "1"]
    assert [int(r["barrel"]) for r in controls] == list(np.repeat(BARRELS, 6))
    selected = {r["measurement_id"]: 0 for r in controls if int(r["barrel"]) in BARRELS[VISIBLE]}
    with ThreadPoolExecutor(4) as workers, output.open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["measurement_id", "field", "minimum_open_margin", "minimum_closed_margin", "qualified"])
        reference = np.stack(list(workers.map(lambda r: extract(cache, r, 0), controls)))
        cross = [similarities(reference[:, i], reference[:, i]) for i in range(3)]
        for field in range(6):
            labels = np.array([int(r["barrel"]) for r in pending])
            queries = np.stack(list(workers.map(lambda r: extract(cache, r, field), pending)))
            scores = [similarities(queries[:, i], reference[:, i]) for i in range(3)]
            minima = [np.min([margin(a, b, labels, visible) for a, b in zip(cross, scores)], axis=0)
                      for visible in (True, False)]
            remaining = []
            for row, opened, closed in zip(pending, *minima):
                mid = row["measurement_id"]
                passed = opened >= .028 and closed >= .025
                writer.writerow([mid, field, f"{opened:.8f}", f"{closed:.8f}", int(passed)])
                if passed:
                    selected[mid] = field
                else:
                    remaining.append(row)
            print("Field", field, "retained", len(pending) - len(remaining), flush=True)
            f.flush()
            pending = remaining
    expected = {r["measurement_id"]: int(r["field"]) for r in rows("measurements.csv")}
    assert selected == expected and len(selected) == 112
    print("Confirmed all 48 references and 64 questioned fields.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    screen(args.cache.resolve(), args.cache.resolve() / "screening_scores.csv")
