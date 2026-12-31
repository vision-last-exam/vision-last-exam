"""Rebuild the measurement-based key and optionally re-encode the exact video."""

import argparse
import hashlib
import json
import math
import subprocess as sp
import sys
from itertools import pairwise
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import metrics  # noqa: E402


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source(folder):
    meta = json.loads((ROOT / "authoring/sources.json").read_bytes())
    paths = {}
    for record in meta["files"]:
        path = folder / record["path"]
        assert (
            record["bytes"] == path.stat().st_size and digest(path) == record["sha256"]
        )
        paths[record["path"]] = path
    info = json.loads(paths["meta/info.json"].read_text())
    features = info["features"]
    assert (info["fps"], info["total_frames"], info["total_episodes"]) == (
        30,
        92420,
        30,
    )
    assert features["observation.images.top"]["shape"] == [360, 640, 3]
    assert meta["channels"] == [0, 1, 2, 7, 8, 9]
    assert [features["observation.state"]["names"][i] for i in meta["channels"]] == [
        f"{side}_joint_{j}.pos" for side in ["left", "right"] for j in range(3)
    ]
    videos = sorted(p for k, p in paths.items() if k.startswith("videos/"))
    logs = sorted(str(p) for k, p in paths.items() if k.startswith("data/"))
    episodes = sorted(
        str(p) for k, p in paths.items() if k.startswith("meta/episodes/")
    )
    conn = duckdb.connect()
    bounds = conn.execute(
        """SELECT episode_index, length, dataset_from_index, dataset_to_index, "videos/observation.images.top/file_index", "videos/observation.images.top/from_timestamp", "videos/observation.images.top/to_timestamp" FROM read_parquet(?) ORDER BY episode_index""",
        [episodes],
    ).fetchall()
    data = conn.execute(
        """SELECT "index", episode_index, frame_index, "observation.state" FROM read_parquet(?) ORDER BY "index" """,
        [logs],
    ).fetchall()
    assert len(data) == 92420 and len(bounds) == 30
    rows = []
    cut = [0]
    for i, (num, size, lo, hi, which, t0, t1) in enumerate(bounds):
        assert num == i and lo == cut[-1] and hi == lo + size and which == (i >= 10)
        first = 46138 if which else 0
        assert first + round(t0 * 30) == lo and first + round(t1 * 30) == hi
        for offset, (idx, ep, j, state) in enumerate(data[lo:hi]):
            assert (idx, ep, j) == (len(rows), num, offset)
            rows.append([state[k] for k in [0, 1, 2, 7, 8, 9]])
        cut.append(hi)
    assert cut[-1] == 92420 and cut[10] == 46138
    assert [digest(ROOT / "environment/assets/input.mp4")] == [meta["media_sha256"]]
    return videos, cut, rows


def frames(cut):
    offsets = [
        t for first, last in ((0, 46138), (46138, 92420)) for t in range(first, last, 3)
    ]
    starts = np.searchsorted(offsets, cut).tolist()
    assert len(offsets) == 30808 and starts[10] == 15380
    return offsets, starts


def pivot(a, b, c):
    # Forward chain in its local pitch plane, then rotate about the base.
    re = 20 - 264 * math.cos(b)
    he = 113.5 + 264 * math.sin(b)
    radius = math.fsum([re, 245 * math.cos(c - b), -60 * math.sin(c - b)])
    height = math.fsum([he, 60 * math.cos(c - b), 245 * math.sin(c - b)])
    return radius * math.cos(a), radius * math.sin(a), height


def key(q, cut, offsets, starts, dt=0):
    path = []
    lengths = []
    for i in range(10, 30):
        length = (starts[i + 1] - starts[i]) // 10
        lengths.append(length)
        for j in range(length):
            t = starts[i] + 10 * j
            group = []
            for ix in offsets[t : t + 10]:
                measured = q[max(cut[i], min(ix + dt, cut[i + 1] - 1))]
                group.append(pivot(*measured[:3]) + pivot(*measured[3:]))
            path.append(
                [round(math.fsum(col) / 10) for col in zip(*group, strict=True)]
            )
    return dict(path=path, blocks=lengths)


def axes_chain(samples, shape):
    """Yaw around +z, shoulder around +y, elbow around -y. Units are mm."""
    a, b, c = np.moveaxis(samples, -1, 0)
    zero, one = np.zeros_like(a), np.ones_like(a)

    def matrix(rows):
        return np.stack([np.stack(values, axis=-1) for values in rows], axis=-2)

    def pitch(angle):
        cs, sn = np.cos(angle), np.sin(angle)
        return matrix(((cs, zero, sn), (zero, one, zero), (-sn, zero, cs)))

    co, si = np.cos(a), np.sin(a)
    yaw = matrix(((co, -si, zero), (si, co, zero), (zero, zero, one)))
    s, e, w = np.asarray(shape)
    elbow = pitch(-c) @ (w - e)
    wrist = s + (pitch(b) @ (e - s + elbow)[..., None])[..., 0]
    return (yaw @ wrist[..., None])[..., 0]


