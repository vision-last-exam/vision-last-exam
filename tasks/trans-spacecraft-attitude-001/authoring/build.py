"""Rebuild the task from verified FRESH real/ files. No model fitting here."""

import argparse
import hashlib
import io
import json
import struct
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
GROUPS = [
    ["satty-1", "satty-2"],
    ["satty-3"],
    ["satty-4"],
    ["cassini-4"],
    ["soho-3"],
    ["soho-1"],
]
X, Y, WIDTH, HEIGHT = 52, 32, 592, 560
API = "https://zenodo.org/api/records/22955306"
PART = 524288000


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def acquire(root, members):
    """Read only the required ZIP local records. All fit within individual parts."""
    with urllib.request.urlopen(API, timeout=60) as stream:
        record = json.load(stream)
    assert record["metadata"]["license"]["id"] == "cc-by-4.0"

    def download(name):
        path = root / name
        info = members[name]
        if path.is_file() and digest(path.read_bytes()) == info["sha256"]:
            return
        part, start = divmod(info["offset"], PART)
        length = info["length"]
        assert start + length <= PART
        url = f"{API}/files/real.zip.{part + 1:03d}/content"
        request = urllib.request.Request(
            url, headers={"Range": f"bytes={start}-{start + length - 1}"}
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=180) as response:
                    if response.status != 206:
                        raise ValueError("server did not honor byte range")
                    data = response.read(length)
                assert data[:4] == b"PK\3\4"
                n, extra = struct.unpack_from("<HH", data, 26)
                assert data[30 : 30 + n].decode() == name
                raw = zlib.decompress(data[30 + n + extra :], -15)
                assert digest(raw) == info["sha256"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                return
            except (OSError, ValueError, AssertionError, zlib.error):
                if attempt == 3:
                    raise
                time.sleep(3**attempt)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, members))


def cloud(verts, faces):
    """Sample each wireframe polygon on its local unit grid, then voxelize."""
    result = []
    for face in faces:
        xyz = np.asarray(verts)[face]
        off = xyz[0]
        uv = np.linalg.svd(xyz - off, full_matrices=False)[2][:2]
        xy = (xyz - off) @ uv.T
        lo = xy.min(0)
        mask = np.zeros((np.ceil(np.ptp(xy, axis=0)).astype(int) + 1)[::-1], np.uint8)
        cv2.fillPoly(mask, [np.rint((xy - lo) * 16).astype(np.int32)], 1, shift=4)
        result.append(off + (np.argwhere(mask)[:, ::-1] + lo) @ uv)
    return np.unique(np.rint(np.vstack(result)).astype(int), axis=0)


def dump(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":")) + "\n", encoding="ascii")


def build(root, out, manifest):
    for name, info in manifest["members"].items():
        assert digest((root / name).read_bytes()) == info["sha256"], name
    dest = out / "environment/assets"
    for path in (dest, out / "tests", out / "solution"):
        path.mkdir(exist_ok=True, parents=True)
    cfg = {"fixtures": [], "models": [], "canvas": [WIDTH, HEIGHT], "top": []}
    docs = {
        n: json.loads((root / f"real/{n}-far/test.json").read_bytes())
        for group in GROUPS
        for n in group
    }
    for group in GROUPS:
        name = group[0]
        d = docs[name]
        index = ("satty", "cassini", "soho").index(name.split("-")[0])
        if index == len(cfg["models"]):
            vertices = np.asarray(d["wireframe_points"]).round(4)
            points = cloud(vertices, d["wireframe_faces"])
            cfg["models"].append(
                {
                    "landmarks": np.array(d["landmarks_3d"]).round(4).tolist(),
                    "points": points.tolist(),
                }
            )
        poses = np.array([a["pose"] for n in group for a in docs[n]["annotations"]])
        cfg["fixtures"].append(
            {
                "model": index,
                "normal": poses[:, 2, :3].mean(0).round(2).tolist(),
                "depth": float(np.round(poses[0, 2, 3])),
            }
        )
        assert np.ptp(poses[:, 2, 3]) == 0
        K = np.array(d["intrinsics"])
        K[:2, 2] -= [X, Y]
        cfg["camera"] = K.tolist()

    gt = {"frames": []}
    for j, (name, i, lo) in enumerate(manifest["selection"]):
        a = docs[name]["annotations"][i]
        assert a["filename_event"] == f"{i:05d}_event.png"
        m = root / f"real/{name}-far/frames/{i:05d}_event.png"
        rgb = np.asarray(Image.open(io.BytesIO(m.read_bytes())))
        assert rgb.shape == (720, 800, 3) and np.all(rgb == rgb[:, :, :1])
        patch = rgb[Y + lo : Y + lo + 144, X : X + WIDTH, 0]
        Image.fromarray(patch.copy()).save(dest / f"{j:03d}.png", compress_level=9)
        cfg["top"].append(lo)
        profile = next(k for k, g in enumerate(GROUPS) if name in g)
        xy = np.rint(np.array(a["keypoints"]) - [X, Y]).astype(int)
        assert ((xy >= 0) & (xy < [WIDTH, HEIGHT])).all()
        gt["frames"].append({"profile": profile, "xy": xy.tolist()})
    dump(dest / "calibration.json", cfg)
    dump(out / "tests/gt.json", gt)
    oracle = out / "solution/solve.sh"
    oracle.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'END_ANSWER'
"""
        + (out / "tests/gt.json").read_text()
        + "END_ANSWER\n"
    )
    oracle.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="directory containing real/")
    parser.add_argument("out", type=Path, help="empty build directory")
    parser.add_argument(
        "--fetch", action="store_true", help="retrieve missing source members"
    )
    args = parser.parse_args()
    manifest = json.loads((HERE / "source.json").read_text())
    if args.fetch:
        acquire(args.source, manifest["members"])
    build(args.source, args.out, manifest)
