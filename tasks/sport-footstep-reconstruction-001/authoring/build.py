"""Prepare continuous dual-view footage and independent Vicon records from WMCG."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
from scipy.ndimage import find_objects, gaussian_filter1d, label

N_CAL, N_TEST = 12, 48
SIDES = "LR"


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def load_markers(path):
    names = path.read_text().splitlines()[3].split()[2:]
    data = np.genfromtxt(path, skip_header=5, delimiter="\t")
    assert np.allclose(data[:, 1], np.arange(len(data)) / 100)
    return {name: data[:, 2 + i * 3:5 + i * 3] for i, name in enumerate(names)}


def footfalls(markers):
    found = []
    for side in SIDES:
        heel, toe = (markers[side + key] for key in ("HEE", "TOE"))
        smooth = gaussian_filter1d(heel, 2, axis=0)
        speed = np.linalg.norm(np.gradient(smooth, axis=0), axis=1) * 100
        contact = (speed < 120) & (heel[:, 1] < 100)
        for sl, in find_objects(label(contact)[0]):
            if sl.stop - sl.start < 12:
                continue
            # X,Z form the ground plane. The native Y coordinate is vertical.
            p = np.median(heel[sl], axis=0)[[0, 2]]
            d = np.median(toe[sl] - heel[sl], axis=0)[[0, 2]]
            mid = sl.start + sl.stop - 1  # 5 ms ticks
            found.append((mid, side, p, np.arctan2(d[1], d[0]), sl))
    # Skip the two initial standing plateaus. Keep their last pose as a datum.
    events = sorted(found, key=lambda row: row[0])[1:2 + N_CAL + N_TEST]
    assert "".join(e[1] for e in events) == "L" + "RL" * ((N_CAL + N_TEST) // 2)
    return events


def body_axes(markers, side):
    def m(key):
        return markers[side + key]

    ankle = (m("ANK") + m("_ANK_med")) / 2
    knee = (m("KNE") + m("_Knee_med")) / 2
    up = unit(knee - ankle)
    across = (m("ANK") - m("_ANK_med")) * (1 if side == "L" else -1)
    z = unit(np.cross(across, up))
    # Orthonormal right-handed frame. Columns are expressed in lab coordinates.
    axes = np.stack((np.cross(-up, z), -up, z), axis=-1)
    return axes


def rotate_back(v, angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, s], [-s, c]]) @ v


def make_records(markers, events, order):
    frames = {s: body_axes(markers, s) for s in SIDES}
    groups = {s: np.stack([markers[s + k] for k in ("ANK", "_ANK_med", "KNE", "_Knee_med")],
                          axis=1) for s in SIDES}
    vectors = {}
    for side, g in groups.items():
        across = unit(g[:, 0] - g[:, 1])
        up = unit(g[:, 2:].mean(axis=1) - g[:, :2].mean(axis=1))
        vectors[side] = np.stack([across, up], axis=1)
    records = []
    for prev, event in zip(events, events[1:]):
        mid, side, _, _, sl = event
        center = round(mid / 2)
        a = prev[2] + event[2]
        origin = np.array([a[0], 0.0, a[1]]) / 2
        v = event[2] - prev[2]
        forward = np.array([v[0], 0.0, v[1]]) / np.linalg.norm(v)
        up = np.array([0.0, 1.0, 0.0])
        axes = np.stack([forward, up, np.cross(forward, up)], axis=-1)

        # Standardized shoe segments in one common floor plane (mm). A
        # constant span avoids a duplicated foot-length key across packets.
        segments = {}
        for _, name, heel, angle, _ in (prev, event):
            start = np.array([heel[0], 0.0, heel[1]])
            end = start + 270 * np.array([np.cos(angle), 0.0, np.sin(angle)])
            segments[name] = ((np.stack([start, end]) - origin) @ axes).round(3).tolist()
        # Keep identical key order for both feet, independent of which landed.
        rec = {
            "frame_gap": round(mid * 0.15) - round(prev[0] * 0.15) if records else 0,
            "stance": side,
            "soles": {s: segments[s] for s in SIDES},
        }
        for s in SIDES:
            interior = slice(sl.start + 4, sl.stop - 4)
            rec[s] = (vectors[s][interior] @ frames[s][center]).round(6).tolist()
        records.append(rec)
    # Independent reference: directly project absolute heel measurements. Never
    # integrate the public step records, use RGB tracking, or run the solver.
    _, _, start, heading, _ = events[N_CAL]
    targets = [rotate_back(e[2] - start, heading).round(3).tolist()
               for e in events[N_CAL + 1:]]
    evidence = {
        "first_center_frame": 15,
        "calibration": records[:N_CAL],
        "packets": [records[N_CAL + i] for i in order],
    }
    return evidence, targets


def make_video(left, right, events, out):
    cams = [cv2.VideoCapture(str(p)) for p in (left, right)]
    frames = range(round(events[1][0] * 0.15) - 15, round(events[-1][0] * 0.15) + 16)
    for cam in cams:
        assert cam.isOpened() and abs(cam.get(cv2.CAP_PROP_FPS) - 30) < 1e-4
    command = [
        "ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s:v", "1024x288", "-r", "30", "-i", "-", "-an", "-map_metadata", "-1",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "16",
        "-pix_fmt", "yuv420p", "-fflags", "+bitexact", "-flags:v", "+bitexact", str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        index = -1
        for target in frames:
            while index < target:
                for cam in cams:
                    if not cam.grab():
                        raise RuntimeError(f"decode failed at frame {index + 1}")
                index += 1
            images = []
            for cam in cams:
                ok, image = cam.retrieve()
                if not ok:
                    raise RuntimeError(f"decode failed at frame {index}")
                images.append(cv2.resize(image, (512, 288), interpolation=cv2.INTER_AREA))
            encoder.stdin.write(np.hstack(images).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")
    for cam in cams:
        cam.release()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("markers", type=Path)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    assets, tests = args.output / "environment/assets", args.output / "tests"
    for folder in [assets, tests]:
        folder.mkdir(parents=True, exist_ok=True)
    markers = load_markers(args.markers)
    events = footfalls(markers)
    order = json.loads(Path(__file__).with_name("permutation.json").read_text())
    assert sorted(order) == list(range(N_TEST))
    evidence, targets = make_records(markers, events, order)
    for path, data in [(assets / "records.json", evidence), (tests / "gt.json", {"heels_mm": targets})]:
        path.write_text(json.dumps(data, allow_nan=False) + "\n")
    make_video(args.left, args.right, events, assets / "walk.mp4")


if __name__ == "__main__":
    main()
