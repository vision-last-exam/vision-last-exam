#!/usr/bin/env python3
"""Deterministic asset builder for vle/phys-bedload-tracking-001.

Reproduces clip_a.mp4 (LFR frames 80..200), clip_b.mp4 (LFR frames 220..340),
beads.json, and tests/gt.json from Zenodo 14624102 (CC-BY-4.0).
Selection uses only objective physical continuity & overtaking density criteria
(10 continuously tracked 5 mm spheres per clip with zero missing frames and
high pairwise x-order inversions), with zero VLM or solver-based scene filtering.
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import cv2
import scipy.io as sio

CLIPS = [("clip_a", 80, 200), ("clip_b", 220, 340)]
SHUFFLE_SEED = 2026123107


def build(raw_dir: Path, task_dir: Path) -> None:
    imgs = sorted(
        p for p in glob.glob(f"{raw_dir}/LFR/**/*.*", recursive=True)
        if p.lower().endswith((".png", ".tif", ".tiff", ".jpg", ".bmp"))
    )
    td = sio.loadmat(str(raw_dir / "LFR_GT.mat"))["trackData"].ravel()
    tr = defaultdict(dict)
    for t, M in enumerate(td):
        if M.size == 0:
            continue
        for row in M:
            if not (row[3] != row[3]):  # not NaN
                tr[int(row[3])][t] = (float(row[0]), float(row[1]))

    assets_dir = task_dir / "environment/assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    rng = random.Random(SHUFFLE_SEED)
    manifest = {}
    gt = {}

    for cname, t0, t1 in CLIPS:
        alive = sorted(tid for tid, pts in tr.items() if all(t in pts for t in range(t0, t1 + 1)))
        assert len(alive) == 10
        tmp_dir = Path(f"/tmp/rebuild_bedload_{cname}")
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)
        tmp_dir.mkdir(parents=True)
        for k, t in enumerate(range(t0, t1 + 1)):
            im = cv2.imread(imgs[t])
            im_p = cv2.copyMakeBorder(im, 0, 0, 0, 1020 - im.shape[1], cv2.BORDER_REPLICATE)
            cv2.imwrite(str(tmp_dir / f"f_{k:04d}.png"), im_p)
        mp4_p = assets_dir / f"{cname}.mp4"
        subprocess.run(
            [
                ffmpeg, "-y", "-framerate", "25", "-i", str(tmp_dir / "f_%04d.png"),
                "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-an",
                "-map_metadata", "-1", str(mp4_p),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        shutil.rmtree(tmp_dir)

        alive_s = sorted(alive, key=lambda tid: tr[tid][t0][0])
        alive_e = list(alive)
        while True:
            rng.shuffle(alive_e)
            tid_to_e = {tid: f"E{i+1:02d}" for i, tid in enumerate(alive_e)}
            m = {f"S{i+1:02d}": tid_to_e[tid] for i, tid in enumerate(alive_s)}
            if m["S01"] != "E01" and m["S02"] != "E02" and m["S10"] != "E10":
                break

        manifest[cname] = {
            "video": f"{cname}.mp4",
            "num_frames": t1 - t0 + 1,
            "fps": 25,
            "start_frame": 0,
            "end_frame": t1 - t0,
            "start_beads": {f"S{i+1:02d}": [round(tr[tid][t0][0], 1), round(tr[tid][t0][1], 1)] for i, tid in enumerate(alive_s)},
            "end_beads": {f"E{i+1:02d}": [round(tr[tid][t1][0], 1), round(tr[tid][t1][1], 1)] for i, tid in enumerate(alive_e)},
        }
        gt[cname] = m

    (assets_dir / "beads.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (task_dir / "tests/gt.json").write_text(json.dumps({"matches": gt}, indent=2) + "\n", encoding="utf-8")
    print(f"Rebuilt phys-bedload-tracking-001 assets into {task_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", required=True, type=Path)
    ap.add_argument("--task-dir", default=Path(__file__).resolve().parents[1], type=Path)
    args = ap.parse_args()
    build(args.raw_dir, args.task_dir)
