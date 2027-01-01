#!/usr/bin/env python3
"""Build the STrack dense-microcolony lineage clips, founders and ground truth.

Ground truth is derived ONLY from the dataset's per-frame expert instance
segmentation masks (manual_segmentation_masks).  Consecutive frames are linked
by an exact dynamic program that maximises the summed intersection-over-min-area
(IoM) under the biological constraint that every mother yields one or two
daughters and every daughter has exactly one mother.  No image-processing
prediction and no solver output is used for ground truth.

Run with the host scientific python:
    /ssd2/wangyuji/.venv/bin/python3 authoring/build.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SOURCE_ROOT = Path("/ssd1/wangyuji/VLE/materials/48_bio_bacteria/extracted")
TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
TESTS = TASK / "tests"
SOLUTION = TASK / "solution"
AUTHORING = TASK / "authoring"

OUT_SIDE = 448
PAD = 36
FPS = 1

# Each clip starts on a frame whose colony has exactly four cells; all of them
# are designated founders.  Windows were selected in Phase 0 because every
# frame-to-frame link in the window is unambiguous (see lineage_audit.json).
CLIPS = [
    dict(clip="clip_01", species="Pveronii", dataset="Time-lapse_dataset5", frames=(8, 14)),
    dict(clip="clip_02", species="Lysobacter", dataset="Time-lapse_dataset1", frames=(9, 14)),
    dict(clip="clip_03", species="Pputida", dataset="Time-lapse_dataset4", frames=(6, 10)),
    dict(clip="clip_04", species="Lysobacter", dataset="Time-lapse_dataset3", frames=(7, 11)),
    dict(clip="clip_05", species="Pveronii", dataset="Time-lapse_dataset3", frames=(7, 11)),
]


def labels(mask: np.ndarray) -> list[int]:
    return [int(v) for v in np.unique(mask) if v != 0]


def iom_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    la, lb = labels(a), labels(b)
    m = np.zeros((len(la), len(lb)), dtype=np.float64)
    for i, x in enumerate(la):
        ma = a == x
        for j, y in enumerate(lb):
            mb = b == y
            inter = int((ma & mb).sum())
            m[i, j] = inter / max(1, min(int(ma.sum()), int(mb.sum())))
    return m


def best_assignment(m: np.ndarray):
    """Exact DP: every row (mother) takes one or two distinct columns."""
    n, cols = m.shape
    if cols < n or cols > 2 * n:
        raise ValueError(f"impossible cardinality {n}->{cols}")

    @lru_cache(maxsize=None)
    def dp(i: int, mask: int):
        if i == n:
            return (0.0, ()) if mask == (1 << cols) - 1 else (-1e9, None)
        remaining = cols - mask.bit_count()
        if remaining < (n - i) or remaining > 2 * (n - i):
            return (-1e9, None)
        free = [j for j in range(cols) if not (mask >> j) & 1]
        best = (-1e9, None)
        for a in free:
            c, asg = dp(i + 1, mask | (1 << a))
            if c > -1e8 and c + m[i, a] > best[0]:
                best = (c + m[i, a], ((a,),) + asg)
        for x in range(len(free)):
            for y in range(x + 1, len(free)):
                a, b = free[x], free[y]
                c, asg = dp(i + 1, mask | (1 << a) | (1 << b))
                if c > -1e8 and c + m[i, a] + m[i, b] > best[0]:
                    best = (c + m[i, a] + m[i, b], ((a, b),) + asg)
        return best

    return dp(0, 0)


def best_and_second(m: np.ndarray):
    n, cols = m.shape
    memo: dict = {}

    def dp2(i: int, mask: int):
        if i == n:
            return [(0.0, ())] if mask == (1 << cols) - 1 else []
        key = (i, mask)
        if key in memo:
            return memo[key]
        remaining = cols - mask.bit_count()
        if remaining < (n - i) or remaining > 2 * (n - i):
            return []
        free = [j for j in range(cols) if not (mask >> j) & 1]
        cands = []
        for a in free:
            for c, asg in dp2(i + 1, mask | (1 << a)):
                cands.append((c + m[i, a], ((a,),) + asg))
        for x in range(len(free)):
            for y in range(x + 1, len(free)):
                a, b = free[x], free[y]
                for c, asg in dp2(i + 1, mask | (1 << a) | (1 << b)):
                    cands.append((c + m[i, a] + m[i, b], ((a, b),) + asg))
        cands.sort(key=lambda z: -z[0])
        out, seen = [], set()
        for c, asg in cands:
            if asg in seen:
                continue
            seen.add(asg)
            out.append((c, asg))
            if len(out) >= 2:
                break
        memo[key] = out
        return out

    return dp2(0, 0)


def centroid(mask: np.ndarray, label: int, x0: int, y0: int, side: int):
    ys, xs = np.where(mask == label)
    sx = float(OUT_SIDE) / side
    cx = (float(xs.mean()) - x0 + 0.5) * sx - 0.5
    cy = (float(ys.mean()) - y0 + 0.5) * sx - 0.5
    return [round(cx, 3), round(cy, 3)]


def union_bbox(masks):
    ys, xs = np.where(np.any([m > 0 for m in masks], axis=0))
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())


def crop_window(masks):
    xmin, xmax, ymin, ymax = union_bbox(masks)
    x0 = max(0, xmin - PAD)
    x1 = min(512, xmax + PAD)
    y0 = max(0, ymin - PAD)
    y1 = min(512, ymax + PAD)
    side = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    x0 = max(0, min(512 - side, cx - side // 2))
    y0 = max(0, min(512 - side, cy - side // 2))
    return x0, y0, side


def encode_clip(frames8: list[np.ndarray], out_path: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        for i, frame in enumerate(frames8):
            Image.fromarray(frame).save(Path(td) / f"f{i:03d}.png")
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(FPS),
            "-i", str(Path(td) / "f%03d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "10",
            "-pix_fmt", "yuv420p", "-an", "-map_metadata", "-1",
            "-fflags", "+bitexact", "-flags:v", "+bitexact",
            "-movflags", "+faststart",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    TESTS.mkdir(parents=True, exist_ok=True)
    SOLUTION.mkdir(parents=True, exist_ok=True)
    manifest = {"clips": {}}
    gt = {"clips": {}, "centroid_tolerance_px": 8}
    golden = {"clips": {}}
    audit = []

    for spec in CLIPS:
        clip = spec["clip"]
        fa, fb = spec["frames"]
        mdir = SOURCE_ROOT / spec["species"] / spec["dataset"] / "manual_segmentation_masks"
        rdir = SOURCE_ROOT / spec["species"] / spec["dataset"] / "raw_images"
        mfiles = sorted(glob.glob(str(mdir / "*.tif")))
        rfiles = sorted(glob.glob(str(rdir / "*.tif")))
        assert len(mfiles) == len(rfiles)
        for mf, rf in zip(mfiles, rfiles):
            mm = re.search(r"position(\d+)_time(\d+)", os.path.basename(mf))
            rm = re.search(r"position(\d+)_time(\d+)", os.path.basename(rf))
            assert mm and rm and mm.groups() == rm.groups(), (mf, rf)

        masks = [np.array(Image.open(f)) for f in mfiles[fa:fb + 1]]
        raws = [np.array(Image.open(f)).astype(np.float32) for f in rfiles[fa:fb + 1]]
        n_frames = fb - fa + 1
        x0, y0, side = crop_window(masks)

        stack = np.stack([r[y0:y0 + side, x0:x0 + side] for r in raws])
        lo, hi = np.percentile(stack, 1), np.percentile(stack, 99.5)
        frames8 = []
        for r in raws:
            g = np.clip((r[y0:y0 + side, x0:x0 + side] - lo) / max(1.0, hi - lo), 0, 1) * 255.0
            g = cv2.resize(g.astype(np.uint8), (OUT_SIDE, OUT_SIDE), interpolation=cv2.INTER_CUBIC)
            frames8.append(g)
        out_mp4 = ASSETS / f"{clip}.mp4"
        encode_clip(frames8, out_mp4)

        # ---- lineage from expert masks -------------------------------------
        parent: dict = {}
        transitions = []
        for t in range(n_frames - 1):
            a, b = masks[t], masks[t + 1]
            la, lb = labels(a), labels(b)
            m = iom_matrix(a, b)
            total, asg = best_assignment(m)
            top2 = best_and_second(m)
            second = top2[1][0] if len(top2) > 1 else None
            links = []
            for i, js in enumerate(asg):
                for j in js:
                    alt = np.delete(m[:, j], i)
                    alt_best = float(alt.max()) if len(alt) else 0.0
                    links.append(dict(prev=la[i], next=lb[j], iom=float(m[i, j]),
                                      margin=float(m[i, j] - alt_best)))
                parent[(t, la[i])] = [(t + 1, lb[j]) for j in js]
            transitions.append(dict(
                frame=t, n_prev=len(la), n_next=len(lb),
                mean_iom=float(total / m.shape[1]),
                second_best_delta=float((top2[0][0] - second) / m.shape[1]) if second is not None else None,
                min_iom=min(x["iom"] for x in links),
                min_margin=min(x["margin"] for x in links),
                daughter_counts=[len(x) for x in asg],
                links=links,
            ))

        def descendants(node, target):
            cur = [node]
            for _ in range(node[0], target):
                nxt = []
                for n in cur:
                    nxt.extend(parent.get(n, []))
                cur = nxt
            return cur

        founders = []
        for label in labels(masks[0]):
            final = descendants((0, label), n_frames - 1)
            first = None
            per_frame = []
            for k in range(n_frames):
                n = len(descendants((0, label), k))
                per_frame.append(n)
                if n >= 2 and first is None:
                    first = k
            founders.append(dict(
                label=label,
                frame0_centroid=centroid(masks[0], label, x0, y0, side),
                division_count=len(final) - 1,
                first_division_frame=first,
                final_descendants=len(final),
                final_centroids=[centroid(masks[-1], lab, x0, y0, side) for _, lab in final],
                descendants_by_frame=per_frame,
            ))
        founders.sort(key=lambda f: (f["frame0_centroid"][1], f["frame0_centroid"][0]))
        for idx, f in enumerate(founders, start=1):
            f["id"] = f"F{idx}"

        manifest["clips"][clip] = dict(
            frames=n_frames,
            fps=FPS,
            frame_size=[OUT_SIDE, OUT_SIDE],
            founders=[dict(id=f["id"], x=f["frame0_centroid"][0], y=f["frame0_centroid"][1])
                      for f in founders],
        )
        gt["clips"][clip] = dict(
            last_frame=n_frames - 1,
            founders={f["id"]: dict(
                division_count=f["division_count"],
                first_division_frame=f["first_division_frame"],
                final_descendants=f["final_descendants"],
                final_centroids=f["final_centroids"],
            ) for f in founders},
        )
        golden["clips"][clip] = dict(
            founders={f["id"]: dict(
                division_count=f["division_count"],
                first_division_frame=f["first_division_frame"],
                final_descendants=f["final_descendants"],
                final_centroids=f["final_centroids"],
            ) for f in founders},
        )
        audit.append(dict(
            clip=clip, species=spec["species"], dataset=spec["dataset"],
            source_frames=[fa, fb],
            counts=[int(m.max()) for m in masks],
            crop=dict(x0=x0, y0=y0, side=side, out=OUT_SIDE,
                      intensity=[float(lo), float(hi)]),
            transitions=transitions,
            founders=[{k: f[k] for k in ("id", "label", "frame0_centroid", "division_count",
                                         "first_division_frame", "final_descendants",
                                         "final_centroids", "descendants_by_frame")} for f in founders],
        ))
        print(f"{clip}: {spec['species']}/{spec['dataset']} frames {fa}..{fb} counts "
              f"{[int(m.max()) for m in masks]} crop {(x0, y0, side)} -> {out_mp4.name}")

    (ASSETS / "founders.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (TESTS / "gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")
    (SOLUTION / "golden_answer.json").write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
    (AUTHORING / "lineage_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")

    # ---- decode round-trip sanity check ---------------------------------
    for spec in CLIPS:
        path = ASSETS / f"{spec['clip']}.mp4"
        cap = cv2.VideoCapture(str(path))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        assert n == spec["frames"][1] - spec["frames"][0] + 1, (path, n)
        assert (w, h) == (OUT_SIDE, OUT_SIDE), (path, w, h)
    print("all clips encoded and frame counts verified")


if __name__ == "__main__":
    build()
