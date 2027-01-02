"""Measure coordinate precision and image-plane scale from the original grasp records."""
from pathlib import Path
import hashlib
import io
import json
import sys
import runpy
import zipfile

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist
from scipy.spatial.transform import Rotation


HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"


def matrix(poses):
    # ContactPose rotations are [w, x, y, z] and translations are in metres.
    rotation = np.asarray([p["rotation"] for p in poses])
    return (Rotation.from_quat(rotation[:, [1, 2, 3, 0]]).as_matrix(),
            np.asarray([p["translation"] for p in poses]))


def image_scale(annotation):
    """Convert each tip's average pixel residual to a transverse length scale."""
    hand = annotation["hands"][1]
    p = np.asarray(hand["joints"])[4::4]
    r, t = matrix([f["oTw"] for f in annotation["frames"]])
    world = (p[None, :, :] - t[:, None, :]) @ r
    scales = []
    for camera in annotation["cameras"].values():
        if not camera["valid"]:
            continue
        axes, origin = matrix([camera["wTc"]])
        z = ((world - origin) @ axes)[:, :, 2]
        k = camera["K"]
        assert z.min() > 0
        scales.append(1000 * z / np.sqrt(k["fx"] * k["fy"]))
    # Keep a single value per fingertip, regardless of the recording length.
    residuals = np.asarray(hand["avg_reprojection_errors"])[4::4]
    return residuals * np.median(np.vstack(scales), axis=0)


def measure(source):
    meta = json.loads((HERE / "source.json").read_text())
    archive = source / "grasps.zip"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == meta["data"]["grasps.zip"]
    target = int(meta["source_id"].removeprefix("full").split("_")[0])
    others, case, local_error = [], [], []
    offsets = []
    lift = runpy.run_path(str(HERE.parent / "solution" / "compute.py"))["lift"]
    with zipfile.ZipFile(archive) as grasps:
        for obj, spec in meta["items"].items():
            poses = json.loads((ASSETS / ("object_" + obj) / "hands.json").read_text())
            points, _ = lift(ASSETS / ("object_" + obj))
            tree = cKDTree(points)
            for index, subject in enumerate(spec["candidate_order"], 1):
                raw = grasps.read(f"grasps/full{subject}_use/{obj}.zip")
                with zipfile.ZipFile(io.BytesIO(raw)) as item:
                    ann = json.loads(item.read(obj + "/annotations.json"))
                assert ann["participant"] == subject
                hand = ann["hands"][1]
                world = np.asarray(hand["joints"])[4::4] * 1000
                local = np.asarray(poses[f"S{index:02d}"])[4::4]
                local_error.extend(abs(pdist(world) - pdist(local)))
                if subject == target:
                    case.extend(image_scale(ann))
                else:
                    others.extend(image_scale(ann))
                    # The same object model is used for all participants.
                    distances, _ = tree.query(world - spec["origin_mm"])
                    offsets.append(distances)
    assert len(others) == 640 and len(case) == 20
    standoff = np.sqrt(np.mean(np.square(offsets), axis=1))
    return {
        "other_grips": len(offsets),
        "other_tips_below_1mm": int((np.asarray(offsets) < 1).sum()),
        "other_grips_below_1mm_rms": int((standoff < 1).sum()),
        "min_other_grip_rms_mm": float(standoff.min()),
        "tip_pairs": len(local_error),
        "max_pair_storage_error_mm": float(np.max(local_error)),
        "reference_group": describe(others),
        "test_case": describe(case),
    }


def describe(x):
    return {"tips": len(x), "median_mm": float(np.median(x)),
            "rms_mm": float(np.mean(np.square(x)) ** 0.5),
            "p95_mm": float(np.percentile(x, 95)),
            "max_mm": float(np.max(x))}


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1])), indent=2))
