#!/usr/bin/env python3
"""
Deterministic authoring build script for vle/med-brightfield-sperm-motility-001.

Constructs:
  - environment/assets/brightfield_motility.mp4
      (1320x1112 = 1320x1080 native brightfield microscopy ROI + 32px status bar,
       30 fps, 9 clips x 120 frames = 1080 frames = 36.0s, silent H.264, <= 25 MiB)
  - environment/assets/clip_manifest.csv
  - tests/gt.json
  - authoring/audit_frames.png
  - authoring/asset_verification.json

All ground-truth counts and motility percentages are derived deterministically
from the official manual CVAT/Labelbox bounding-box + track-ID annotations of:
  DFL-KamLab/HSMV_A-Dataset-of-Human-Sperm-Microscopy-Videos (sys-opt modality,
  CC-BY-4.0, Nature Scientific Data 2026, DOI 10.1038/s41597-026-08776-x).
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK = Path("/work")
OPT_GT = WORK / "opt_gt_cache"
OPT_CLIPS = WORK / "opt_clips"
TASK_DIR = WORK / "task_pkg_v2" / "med-brightfield-sperm-motility-001"

W, H = 1320, 1080
ORIG_W = 1321.0
BAR_H = 32
OUT_H = H + BAR_H  # 1112 (divisible by 8 for H.264)
FPS = 59.940059 / 2.0  # 29.97003 fps (exact 2x temporal stride of 59.94 fps raw capture)
N_FRAMES = 120
FRAME_INDICES = list(range(0, 240, 2))
MIN_TRACK_LEN = 15     # >= 0.5 s observation
MOTILE_VCL_PX_S = 25.0
MOTILE_DISP_PX = 15.0
CRF = 21

# 9 optically matched neutral-gray brightfield recordings (Swift M10DB-MP + Fujifilm X-T10, 200x, unwashed)
# 2 calibration clips + 7 shuffled unseen test clips (complete derangement vs ascending motility%)
CLIP_PLAN = [
    {"clip_id": "CAL_01",  "role": "calibration", "sub": "HC004", "run": "run-038"},
    {"clip_id": "CAL_02",  "role": "calibration", "sub": "HC017", "run": "run-048"},
    {"clip_id": "TEST_01", "role": "test",        "sub": "HC018", "run": "run-045"},
    {"clip_id": "TEST_02", "role": "test",        "sub": "HC010", "run": "run-049"},
    {"clip_id": "TEST_03", "role": "test",        "sub": "HC020", "run": "run-043"},
    {"clip_id": "TEST_04", "role": "test",        "sub": "HC021", "run": "run-045"},
    {"clip_id": "TEST_05", "role": "test",        "sub": "HC007", "run": "run-041"},
    {"clip_id": "TEST_06", "role": "test",        "sub": "HC005", "run": "run-041"},
    {"clip_id": "TEST_07", "role": "test",        "sub": "HC016", "run": "run-072"},
]


def compute_gt_metrics(sub: str, run: str) -> dict[str, float | int]:
    tracks: dict[str, list[tuple[int, float, float]]] = {}
    for t_idx, fi in enumerate(FRAME_INDICES):
        p = OPT_GT / f"{sub}_{run}" / f"frame-{fi}.txt"
        for ln in p.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            parts = ln.split()
            cx = float(parts[1]) * ORIG_W
            cy = float(parts[2]) * H
            tid = parts[5]
            tracks.setdefault(tid, []).append((t_idx, cx, cy))

    mot_tids: set[str] = set()
    imm_tids: set[str] = set()
    for tid, pts in tracks.items():
        pts.sort()
        if len(pts) < MIN_TRACK_LEN:
            continue
        fs = np.array([p[0] for p in pts], dtype=np.float64)
        xy = np.array([[p[1], p[2]] for p in pts], dtype=np.float64)
        dt = (fs[-1] - fs[0]) / FPS
        if dt <= 0:
            continue
        sd = np.linalg.norm(np.diff(xy, axis=0), axis=1)
        df = np.diff(fs)
        if np.any(sd / np.maximum(df, 1.0) > 60.0):
            continue
        vcl = float(np.sum(sd) / dt)
        disp = float(np.linalg.norm(xy[-1] - xy[0]))
        if vcl >= MOTILE_VCL_PX_S and disp >= MOTILE_DISP_PX:
            mot_tids.add(tid)
        else:
            imm_tids.add(tid)

    mot_per_f, imm_per_f = [], []
    for fi in FRAME_INDICES:
        p = OPT_GT / f"{sub}_{run}" / f"frame-{fi}.txt"
        mc, ic = 0, 0
        for ln in p.read_text(encoding="utf-8").splitlines():
            parts = ln.strip().split()
            if len(parts) < 6:
                continue
            if parts[5] in mot_tids:
                mc += 1
            elif parts[5] in imm_tids:
                ic += 1
        mot_per_f.append(mc)
        imm_per_f.append(ic)

    mean_mot = float(np.mean(mot_per_f))
    mean_imm = float(np.mean(imm_per_f))
    mean_tot = mean_mot + mean_imm
    mot_pct = 100.0 * mean_mot / mean_tot if mean_tot > 0 else 0.0
    return {
        "n_motile_tracks": len(mot_tids),
        "n_immotile_tracks": len(imm_tids),
        "mean_motile_per_frame": round(mean_mot, 2),
        "mean_immotile_per_frame": round(mean_imm, 2),
        "mean_total_sperm_count": round(mean_tot, 2),
        "motility_pct": round(mot_pct, 2),
    }


def read_gray_frames(mp4_path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(mp4_path),
        "-frames:v", str(N_FRAMES),
        "-f", "rawvideo", "-pix_fmt", "gray", "-"
    ]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (W * H)
    assert n == N_FRAMES, f"Expected {N_FRAMES} frames in {mp4_path}, got {n}"
    return np.frombuffer(raw[:n * W * H], dtype=np.uint8).reshape(n, H, W)


def make_status_bar(text: str) -> np.ndarray:
    img = Image.new("L", (W, BAR_H), color=12)
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    draw.text((14, 10), text, fill=215, font=font)
    return np.asarray(img, dtype=np.uint8)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    assets_dir = TASK_DIR / "environment" / "assets"
    tests_dir = TASK_DIR / "tests"
    auth_dir = TASK_DIR / "authoring"
    for d in (assets_dir, tests_dir, auth_dir, TASK_DIR / "solution"):
        d.mkdir(parents=True, exist_ok=True)

    clip_records = []
    for idx, item in enumerate(CLIP_PLAN):
        met = compute_gt_metrics(item["sub"], item["run"])
        clip_records.append({
            **item,
            "start_frame": idx * N_FRAMES,
            "end_frame": (idx + 1) * N_FRAMES - 1,
            "num_frames": N_FRAMES,
            "metrics": met,
        })

    out_mp4 = assets_dir / "brightfield_motility.mp4"
    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "gray",
        "-s", f"{W}x{OUT_H}", "-r", "30000/1001", "-i", "-",
        "-an", "-map_metadata", "-1",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(CRF),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    audit_thumbs = []
    frame_stats = {}

    for rec in clip_records:
        cid = rec["clip_id"]
        sub = rec["sub"]
        run = rec["run"]
        m = rec["metrics"]
        frames = read_gray_frames(OPT_CLIPS / f"{sub}_{run}_120f.mp4")

        b0 = np.concatenate([frames[0, 0, :], frames[0, -1, :], frames[0, :, 0], frames[0, :, -1]])
        frame_stats[cid] = {
            "source_subject": sub,
            "source_run": run,
            "mean": round(float(frames.mean()), 2),
            "std": round(float(frames.std()), 2),
            "p05": round(float(np.percentile(frames[::5], 5)), 1),
            "p50": round(float(np.percentile(frames[::5], 50)), 1),
            "p95": round(float(np.percentile(frames[::5], 95)), 1),
            "border_mean_f0": round(float(b0.mean()), 2),
        }

        for fidx in range(N_FRAMES):
            if rec["role"] == "calibration":
                label_txt = (
                    f"{cid}  |  CALIBRATION  |  Motility={m['motility_pct']:.2f}%  "
                    f"Total={m['mean_total_sperm_count']:.2f}  Motile={m['mean_motile_per_frame']:.2f}  "
                    f"Immotile={m['mean_immotile_per_frame']:.2f}  |  frame {fidx:03d}/119"
                )
            else:
                label_txt = f"{cid}  |  TEST  |  200x Brightfield 29.97 fps  |  frame {fidx:03d}/119"
            bar = make_status_bar(label_txt)
            proc.stdin.write(np.vstack([frames[fidx], bar]).tobytes())

        audit_thumbs.append((cid, rec["role"], m, Image.fromarray(frames[60], mode="L").convert("RGB")))

    proc.stdin.close()
    rc = proc.wait()
    assert rc == 0, f"ffmpeg failed with code {rc}"

    size_bytes = out_mp4.stat().st_size
    size_mib = size_bytes / (1024 * 1024)
    print(f"Encoded {out_mp4.name}: {size_mib:.2f} MiB ({size_bytes} bytes)")

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_streams", "-show_format", str(out_mp4),
    ], text=True))
    audio_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    video_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    assert len(audio_streams) == 0, f"Found {len(audio_streams)} audio streams!"
    assert len(video_streams) == 1
    v0 = video_streams[0]
    assert int(v0["width"]) == W and int(v0["height"]) == OUT_H
    assert int(v0["nb_frames"]) == len(CLIP_PLAN) * N_FRAMES

    # Write clip_manifest.csv
    manifest_path = assets_dir / "clip_manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([
            "clip_id", "role", "start_frame", "end_frame", "fps",
            "microscopy_width", "microscopy_height",
            "known_motility_pct", "known_mean_total_sperm_count",
            "known_mean_motile_per_frame", "known_mean_immotile_per_frame",
        ])
        for rec in clip_records:
            m = rec["metrics"]
            if rec["role"] == "calibration":
                writer.writerow([
                    rec["clip_id"], rec["role"], rec["start_frame"], rec["end_frame"], "29.97",
                    W, H,
                    f"{m['motility_pct']:.2f}", f"{m['mean_total_sperm_count']:.2f}",
                    f"{m['mean_motile_per_frame']:.2f}", f"{m['mean_immotile_per_frame']:.2f}",
                ])
            else:
                writer.writerow([
                    rec["clip_id"], rec["role"], rec["start_frame"], rec["end_frame"], "29.97",
                    W, H, "", "", "", "",
                ])

    test_recs = [r for r in clip_records if r["role"] == "test"]
    mot_order = [r["clip_id"] for r in sorted(test_recs, key=lambda r: r["metrics"]["motility_pct"])]
    highest_imm = max(test_recs, key=lambda r: r["metrics"]["mean_immotile_per_frame"])["clip_id"]

    gt = {
        "task_id": "vle/med-brightfield-sperm-motility-001",
        "source_dataset": "DFL-KamLab/HSMV_A-Dataset-of-Human-Sperm-Microscopy-Videos",
        "source_modality": "sys-opt",
        "source_doi": "10.1038/s41597-026-08776-x",
        "source_license": "CC-BY-4.0",
        "kinematic_definition": {
            "fps": round(FPS, 5),
            "min_track_frames": MIN_TRACK_LEN,
            "motile_min_vcl_px_per_s": MOTILE_VCL_PX_S,
            "motile_min_net_disp_px": MOTILE_DISP_PX,
        },
        "motility_ascending_order": mot_order,
        "highest_immotile_clip": highest_imm,
        "motility_pct": {r["clip_id"]: r["metrics"]["motility_pct"] for r in test_recs},
        "mean_total_sperm_count": {r["clip_id"]: r["metrics"]["mean_total_sperm_count"] for r in test_recs},
        "reference_immotile_count": {r["clip_id"]: r["metrics"]["mean_immotile_per_frame"] for r in test_recs},
        "reference_motile_count": {r["clip_id"]: r["metrics"]["mean_motile_per_frame"] for r in test_recs},
        "tolerances": {
            "motility_mae_max_pp": 6.5,
            "motility_max_clip_abs_err_pp": 11.0,
            "total_count_mre_max_pct": 24.0,
            "total_count_max_clip_rel_err_pct": 40.0,
        },
        "provenance_clip_map": {
            r["clip_id"]: {
                "role": r["role"],
                "subject": r["sub"],
                "run": r["run"],
                **r["metrics"],
            }
            for r in clip_records
        },
    }
    (tests_dir / "gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")

    # 3x3 visual audit contact sheet
    tw, th = 480, 392
    sheet = Image.new("RGB", (tw * 3, th * 3), (12, 12, 12))
    draw = ImageDraw.Draw(sheet)
    for idx, (cid, role, m, img) in enumerate(audit_thumbs):
        r, c = divmod(idx, 3)
        sheet.paste(img.resize((tw, th), Image.Resampling.LANCZOS), (c * tw, r * th))
        draw.rectangle([c * tw, r * th, c * tw + tw, r * th + 24], fill=(0, 0, 0))
        hdr = f"{cid} ({role.upper()}) | Mot={m['motility_pct']:.1f}% Tot={m['mean_total_sperm_count']:.1f} Imm={m['mean_immotile_per_frame']:.1f}"
        draw.text((c * tw + 8, r * th + 6), hdr, fill=(240, 240, 240))
    sheet.save(auth_dir / "audit_frames.png")

    verif = {
        "video_file": "environment/assets/brightfield_motility.mp4",
        "sha256": sha256_file(out_mp4),
        "size_bytes": size_bytes,
        "size_mib": round(size_mib, 3),
        "under_25_mib": size_mib <= 25.0,
        "width": int(v0["width"]),
        "height": int(v0["height"]),
        "microscopy_roi": [0, 0, W, H],
        "status_bar_roi": [0, H, W, OUT_H],
        "fps": v0.get("r_frame_rate"),
        "nb_frames": int(v0["nb_frames"]),
        "duration_sec": round(float(probe["format"]["duration"]), 3),
        "audio_stream_count": len(audio_streams),
        "format_tags": probe.get("format", {}).get("tags", {}),
        "per_clip_optical_stats": frame_stats,
        "gt_summary": {
            "motility_ascending_order": mot_order,
            "highest_immotile_clip": highest_imm,
        },
    }
    (auth_dir / "asset_verification.json").write_text(json.dumps(verif, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verif["gt_summary"], indent=2))
    print(f"Size: {size_mib:.2f} MiB, audio_streams={len(audio_streams)}, frames={v0['nb_frames']}")


if __name__ == "__main__":
    main()
