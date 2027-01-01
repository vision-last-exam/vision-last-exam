"""Reproduce the optical experiment from the private original or verify the released witness."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess

import cv2
import numpy as np

DIGEST = "934dcf80f75885a3ad3899ef93b542e4cf1e4689e3a821362fec54631cd6b67a"
# Approximate midpoints of every full pass, in exposure order. The opening exit is incomplete.
SEARCH = [89, 135, 196, 242, 304, 349, 401, 441, 503, 545,
          597, 656, 716, 757, 815, 851, 941, 992, 1083, 1132]
LENGTH = 24
HEIGHT, WIDTH = 272, 320
LEFT, TOP = 160, 184
CAL = 4
HERE = Path(__file__).resolve().parent


def frames(path):
    video = cv2.VideoCapture(str(path))
    if not video.isOpened():
        raise ValueError(f"Cannot read {path}")
    while True:
        ok, bgr = video.read()
        if not ok:
            break
        yield bgr
    video.release()


def direct_measure(sequence, cuts=(160, 70, 55)):
    """Read only the withheld direct view. The output uses local zero-based exposure indices."""
    rows = []
    for image in sequence:
        b, g, r = image[:260].astype(np.int16).transpose(2, 0, 1)
        y, _ = np.where((r > cuts[0]) & (r-b > cuts[1]) & (r-g > cuts[2]))
        rows.append(float(y.mean()) if len(y) >= 50 else None)
    frame = min((i for i, y in enumerate(rows) if y is not None), key=lambda i: abs(rows[i]-100))
    # Glare can wash out one exposure at the strictest red cut.
    before = next((y for y in rows[:frame][::-1] if y is not None), None)
    after = next((y for y in rows[frame+1:] if y is not None), None)
    if before is None or after is None:
        raise ValueError("Truncated pass")
    if not min(before, after) < 100 < max(before, after):
        raise ValueError("No bracketing pass")
    return {"direction": "down" if before < after else "up", "frame": frame}


def readings(sequence):
    """Two direct, nonoverlapping blue-excess sums per exposure, before any re-export."""
    result = {"upper": [], "lower": []}
    for image in sequence:
        tile = image[:216, 64:240].astype(np.int16)
        excess = np.maximum(tile[..., 0]-tile[..., 2], 0)
        result["upper"].append(int(excess[:108].sum()))
        result["lower"].append(int(excess[108:].sum()))
    return result


def encode(path, blocks):
    h, w = blocks[0][0].shape[:2]
    path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{w}x{h}", "-r", "30", "-i", "pipe:0", "-map_metadata", "-1",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "0", "-preset", "medium", "-threads", "2",
        "-g", str(LENGTH), "-bf", "0", "-sc_threshold", "0", str(path),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for block in blocks:
            for frame in block:
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"Encoding failed for {path}")


def rebuild(source, out):
    with source.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != DIGEST:
            raise ValueError("Wrong capture")
    out.mkdir(parents=True, exist_ok=False)
    keep = {j for t in SEARCH for j in range(t-18, t+19)}
    raw = {j: f[:TOP+HEIGHT, :640].copy() for j, f in enumerate(frames(source)) if j in keep}
    rng = random.Random(DIGEST)
    order = list(range(CAL, len(SEARCH)))
    rng.shuffle(order)
    yy, xx = np.indices((HEIGHT, WIDTH))
    matte = xx+LEFT >= 296 + (3*(yy+TOP))//8
    records, receiver, direct = [], [], []
    occupied = set()
    for rank, k in enumerate(list(range(CAL))+order):
        center = SEARCH[k]
        scan = [raw[j][:HEIGHT, 320:640] for j in range(center-4, center+5)]
        transit = center-4 + direct_measure(scan)["frame"]
        first = transit - rng.randint(6, 17)
        indices = range(first, first+LENGTH)
        assert not occupied.intersection(indices)
        occupied.update(indices)
        front = [raw[j][:HEIGHT, 320:640] for j in indices]
        side = [raw[j][TOP:, LEFT:LEFT+WIDTH].copy() for j in indices]
        for frame in side:
            frame[matte] = 0
        direct.append(front)
        receiver.append(side)
        records.append({"block": rank, "first_exposure": first, **direct_measure(front)})
    encode(out/"environment/assets/receiver.mp4", receiver)
    encode(out/"environment/assets/calibration.mp4", direct[:CAL])
    encode(out/"authoring/witness.mp4", direct[CAL:])
    (out/"authoring/exposures.json").write_text(json.dumps(records, indent=2)+"\n")
    truth = {f"{i+1:02}": {**direct_measure(block), **readings(block)}
             for i, block in enumerate(direct[CAL:])}
    (out/"tests").mkdir()
    (out/"tests/gt.json").write_text(json.dumps({"passes": truth}, indent=2)+"\n")


def verify(root):
    logs = json.loads((root/"authoring/exposures.json").read_text())
    truth = json.loads((root/"tests/gt.json").read_text())["passes"]
    side = frames(root/"environment/assets/receiver.mp4")
    yy, xx = np.indices((HEIGHT, WIDTH))
    boundary = 296 + (3*(yy+TOP))//8 - LEFT
    assert (boundary[:216-TOP]+LEFT <= 376).all()  # nearest photometer column is 384
    worst = 0
    for part, count, offset in [("environment/assets/calibration.mp4", CAL, 0),
                                ("authoring/witness.mp4", len(SEARCH)-CAL, CAL)]:
        direct = frames(root/part)
        for k in range(count):
            record = logs[k+offset]
            sample = [next(direct) for _ in range(LENGTH)]
            full = [next(side) for _ in range(LENGTH)]
            for seen in full:
                assert not seen[xx >= boundary+8].any()
            for im, seen in zip(sample, full):
                # Shared stationary pixels independently tie the witness to its receiver.
                # Leave a guard for 4:2:0 filtering around the two crop boundaries.
                overlap = ((xx < boundary-8) & (xx >= 168))[:80, 160:]
                assert np.array_equal(seen[:80, 160:][overlap], im[TOP:TOP+80, :160][overlap])
            gt = {"direction": record["direction"], "frame": record["frame"]}
            primary = direct_measure(sample)
            assert primary["direction"] == gt["direction"] and abs(primary["frame"]-gt["frame"]) <= 1
            if offset:
                expected = truth[f"{k+1:02}"]
                assert all(expected[key] == value for key, value in gt.items())
                for zone, data in readings(sample).items():
                    def attenuation(q):
                        base = np.median(q[:3]+q[-3:])
                        return np.maximum(0, 1-np.asarray(q)/base)
                    worst = max(worst, np.max(abs(attenuation(data)-attenuation(expected[zone]))))
            for alt in [(140, 55, 50), (180, 95, 75), (150, 90, 60)]:
                other = direct_measure(sample, alt)
                assert other["direction"] == gt["direction"] and abs(other["frame"]-gt["frame"]) <= 1
        assert next(direct, None) is None
    assert next(side, None) is None
    assert worst < .02
    print(f"Verified 20 passages, overlap and three alternate cuts. Max attenuation change {worst:.6f}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if bool(args.source) != bool(args.out):
        parser.error("supply both --source and a new --out directory, or neither")
    if args.source:
        rebuild(args.source, args.out)
    verify(args.out or HERE.parent)
