"""Author-only shot list, export pipeline and full-rate identity witness."""
import hashlib
import json
import subprocess
import urllib.request

import cv2
import imageio_ffmpeg
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist, pdist

from reference_solver import CENTER, D4, SIDE, answer, histories, peaks, warp

URL = "https://zenodo.org/api/records/22117193/files/MVI_0959_prueba1_cutted.mp4/content"
PREFIX = 72_000_000
SHA256 = "a669b5061fabcc2c2275c7cbe162b24151c76055b5fc548f01cc33575f61c828"
# Half-open byte ranges. The first contains the MP4 index and main interval.
RANGES = [
    (0, PREFIX, SHA256),
    (135211037, 143027321, "4fe117cc3803426557f1ccff2fbbc102107e01487bbb7727f7cd3bba8ecacf8a"),
    (180343098, 188158536, "0a6d88defcfb514e57f375515fb0bd02cab53bbc79e978c2f74988ca8f42038f"),
]
# clip ID, inclusive native-frame range, crop x/y, D4, contrast and brightness
SHOTS = [
    (9, 60, 156, 116, 49, 3, 0.94, -3),
    (1, 207, 300, 149, 67, 5, 1.04, 4),
    (11, 336, 447, 105, 55, 7, 1.02, -5),
    (8, 492, 600, 138, 42, 0, 0.95, 6),
    (5, 636, 744, 155, 72, 2, 1.06, 2),
    (12, 786, 807, 123, 53, 4, 0.99, 4),
    (6, 840, 888, 159, 45, 6, 0.97, 5),
    (14, 927, 957, 142, 50, 1, 1.07, -3),
    (7, 990, 1044, 132, 44, 0, 0.96, -5),
    (2, 1086, 1191, 121, 58, 7, 1.01, 1),
    (4, 1233, 1254, 157, 51, 3, 1.05, -6),
    (10, 1284, 1317, 137, 45, 5, 0.93, 5),
    (13, 3195, 3264, 139, 49, 4, 1.03, 3),
    (3, 4257, 4320, 130, 68, 2, 0.98, -4),
]
SEEDS = [
    [26, 115], [294, 194], [309, 220], [36, 298], [41, 314], [324, 113],
    [308, 167], [298, 128], [24, 199], [21, 289], [25, 309], [25, 165],
    [324, 177], [325, 212], [309, 185], [324, 195], [25, 148], [305, 147],
    [294, 177], [204, 66], [25, 327], [55, 211], [240, 63], [309, 202],
    [51, 129], [324, 160], [58, 179], [55, 306], [21, 272], [34, 129],
    [38, 207], [271, 76], [50, 194], [322, 143], [23, 182],
]
PAIRS = [
    [9, 11], [4, 11], [14, 28], [18, 26], [1, 35], [14, 21],
    [5, 10], [6, 18], [29, 31], [19, 32], [9, 22], [7, 34],
    [14, 24], [6, 16], [9, 21], [21, 28], [2, 15], [11, 35],
    [10, 35], [19, 22], [1, 17], [8, 34], [28, 31], [22, 29],
    [30, 35], [19, 24], [12, 33], [27, 35], [7, 13], [15, 16],
    [3, 16], [13, 24], [6, 14], [6, 13], [22, 27], [15, 26],
]

NAMES = [f"clip_{s[0]:02}" for s in SHOTS]
ORDER = NAMES[:12]
GAPS = [(b[1]-a[2])//3-1 for a, b in zip(SHOTS[:11], SHOTS[1:12])]


def questions():
    return {"anchor": ORDER[0],
            "seeds": {f"P{i:02}": v for i, v in enumerate(SEEDS, 1)},
            "pairs": {f"E{i:02}": [f"P{a:02}", f"P{b:02}"]
                      for i, (a, b) in enumerate(PAIRS, 1)}}


def camera(k):
    return np.array(SHOTS[k][3:5]), D4[SHOTS[k][5]]


def relative(k):
    a, u = camera(k)
    b, v = camera(k+1)
    code = next(i for i, m in enumerate(D4) if np.array_equal(v.T @ u, m))
    return code, tuple((b-a) @ u)


def local(points, k):
    origin, m = camera(k)
    return (points-origin-CENTER) @ m + CENTER


def source_file(path, local_source):
    """Build a sparse MP4 with the original chunk offsets and checked samples."""
    with path.open("wb") as dest:
        for start, stop, expected in RANGES:
            if local_source:
                with local_source.open("rb") as f:
                    f.seek(start)
                    data = f.read(stop-start)
            else:
                data = bytearray()
                for a in range(start, stop, 1_000_000):
                    b = min(a+1_000_000, stop)-1
                    req = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}"})
                    with urllib.request.urlopen(req, timeout=480) as r:
                        if r.status != 206 or not r.headers["Content-Range"].startswith(f"bytes {a}-{b}/"):
                            raise ValueError("invalid source byte range")
                        data.extend(r.read(b-a+1))
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"checksum mismatch for range [{start}, {stop})")
            dest.seek(start)
            dest.write(data)


