"""Deterministic asset + ground-truth builder for `trans-swir-drones-001`.

Reads raw monochrome SWIR PNG sequences and official MOT ground-truth annotations
from the AMIST2026 IR Multi-Drone Dataset (Zenodo 10.5281/zenodo.23544070, CC-BY-4.0),
crops strictly inside the active sensor aperture (x=[292, 1628), y=[4, 1076)) to remove
pillarbox borders, resizes to 960x768, encodes 12 anonymized silent H.264 MP4 clips
(`clip_01.mp4` .. `clip_12.mp4`) with stripped metadata, and emits `tests/ground_truth.json`.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
from pathlib import Path
import cv2

X0, X1, Y0, Y1 = 292, 1628, 4, 1076
OUT_W, OUT_H = 960, 768
SX = OUT_W / (X1 - X0)
SY = OUT_H / (Y1 - Y0)
FPS = 15
CRF = 22
POS_TOL_PX = 20.0

# Deterministic anonymized ordering with non-periodic drone counts:
# [2, 0, 5, 2, 3, 2, 2, 0, 2, 2, 5, 2] -> 27 persistent quadcopters, 2 true negatives, 3 planes, 6 birds
ROSTER = [
    ("clip_01", "Location_C_afternoon_SWIR_2_Drones_Tiny_NoPlane_Bird_Sky_Background_415", 1, 100),
    ("clip_02", "Location_A.1_afternoon_SWIR_0_Drones_Undefined_Plane_NoBird_Sky_Background_072", 21, 62),
    ("clip_03", "Location_A.1_morning_SWIR_5_Drones_Undefined_Plane_NoBird_Sky_Background_833", 11, 77),
    ("clip_04", "Location_D_afternoon_SWIR_2_Drones_Large_NoPlane_NoBird_Tree_Background_669", 50, 94),
    ("clip_05", "Location_A.1_night_SWIR_3_Drones_Medium_NoPlane_NoBird_Sky_Background_098", 25, 135),
    ("clip_06", "Location_C_afternoon_SWIR_2_Drones_Medium_NoPlane_Bird_Sky_Background_416", 1, 61),
    ("clip_07", "Location_C_night_SWIR_2_Drones_Medium_NoPlane_NoBird_Sky_Background_421", 1, 76),
    ("clip_08", "Location_D_afternoon_SWIR_0_Drones_Undefined_NoPlane_NoBird_Tree_Background_667", 1, 45),
    ("clip_09", "Location_C_afternoon_SWIR_2_Drones_Medium_Plane_NoBird_Sky_Background_413", 11, 153),
    ("clip_10", "Location_C_afternoon_SWIR_2_Drones_Tiny_NoPlane_NoBird_Sky_Background_410", 50, 138),
    ("clip_11", "Location_A.1_morning_SWIR_5_Drones_Undefined_NoPlane_NoBird_Sky_Background_834", 21, 131),
    ("clip_12", "Location_C_afternoon_SWIR_2_Drones_Medium_NoPlane_Bird_Sky_Background_417", 1, 81),
]


def get_ffmpeg() -> str:
    ff = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
    if ff:
        return ff
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def build(src_root: Path, task_root: Path) -> None:
    assets_dir = task_root / "environment" / "assets"
    tests_dir = task_root / "tests"
    assets_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg()

    gt_clips: dict[str, list[dict]] = {}
    clip_meta: dict[str, dict] = {}
    total_bytes = 0
    total_frames = 0

    for cid, seq, f1, f2 in ROSTER:
        T = f2 - f1 + 1
        mid = T // 2
        seq_dir = src_root / "seqs" / seq
        # AMIST2026 stores 1-indexed gt frame f as frame_{(f-1)*5:06d}.PNG (5-frame sampling step)
        want = [str(seq_dir / f"frame_{(f - 1) * 5:06d}.PNG") for f in range(f1, f2 + 1)]
        for p in want:
            assert os.path.isfile(p), f"{cid}: missing source frame {p}"

        out_mp4 = assets_dir / f"{cid}.mp4"
        cmd = [
            ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "gray",
            "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
            "-an", "-map_metadata", "-1", "-fflags", "+bitexact",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", str(CRF), "-preset", "slow",
            "-movflags", "+faststart", str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        assert proc.stdin is not None
        for pf in want:
            im = cv2.imread(pf, cv2.IMREAD_GRAYSCALE)
            assert im is not None, f"Failed to read {pf}"
            crop = im[Y0:Y1, X0:X1]
            resized = cv2.resize(crop, (OUT_W, OUT_H), interpolation=cv2.INTER_AREA)
            proc.stdin.write(resized.tobytes())
        proc.stdin.close()
        rc = proc.wait()
        assert rc == 0, f"ffmpeg failed on {cid} with rc={rc}"

        sz = out_mp4.stat().st_size
        total_bytes += sz
        total_frames += T

        # Extract official AMIST2026 MOT ground truth (class 1 = drone)
        gt_file = src_root / "gts" / f"{seq}.txt"
        drones: dict[int, dict[int, tuple[float, float]]] = {}
        for line in gt_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            ps = line.strip().split(",")
            fr, tid, cls = int(ps[0]), int(ps[1]), int(ps[7])
            if f1 <= fr <= f2 and cls == 1:
                cx = (float(ps[2]) + float(ps[4]) / 2.0 - X0) * SX
                cy = (float(ps[3]) + float(ps[5]) / 2.0 - Y0) * SY
                assert 0.0 <= cx < OUT_W and 0.0 <= cy < OUT_H, f"{cid} D{tid} f={fr} OOB ({cx},{cy})"
                drones.setdefault(tid, {})[fr - f1] = (cx, cy)

        tracks = []
        for tid in sorted(drones):
            g = drones[tid]
            assert len(g) == T, f"{cid} D{tid}: incomplete span {len(g)}/{T}"
            tracks.append({
                "start": [round(g[0][0], 2), round(g[0][1], 2)],
                "mid": [round(g[mid][0], 2), round(g[mid][1], 2)],
                "end": [round(g[T - 1][0], 2), round(g[T - 1][1], 2)],
            })
        tracks.sort(key=lambda r: (r["start"][0], r["start"][1]))
        gt_clips[cid] = tracks
        clip_meta[cid] = {"frames": T, "mid_frame": mid, "n_drones": len(tracks), "bytes": sz}
        print(f"[BUILD] {cid}.mp4: {T:3d}f, {len(tracks)} drones, {sz/1048576:.2f} MiB")

    gt_doc = {
        "width": OUT_W,
        "height": OUT_H,
        "fps": FPS,
        "pos_tol_px": POS_TOL_PX,
        "clips": gt_clips,
    }
    (tests_dir / "ground_truth.json").write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")
    print(f"DONE: 12 clips, {total_frames} frames ({total_frames/FPS:.2f}s), {total_bytes/1048576:.2f} MiB total")


if __name__ == "__main__":
    task_root = Path(__file__).resolve().parents[1]
    src_root = Path(os.environ.get("AMIST_SRC_DIR", "work/amist2026-peek"))
    build(src_root, task_root)
