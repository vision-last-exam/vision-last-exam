"""Rebuild assets and sensor truth from the two original 15 Hz sequence folders."""

import argparse
import itertools
import json
import pickletools
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial.distance import cdist

# Camera number, crop origin in 1920 x 1080 source coordinates.
VIEWS = [(0, 700, 180), (3, 530, 200)]
DIGITS = "TIMRL"


def read_force(file):
    # Extract bytes only. Never import objects or execute any pickle instructions.
    arrays = [v for op, v, _ in pickletools.genops(file.read_bytes())
              if op.name == "BYTEARRAY8"]
    if len(arrays) != 1 or len(arrays[0]) != 105 * 185 * 4:
        raise ValueError(f"Unexpected pressure array in {file}")
    return np.frombuffer(arrays[0], dtype="<f4").reshape(105, 185)


def geometry(metadata):
    views = []
    for cam, x, y in VIEWS:
        d = metadata["camera_calibrations"][str(cam)]
        views.append({
            "crop_origin_px": [x, y],
            "intrinsics_px": {k: d[k] for k in ("fx", "fy", "cx", "cy")},
            "world_to_camera_mm": d["ModelViewMatrix"],
        })
    return views


def presses(force):
    total = force.sum(axis=(1, 2))
    runs = ndimage.find_objects(ndimage.label(total > 0.02 * total.max())[0])
    return [s for (s,) in runs if s.stop - s.start >= 3]


def contacts(data, hand, active):
    mean = data[active].mean(0)
    labels, count = ndimage.label(mean > 0.05 * mean.max())
    centres = [ndimage.center_of_mass(mean, labels, i)[::-1]
               for i in range(1, count + 1) if (labels == i).sum() > 6]
    assert len(centres) == 5
    # In these uncrossed gestures u runs from thumb to little for the right hand.
    centres.sort(reverse=hand == "left")
    xy = np.indices(mean.shape)[::-1].reshape(2, -1).T
    distance = cdist(centres, xy)
    owner = distance.argmin(0)
    raw = data.reshape(len(data), -1).astype(float)
    clean = np.where(raw > 0.5, raw, 0)
    records = []
    profiles = []
    retained = 0
    for i in range(5):
        valid = (owner == i) & (distance[i] <= 12)
        values = clean[:, valid]
        profile = np.round(values.sum(axis=1), 6)
        weights = values[active].sum(axis=0)
        u = np.average(xy[valid, 0], weights=weights)
        retained += values[active].sum()
        interval = profile[active]
        early = round(interval[:5].sum(), 6)
        late = round(interval[-5:].sum(), 6)
        records.append([early, late])
        region = np.round(raw[:, owner == i].sum(axis=1), 6)
        profiles.append([hand, round(u, 4), region.tolist(), profile.tolist()])
    print(f'Fraction of raw signal retained {retained / data[active].sum():.5f}')
    return records, profiles


def strongest(presses):
    loads = np.array(presses)
    shares = loads / loads.sum(axis=1, keepdims=True)
    delta = shares[:, :, 1] - shares[:, :, 0]
    candidates = []
    for a, b in itertools.combinations(range(10), 2):
        x = np.maximum(0, np.minimum(-delta[a], delta[b]))
        y = np.maximum(0, np.minimum(-delta[b], delta[a]))
        candidates.append((float((x + y).sum()), a, b, x, y))
    candidates.sort(key=lambda t: t[0], reverse=True)
    score, a, b, x, y = candidates[0]
    assert score > candidates[1][0]
    assert all(np.sort(d)[-1] > np.sort(d)[-2] for d in [x, y])
    print("Top two scores", score, candidates[1][0])
    print("Contributions in thumb-to-little order", x, y)
    return {"reversal": [[a + 1, DIGITS[x.argmax()]], [b + 1, DIGITS[y.argmax()]]]}


def write_movie(path, clips, orders, ffmpeg):
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", "1320x680", "-framerate", "15", "-i", "-",
           "-an", "-map_metadata", "-1", "-c:v", "libx264", "-crf", "18",
           "-pix_fmt", "yuv420p", "-threads", "4", "-movflags", "+faststart", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for block in range(len(clips)):
            for local in range(30):
                frame = Image.new("RGB", (1320, 680))
                for i, (cam, x, y) in enumerate(VIEWS):
                    source, start = clips[orders[i][block]]
                    t = start + local
                    with Image.open(source / f"camera_{cam}" / f"{t:05}.jpg") as im:
                        frame.paste(im.crop((x, y, x + 660, y + 680)), (660 * i, 0))
                enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg encoding failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory containing both sequences")
    parser.add_argument("output", type=Path, help="output task root, preferably empty")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    assets = args.output / "environment" / "assets"
    tests = args.output / "tests"
    assets.mkdir(exist_ok=True, parents=True)
    tests.mkdir(exist_ok=True, parents=True)
    clips, packets, by_press = [], [], []
    original_windows = []
    projection = None
    for hand in ["left", "right"]:
        folder = args.source / f"press_fingers_high_5x_{hand}"
        meta = json.loads((folder / "metadata.json").read_text())
        assert projection is None or projection == geometry(meta)
        projection = geometry(meta)
        full = np.stack([read_force(folder / "force" / f"{i:05}.pkl")
                         for i in range(meta["num_frames"])])
        runs = presses(full)
        assert len(runs) == 5
        for s in runs:
            mid = (s.start + s.stop) // 2
            assert 0 <= mid - 15 <= s.start < s.stop <= mid + 15 <= len(full)
            clips.append((folder, mid - 15))
            start = mid - 15
            active = slice(s.start - start, s.stop - start)
            original_windows.append(np.arange(active.start, active.stop))
            records, packet = contacts(full[start:start+30], hand, active)
            packets.extend(packet)
            by_press.append(records)
            print(hand, s.start, s.stop)
    # Check that the public regional sums reproduce the original absolute gate.
    for i in (0, 5):
        raw_sum = np.array([p[2] for p in packets[5*i:5*i+25]]).reshape(5, 5, 30).sum(1)
        for j, curve in enumerate(raw_sum):
            on = np.flatnonzero(curve > 0.02 * raw_sum.max())
            assert np.array_equal(on, original_windows[i + j])
    order = list(range(len(clips)))
    random.Random(870863431).shuffle(order)
    other_order = list(range(len(clips)))
    random.Random(633497967).shuffle(other_order)
    random.Random(226033037).shuffle(packets)
    sensor = {"cameras": projection, "contacts": packets}
    (assets / "pad.json").write_text(json.dumps(sensor, indent=2) + "\n")
    gt = strongest([by_press[i] for i in order])
    (tests / "gt.json").write_text(json.dumps(gt) + "\n")
    write_movie(assets / "touch.mp4", clips, (order, other_order), args.ffmpeg)


if __name__ == "__main__":
    main()