def encode(path, images):
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{SIDE}x{SIDE}", "-r", "10", "-i", "-",
        "-an", "-sn", "-dn", "-map_metadata", "-1", "-map_metadata:s:v", "-1",
        "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact",
        "-c:v", "libx264", "-threads", "1", "-preset", "medium", "-qp", "13",
        "-pix_fmt", "yuv420p", "-bsf:v", "filter_units=remove_types=6",
        "-metadata:s:v:0", "encoder=", "-movflags", "+faststart", str(path),
    ], input=np.array(images).tobytes(), check=True)


def export(src, dest):
    cap = cv2.VideoCapture(str(src))
    frame_number = -1
    try:
        for name, (_, first, last, x, y, code, gain, offset) in zip(NAMES, SHOTS):
            if name not in ORDER:
                assert cap.set(cv2.CAP_PROP_POS_FRAMES, first)
                frame_number = first-1
            images = []
            lut = np.clip(np.rint((np.arange(256)-128)*gain+128+offset), 0, 255).astype("uint8")
            while frame_number < last:
                ok, frame = cap.read()
                frame_number += 1
                assert abs(cap.get(cv2.CAP_PROP_POS_MSEC)*.03 - frame_number) < .01
                assert ok and frame.shape == (480, 640, 3)
                if frame_number >= first and (frame_number-first) % 3 == 0:
                    crop = frame[y:y+SIDE, x:x+SIDE]
                    images.append(cv2.LUT(warp(crop, code), lut))
            encode(dest / (name+".mp4"), images)
    finally:
        cap.release()
    (dest / "queries.json").write_text(json.dumps(questions(), indent=2)+"\n")


def native_tracks(source):
    """Link at 30 Hz, before censoring, crops, camera changes or video export."""
    origin, m = camera(0)
    seeds = (np.array(SEEDS)-CENTER) @ m.T + CENTER + origin
    cap = cv2.VideoCapture(str(source))
    start = SHOTS[0][1]
    paths, steps, margins = [], [], []
    try:
        for n in range(SHOTS[11][2]+1):
            ok, frame = cap.read()
            assert ok
            if n < start:
                continue
            green = frame[:, :, 1]
            if n == start:
                patches = [cv2.getRectSubPix(green, (19, 19), tuple(p))
                           for p in seeds.astype(np.float32)]
                template = np.mean(patches, axis=0).round().astype("uint8")
            field = cv2.matchTemplate(green, template, cv2.TM_CCOEFF_NORMED)
            pts = peaks(field, .51, [9, 9])
            if n == start:
                rest = pts[cdist(pts, seeds).min(1) > 7]
                previous = np.vstack([seeds, rest])
            d, idx = cKDTree(pts).query(previous, k=2)
            previous = pts[idx[:, 0]]
            paths.append(previous)
            margins.append(d[:, 1]-d[:, 0])
            steps.append(d[:, 0])
    finally:
        cap.release()
    paths, steps, margins = map(np.array, (paths, steps, margins))
    good = (steps.max(0) < 4) & (margins.min(0) > 5)
    assert good[:35].all()
    paths = paths[:, good]
    sep = min(pdist(p).min() for p in paths)
    assert 2*steps[:, good].max() < sep
    selected = np.concatenate([local(paths[a-start:b-start+1:3, :35], k)
                               for k, (_, a, b, *_) in enumerate(SHOTS[:12])])
    assert np.minimum(selected, SIDE-1-selected).min() > 11
    query = questions()
    truth = answer(query, selected, ORDER, GAPS)
    assert histories(query, selected, 8) == histories(query, selected, 18)
    metrics = {"native_frames": len(paths), "continuous_cohort": paths.shape[1],
               "min_separation_px": float(sep), "max_native_step_px": float(steps[1:, good].max()),
               "min_alternative_margin_px": float(margins[:, good].min()),
               "min_tag_border_distance_px": float(np.minimum(selected, SIDE-1-selected).min()),
               "tagged_native_transitions": (len(paths)-1)*35}
    metrics["blackouts"] = []
    for k, gap in enumerate(GAPS):
        i, j = SHOTS[k][2]-start, SHOTS[k+1][1]-start
        p, q = local(paths[i], k), local(paths[j], k+1)
        visible = (np.minimum.reduce([p, q, SIDE-1-p, SIDE-1-q]).min(1) > 12)
        a, b = paths[i, visible], paths[j, visible]
        ac, bc = a-a.mean(0), b-b.mean(0)
        u, _, vt = np.linalg.svd(ac.T @ bc)
        rotation = u @ vt
        assert np.linalg.det(rotation) > 0
        aligned = ac @ rotation + b.mean(0)
        displacement = np.linalg.norm(bc-ac, axis=1)
        rigid_err = np.linalg.norm(b-aligned, axis=1)
        # Give both static estimators true same-camera correspondences for fitting.
        def misses(pred):
            return int((cKDTree(b).query(pred)[1] != np.arange(len(b))).sum())
        metrics["blackouts"].append({
            "gap": gap, "native_endpoints": [i+start, j+start], "co_visible": len(a),
            "travel_0.6_to_1.3_diameters_after_translation": int(
                ((displacement >= 9.6) & (displacement <= 20.8)).sum()),
            "travel_0.6_to_1.3_diameters_after_rigid": int(
                ((rigid_err >= 9.6) & (rigid_err <= 20.8)).sum()),
            "translation_nn_wrong": misses(ac + b.mean(0)), "rigid_nn_wrong": misses(aligned)})
    return truth, selected, metrics