def check_rotations(data, indices, record, truth):
    """Independently reconstruct the scheduled windows via 3 x 3 rotations."""
    q = np.asarray(data).reshape(-1, 2, 3)
    p = axes_chain(q, [[20, 0, 113.5], [-244, 0, 113.5], [1, 0, 173.5]])
    # Home X and Z of the pitch axes in the manufacturer's spec (sources.json).
    # The Y coordinates locate points along each axis. Intersect with local y=0.
    spec = axes_chain(
        q,
        [
            [19.9995838252, 0, 113.500073464],
            [-243.999910734, 0, 113.499286305],
            [0.998363430751, 0, 173.500121101],
        ],
    )
    delta = np.linalg.norm(p - spec, axis=-1).max()
    assert delta < 0.01
    starts = record["starts"][10:]

    origin = np.concatenate(
        [np.arange(left, right - 9, 10, dtype=int) for left, right in pairwise(starts)]
    )
    assert origin.shape == (1535,)
    select = np.asarray(indices)[origin[:, None] + np.arange(10)]
    assert not any(t >= starts[0] for t, *rest in record["calibration"])
    answer = p[select].mean(axis=1).round().astype(int).reshape(-1, 6)
    assert np.array_equal(answer, truth["path"])
    print(
        "rotation reconstruction agrees on",
        answer.size,
        "integers, maximum change with unrounded home X,Z in mm",
        round(float(delta), 6),
    )


def clocks(cut, q, record, truth):
    indices, starts = frames(cut)
    assert starts == record["starts"]
    anchors = [row[0] for row in record["calibration"]]
    assert sorted(set(anchors)) == anchors and len(anchors) == 787
    assert (
        set(range(0, starts[10], 20)) <= set(anchors)
        and min(anchors) == 0
        and max(anchors) < starts[10]
    )
    for i, *value in record["calibration"]:
        assert value == [round(v * 1e6) for v in q[indices[i]]]
    assert key(q, cut, indices, starts) == truth
    check_rotations(q, indices, record, truth)
    assert sum(truth["blocks"]) == 1535 and len(truth["path"]) == 1535
    print(
        "source records",
        len(q),
        "sampled frames",
        len(indices),
        "anchors",
        len(anchors),
    )
    print("exact agreement on", len(truth["path"]) * 6, "private coordinates")
    for delta in (0, -1, 1, -2, 2, -3, 3):
        moved = key(q, cut, indices, starts, delta)
        test = metrics(moved["path"], truth)
        print(
            "source offset",
            delta,
            "paired",
            test["paired"],
            "min local",
            round(min(z["paired"] / z["blocks"] for z in test["takes"]), 5),
            "failed counters",
            sum(not a["drift_ok"] for z in test["takes"] for a in z["arms"]),
            "reward",
            test["reward"],
            flush=True,
        )


def render(videos, out):
    """Decode every third exposure in each file before concatenation."""
    assert not out.exists()
    encode = [
        "ffmpeg",
        "-nostdin",
        "-n",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-video_size",
        "320x180",
        "-pixel_format",
        "yuv420p",
        "-framerate",
        "10",
        "-i",
        "pipe:0",
        "-an",
        "-map_metadata",
        "-1",
        "-r",
        "10",
        "-fps_mode",
        "cfr",
        "-threads",
        "4",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "27",
        "-movflags",
        "+faststart",
        "-x264-params",
        "open-gop=0:keyint=100:min-keyint=100:scenecut=0",
        "-pix_fmt",
        "yuv420p",
        str(out),
    ]
    with sp.Popen(encode, stdin=sp.PIPE) as encoder:
        for video in videos:
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-n",
                "-loglevel",
                "error",
                "-threads",
                "3",
                "-i",
                str(video),
                "-an",
                "-map_metadata",
                "-1",
                "-vf",
                r"select=not(mod(n\,3)),setpts=N/10/TB,scale=320:180:flags=area,format=yuv420p",
                "-r",
                "10",
                "-fps_mode",
                "cfr",
                "-threads",
                "1",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
            sp.run(cmd, stdout=encoder.stdin, check=True)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("encoding failed")
    print(
        "rebuilt",
        digest(out),
        "identical bytes",
        digest(out) == digest(ROOT / "environment/assets/input.mp4"),
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    arg.add_argument("root", type=Path)
    arg.add_argument("--render", type=Path)
    ns = arg.parse_args()
    videos, cut, q = source(ns.root)
    clocks(
        cut,
        q,
        json.loads((ROOT / "environment/assets/recorder.json").read_text()),
        json.loads((ROOT / "tests/gt.json").read_text()),
    )
    if ns.render:
        render(videos, ns.render)
