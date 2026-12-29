"""Author-only conversion of archived RGB-D observations and rigid poses.

No solution code is imported. Run in a scratch area, never in /workspace.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation, Slerp

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "selection.json").read_text())
SOURCES = json.loads((HERE / "sources.json").read_text())
BODIES = (
    "TransparentBoxWith4Markers",
    "CreditCardWith4Markers",
    "BlackEdge01With4Makers",
)
CAMERA = (
    "AsusXtionCameraFrame",
    "/camera_link",
    "/camera_rgb_frame",
    "/camera_rgb_optical_frame",
)
STATE = "foldingrule_joint_states.csv"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def get(source, name, fetch):
    meta = SOURCES[name]
    p = source / name
    if not p.exists() and fetch:
        tmp = source / (name + ".download")
        extra = ["-r", f"0-{meta['size'] - 1}"] if meta.get("range_only") else []
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "1600",
                "--retry",
                "3",
                "--max-filesize",
                str(meta["size"]),
                *extra,
                meta["url"],
                "-o",
                str(tmp),
            ],
            check=True,
        )
        if digest(tmp) != meta["sha256"]:
            raise RuntimeError("Download checksum mismatch: " + name)
        tmp.replace(p)
    if (
        not p.is_file()
        or p.stat().st_size != meta["size"]
        or digest(p) != meta["sha256"]
    ):
        raise RuntimeError("Missing or incorrect archive: " + name)
    return p


def extract(p, folder, only_calibration=False):
    folder.mkdir(exist_ok=True, parents=True)
    depths = {}
    texts = {}
    images = {}
    with tarfile.open(p, "r|gz") as z:
        for member in z:
            if not member.isfile():
                continue
            name = Path(member.name).name
            if name.endswith(".csv"):
                texts[name] = z.extractfile(member).read().decode()
                if p.name.endswith(".start") and name == STATE:
                    return texts, images, depths
            elif (
                not only_calibration
                and "/camera_rgb/" in member.name
                and name.endswith(".png")
            ):
                idx, stamp = Path(name).stem.split("-")
                path = folder / f"{int(idx):06d}.png"
                path.write_bytes(z.extractfile(member).read())
                images[int(idx)] = float(stamp)
            elif (
                not only_calibration
                and "/camera_depth_registered/" in member.name
                and name.endswith(".txt")
            ):
                stamp = float(Path(name).stem.split("-")[1])
                arr = np.fromstring(z.extractfile(member).read(), sep=" ").reshape(
                    480, 640
                )
                values = arr[113::4, 1::4]
                mm = np.rint(np.nan_to_num(values, nan=0) * 1000).astype("uint16")
                mm[:20, :20] = 0
                depths[stamp] = mm
    return texts, images, depths


def transforms(texts):
    rows = list(csv.reader(io.StringIO(texts["tf.csv"])))[1:]
    return {
        k: np.asarray(
            [[int(x[2]) * 1e-9] + list(map(float, x[5:12])) for x in rows if x[4] == k]
        )
        for k in BODIES + CAMERA
    }


def markers(texts):
    rows = list(csv.reader(io.StringIO(texts["cortex_marker_array.csv"])))
    header, values = rows[0], rows[1:]
    t = np.asarray([int(x[2]) for x in values]) * 1e-9
    points = {}
    for idx, k in enumerate(header):
        if not k.endswith(".ns"):
            continue
        choices = [j for j, a in enumerate(header) if a.startswith(k[:-3] + ".points")]
        points[values[0][idx]] = np.asarray(
            [[x[j] for j in choices] for x in values], float
        ).reshape(len(t), -1, 3)
    return t, [points[n.replace("Makers", "Markers")] for n in BODIES]


def recorded(texts):
    rows = list(csv.reader(io.StringIO(texts[STATE])))[1:]
    # Some original rows at the tail have only j_0_1. Reading column 7
    # as angle B in that case would actually read an unrelated value.
    rows = [r for r in rows if r[4:6] == ["j_0_1", "j_1_2"]]
    return np.asarray([int(x[2]) * 1e-9 for x in rows]), np.degrees(
        np.asarray([r[6:8] for r in rows], float)
    )


def model_joints(path):
    with tarfile.open(path) as z:
        model = ET.fromstring(
            z.extractfile(
                "foldingrule/configuration_2017-06-01/foldingrule.urdf"
            ).read()
        )
    joints = []
    for j, f in zip(
        model.findall("joint[@type='revolute']"), model.findall("joint[@type='fixed']")
    ):
        point = np.fromstring(j.find("origin").get("xyz"), sep=" ")
        axis = np.fromstring(j.find("axis").get("xyz"), sep=" ")
        trans = np.fromstring(f.find("origin").get("xyz"), sep=" ")
        rot = Rotation.from_euler(
            "xyz", np.fromstring(f.find("origin").get("rpy"), sep=" ")
        ).as_matrix()
        joints.append((point, axis, trans, rot))
    assert len(joints) == 2
    return joints


def calibration(texts, tr):
    A = np.eye(4)
    for k in CAMERA:
        row = tr[k][0]
        r = np.eye(4)
        r[:3, :3] = Rotation.from_quat(row[4:]).as_matrix()
        r[:3, 3] = row[1:4]
        A = A @ r
    info = next(csv.DictReader(io.StringIO(texts["camera_rgb_camera_info.csv"])))
    K = np.array([float(info[f"field.P{i}"]) for i in range(12)]).reshape(3, 4)[:, :3]
    K[1, 2] -= 112
    return np.linalg.inv(A)[:3, :], K


def infer_rig(texts, joints):
    tr = transforms(texts)
    times, pts = markers(texts)
    _, K = calibration(texts, tr)
    static = []
    for link, w in zip(BODIES, pts):
        data = tr[link]
        ix = np.argmin(abs(data[:, 0, None] - times[None, :10]), axis=0)
        pose = data[ix]
        local = (w[:10] - pose[:, None, 1:4]) @ Rotation.from_quat(
            pose[:, 4:]
        ).as_matrix()
        static.append(np.median(local, axis=0))
    (o1, v1, b1, R1), (o2, v2, b2, R2) = joints
    outer = [
        (-b1 @ R1, -v1 @ R1, (static[0] - o1 - b1) @ R1),
        (o2, v2, static[2] @ R2.T + b2 + o2),
    ]
    rig = {
        "K": K.round(6).tolist(),
        "registration_offset_px": [5.5, 4.5],
        "center_markers_mm": (1000 * static[1]).round(3).tolist(),
        "joints": {},
    }
    for label, (origin, axis, zero) in zip(("clear", "black"), outer):
        rig["joints"][label] = {
            "origin_mm": (1000 * origin).round(4).tolist(),
            "axis": axis.round(10).tolist(),
            "marker_zero_mm": (zero * 1000).round(3).tolist(),
        }
    return rig


def middle_poses(tr, extrinsic, t):
    rows = tr[BODIES[1]]
    times, index = np.unique(rows[:, 0], return_index=True)
    d = rows[index]
    rot = Slerp(times, Rotation.from_quat(d[:, 4:]))(
        t.clip(times[0], times[-1])
    ).as_matrix()
    pos = np.stack([np.interp(t, times, x) for x in d[:, 1:4].T], axis=1)
    rc = extrinsic[:, :3] @ rot
    tc = 1000 * (pos @ extrinsic[:, :3].T + extrinsic[:, 3])
    return np.concatenate([rc, tc[:, :, None]], axis=2).round(7)


def angles_by_time(tr, joints):
    # Timestamp intersection is essential: row numbers can diverge after a lost observation.
    by_time = [np.unique(tr[k][:, 0], return_index=True) for k in BODIES]
    t = np.intersect1d(np.intersect1d(by_time[0][0], by_time[1][0]), by_time[2][0])
    rows = [
        tr[k][idx[np.searchsorted(times, t)]]
        for k, (times, idx) in zip(BODIES, by_time)
    ]
    values = []
    for i, (o, u, d, _) in enumerate(joints):
        p, c = rows[i : i + 2]
        vec = Rotation.from_quat(p[:, 4:]).inv().apply(c[:, 1:4] - p[:, 1:4]) - o
        zero = d - (d @ u) * u
        angle = np.degrees(np.arctan2(vec @ np.cross(u, zero), vec @ zero))
        values.append(angle)
    return t, np.column_stack(values)


def interp(t, v, x):
    return np.stack([np.interp(x, t, col) for col in v.T], axis=1)


def rgb_encode(images, destination):
    raw = images.parent / "encoded.mp4"
    common = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    subprocess.run(
        [
            *common,
            "-framerate",
            "30",
            "-pattern_type",
            "glob",
            "-i",
            str(images / "*.png"),
            "-map_metadata",
            "-1",
            "-an",
            "-vf",
            "crop=640:368:0:112,drawbox=0:0:80:80:black:t=fill",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "3",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "slow",
            "-x264-params",
            "threads=3:lookahead-threads=1",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-movflags",
            "+faststart",
            str(raw),
        ],
        check=True,
    )
    subprocess.run(
        [
            *common,
            "-i",
            str(raw),
            "-c:v",
            "copy",
            "-an",
            "-bsf:v",
            "filter_units=remove_types=6",
            "-map_metadata",
            "-1",
            "-metadata:s:v",
            "encoder=",
            "-fflags",
            "+bitexact",
            "-movflags",
            "+faststart",
            str(destination),
        ],
        check=True,
    )


def write(path, data):
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")


def screen(texts):
    clock, angles = recorded(texts)
    n = len(list(csv.reader(io.StringIO(texts[STATE])))) - 1
    span = float(np.ptp(angles, axis=0).min())
    jump = float(abs(np.diff(angles, axis=0)).max())
    return {
        "min_span_deg": span,
        "max_step_deg": jump,
        "valid_motion_and_coverage": bool(
            span >= 30 and jump <= 10 and n - len(clock) <= 10
        ),
        "incomplete_rows": n - len(clock),
        "samples": len(clock),
    }


def build(source, out, fetch):
    source.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    paths = {name: get(source, name, fetch) for name in SOURCES}
    joints = model_joints(paths["foldingrule.tar.gz"])
    target = out / "environment/assets"
    target.mkdir(exist_ok=True, parents=True)
    (out / "tests").mkdir(exist_ok=True)
    truth = {}
    takes = {}
    audit = {}
    screening = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cal = extract(paths["foldingrule07_o.tar.gz"], tmp, True)[0]
        rig = infer_rig(cal, joints)
        for k in [1, 6]:
            rec = extract(paths[f"foldingrule{k:02d}_o.tar.gz.start"], tmp, True)[0]
            screening[str(k)] = screen(rec)
        screening["7"] = screen(cal)
    (target / "rig.json").write_text(json.dumps(rig, indent=2) + "\n")
    for job in PLAN["jobs"]:
        key = job["id"]
        print("Rebuilding", key, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "frames"
            data, images, depth = extract(paths[job["source"]], folder)
            rgb_encode(folder, target / f"{key}.mp4")
        screening[str(int(job["source"][11:13]))] = screen(data)
        assert sorted(images) == list(range(job["count"]))
        t = np.array([images[j] for j in sorted(images)])
        assert np.diff(t).min() > 0.03 and np.diff(t).max() < 0.037
        times = np.array(sorted(depth))
        td = times[np.argmin(abs(t[:, None] - times), axis=1)]
        dep = np.vstack([depth[tick] for tick in td])
        dp = target / f"{key}_depth.png"
        Image.fromarray(dep).save(dp, compress_level=9)
        assert np.array_equal(dep, np.asarray(Image.open(dp)))
        tr = transforms(data)
        cam, K = calibration(data, tr)
        assert np.allclose(K, rig["K"])
        M = middle_poses(tr, cam, td)
        mt, points = markers(data)
        valid = np.isfinite(np.concatenate(points, axis=1)).all(axis=(1, 2))
        frames = np.arange(PLAN["first_frame"], len(t) - PLAN["tail"], PLAN["stride"])
        use = np.array(
            [np.all(valid[abs(mt - t[k]) <= PLAN["guard_s"]]) for k in frames]
        )
        ids = frames[use]
        assert (
            ids.tolist() == job["anchors"]
            and frames[~use].tolist() == job["guard_rejected"]
        )
        takes[key] = {
            "query_frames": ids.tolist(),
            "rgb_ms": np.rint((t - t[0]) * 1000).astype(int).tolist(),
            "depth_ms": np.rint((td - t[0]) * 1000).astype(int).tolist(),
            "M": M.tolist(),
        }
        ts, angles = angles_by_time(tr, joints)
        windows = ids[:, None] + np.arange(-2, 3)
        assert t[windows].min() > ts.min() and t[windows].max() < ts.max()
        values = interp(ts, angles, t)[windows].mean(1)
        assert np.isfinite(values).all() and np.max(abs(values)) <= 150
        truth[key] = values.round(6).tolist()
        jt, published = recorded(data)
        archived = interp(jt, published, t)[windows].mean(1)
        lag = np.searchsorted(ts, t[windows])
        diff = abs(interp(jt, published, t) - interp(ts, angles, t))
        audit[key] = {
            "nframes": len(t),
            "query_count": len(ids),
            "rejected_frames": frames[~use].tolist(),
            "max_sensor_interval_ms": float(1000 * np.max(ts[lag] - ts[lag - 1])),
            "max_rgb_depth_delta_ms": float(1000 * abs(td - t).max()),
            "raw_table_vs_timestamped_max_scored_deg": np.max(
                abs(archived - values), axis=0
            ).tolist(),
            "raw_table_vs_timestamped_max_all_rgb_deg": diff.max(0).tolist(),
        }
    write(target / "takes.json", takes)
    write(out / "tests/gt.json", truth)
    for p in target.iterdir():
        if p.is_file() and not p.is_symlink():
            os.utime(p, (1609459200, 1609459200))
    (out / "source_check.json").write_text(
        json.dumps({"screening": screening, "records": audit}, indent=2) + "\n"
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("cache", type=Path)
    args.add_argument("output", type=Path)
    args.add_argument(
        "--fetch",
        action="store_true",
        help="Allow retrieval of public source data from Zenodo.",
    )
    cfg = args.parse_args()
    if cfg.output.exists() and any(cfg.output.iterdir()):
        args.error("Use a new or empty output directory.")
    build(cfg.cache, cfg.output, cfg.fetch)
