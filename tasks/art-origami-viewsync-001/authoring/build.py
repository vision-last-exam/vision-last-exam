#!/usr/bin/env python3
"""Deterministic single-threaded asset builder for `art-origami-viewsync-001`.

Source: BitRobot/RoboCap-Origami-500 (CC-BY-4.0), single hardware rig `5b36bf78`,
single operator, identical enclosed studio booth, identical square cream origami
folds across 6 consecutive disjoint sessions (`09-51-37` through `09-55-17`, recorded
within 4 minutes on 2026-07-21) with hardware TimeSync Validator PASS reports
(0.000% packet drop, <= 0.7 ms StartDelta/EndDelta closure).
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

TASK_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TASK_DIR.parents[2]
SRC_DIR = REPO_ROOT / "work" / "origami-scout" / "pilot"
ASSETS_DIR = TASK_DIR / "environment" / "assets"
HEADS_DIR = ASSETS_DIR / "heads"
WRISTS_DIR = ASSETS_DIR / "wrists"
TESTS_DIR = TASK_DIR / "tests"
SOL_DIR = TASK_DIR / "solution"
AUTH_DIR = TASK_DIR / "authoring"

SEED = 20261231
FPS = 10
OUT_W, OUT_H = 640, 360
HEAD_DUR = 16.0   # 160 frames (0..159)
WRIST_DUR = 1.5   # 15 frames (0..14)
TOL_FRAMES = 10   # +/- 1.0 s inclusive

# Exact 16:9 workspace desk crop on 1920x1080 head camera (`robocap_video_left_front.mp4`)
HEAD_CROP = "crop=1152:648:384:280"

# 6 strictly disjoint consecutive 16.0 s head sessions from ONE rig (`5b36bf78`)
# recorded back-to-back within 4 minutes, identical square cream paper, staggered
# phase offsets (`t0` in 2.0..9.0 s) so folding stages do not map to fixed frame bins.
RAW_HEADS = [
    ("episode_2026-07-21_09-52-19_5b36bf78", 2.0),
    ("episode_2026-07-21_09-53-53_5b36bf78", 3.0),
    ("episode_2026-07-21_09-53-15_5b36bf78", 5.0),
    ("episode_2026-07-21_09-55-17_5b36bf78", 6.5),
    ("episode_2026-07-21_09-51-37_5b36bf78", 8.0),
    ("episode_2026-07-21_09-54-34_5b36bf78", 9.0),
]

# Balanced bimanual wrist snippets: 1 left + 1 right per head, strictly non-overlapping
# (>= 6.1 s start-to-start), 3 heads left-early and 3 heads right-early, uniformly
# spanning the full valid start_frame domain [7..136] of [0..145] (zero early/late bimodal prior).
# 1.5 s (15 frames @ 10 fps) preserves unmistakable 3D bimanual fold choreography while
# eliminating long-window 1D optical-flow speed correlation shortcuts.
RAW_WRISTS = [
    (0, "left", 0.7),  (0, "right", 7.4),
    (1, "right", 1.8), (1, "left", 9.2),
    (2, "left", 3.1),  (2, "right", 10.6),
    (3, "right", 4.3), (3, "left", 12.1),
    (4, "left", 5.8),  (4, "right", 13.6),
    (5, "right", 2.4), (5, "left", 8.5),
]


def parse_timesync(ep: str) -> dict[str, tuple[float, float]]:
    txt = (SRC_DIR / f"{ep}_ts.txt").read_text(encoding="utf-8")
    out: dict[str, tuple[float, float]] = {}
    for side, tag in [("left", "left_down"), ("right", "right_down")]:
        m = re.search(
            rf"robowrist_segment1_video_{tag}\.mp4\s*\|\s*mp4\s*\|\s*READY\s*\|\s*PASS\s*\|\s*PASS\s*\|\s*([+-]?\d+\.\d+)\s*\|\s*([+-]?\d+\.\d+)",
            txt,
        )
        if not m:
            raise RuntimeError(f"Failed to parse timesync for {ep} {side}")
        out[side] = (float(m.group(1)), float(m.group(2)))
    return out


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def encode_clip(src: Path, dst: Path, start_s: float, dur_s: float, vf_extra: str | None) -> dict:
    vf_parts = []
    if vf_extra:
        vf_parts.append(vf_extra)
    vf_parts.append(f"scale={OUT_W}:{OUT_H}:flags=lanczos")
    vf_parts.append(f"fps={FPS}")
    vf = ",".join(vf_parts)
    n_frames = int(round(dur_s * FPS))
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-threads", "1",
        "-ss", f"{start_s:.4f}",
        "-i", str(src),
        "-frames:v", str(n_frames),
        "-vf", vf,
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-map_metadata", "-1",
        "-fflags", "+bitexact",
        "-flags:v", "+bitexact",
        "-movflags", "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, check=True)
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe", "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", "-count_frames", str(dst),
            ],
            text=True,
        )
    )
    vs = [s for s in probe["streams"] if s.get("codec_type") == "video"][0]
    aud = [s for s in probe["streams"] if s.get("codec_type") == "audio"]
    assert len(aud) == 0, f"Audio stream remained in {dst}"
    nb = int(vs.get("nb_read_frames") or vs.get("nb_frames") or 0)
    assert nb == n_frames, f"{dst.name}: expected {n_frames} frames, got {nb}"
    assert int(vs["width"]) == OUT_W and int(vs["height"]) == OUT_H
    return {
        "file": dst.relative_to(ASSETS_DIR).as_posix(),
        "width": OUT_W,
        "height": OUT_H,
        "fps": FPS,
        "frames": nb,
        "duration_sec": round(float(probe["format"]["duration"]), 4),
        "bytes": dst.stat().st_size,
        "sha256": sha256_file(dst),
    }


def main() -> None:
    HEADS_DIR.mkdir(parents=True, exist_ok=True)
    WRISTS_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOL_DIR.mkdir(parents=True, exist_ok=True)
    AUTH_DIR.mkdir(parents=True, exist_ok=True)

    # Clear old generated clips
    for d in (HEADS_DIR, WRISTS_DIR):
        for p in d.glob("*.mp4"):
            p.unlink()

    rng = random.Random(SEED)
    head_order = list(range(len(RAW_HEADS)))
    rng.shuffle(head_order)
    head_labels = [f"head_{chr(ord('A') + i)}" for i in range(len(RAW_HEADS))]
    raw_to_head_id = {raw_idx: head_labels[pos] for pos, raw_idx in enumerate(head_order)}

    wrist_order = list(range(len(RAW_WRISTS)))
    rng.shuffle(wrist_order)
    wrist_labels = [f"wrist_{i + 1:02d}" for i in range(len(RAW_WRISTS))]

    sync_table = {ep: parse_timesync(ep) for ep in sorted({x[0] for x in RAW_HEADS})}

    manifest_heads = []
    prov_heads = []
    for pos, raw_idx in enumerate(head_order):
        hid = head_labels[pos]
        ep, t0 = RAW_HEADS[raw_idx]
        src = SRC_DIR / f"{ep}_lf.mp4"
        dst = HEADS_DIR / f"{hid}.mp4"
        info = encode_clip(src, dst, t0, HEAD_DUR, HEAD_CROP)
        manifest_heads.append({"id": hid, "file": info["file"], "frames": info["frames"], "fps": FPS})
        prov_heads.append({"id": hid, "episode": ep, "camera": "robocap_video_left_front.mp4", "source_start_sec": t0, "source_end_sec": t0 + HEAD_DUR, "crop": HEAD_CROP, **info})
        print(f"Encoded {hid}: {ep} [{t0:.1f}..{t0+HEAD_DUR:.1f}s] -> {info['bytes']/1024:.1f} KiB")

    manifest_wrists = []
    prov_wrists = []
    gt_alignments = {}
    for pos, raw_widx in enumerate(wrist_order):
        wid = wrist_labels[pos]
        raw_hi, side, off_s = RAW_WRISTS[raw_widx]
        hid = raw_to_head_id[raw_hi]
        ep, head_t0 = RAW_HEADS[raw_hi]
        start_delta, end_delta = sync_table[ep][side]
        # Exact hardware sync verified visually & algebraically: t_wrist = t_head - StartDelta
        wrist_src_t0 = head_t0 + off_s - start_delta
        assert wrist_src_t0 >= 0.0
        suf = "_wl.mp4" if side == "left" else "_wr.mp4"
        cam = f"robowrist_{side}/video_down.mp4"
        src = SRC_DIR / f"{ep}{suf}"
        dst = WRISTS_DIR / f"{wid}.mp4"
        info = encode_clip(src, dst, wrist_src_t0, WRIST_DUR, None)
        start_frame = int(round(off_s * FPS))
        manifest_wrists.append({"id": wid, "file": info["file"], "frames": info["frames"], "fps": FPS})
        gt_alignments[wid] = {"head": hid, "wrist": side, "start_frame": start_frame}
        prov_wrists.append({
            "id": wid,
            "episode": ep,
            "camera": cam,
            "head": hid,
            "wrist": side,
            "offset_sec": off_s,
            "start_frame": start_frame,
            "timesync_start_delta_sec": start_delta,
            "timesync_end_delta_sec": end_delta,
            "wrist_source_start_sec": round(wrist_src_t0, 4),
            "wrist_source_end_sec": round(wrist_src_t0 + WRIST_DUR, 4),
            **info,
        })
        print(f"Encoded {wid}: {hid} {side:5s} +{off_s:4.1f}s (frame {start_frame:3d}, src={wrist_src_t0:.3f}s) -> {info['bytes']/1024:.1f} KiB")

    manifest = {
        "task_id": "art-origami-viewsync-001",
        "fps": FPS,
        "resolution": f"{OUT_W}x{OUT_H}",
        "head_frames": int(HEAD_DUR * FPS),
        "wrist_frames": int(WRIST_DUR * FPS),
        "valid_start_frame_range": [0, int((HEAD_DUR - WRIST_DUR) * FPS)],
        "heads": manifest_heads,
        "wrists": manifest_wrists,
    }
    (ASSETS_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt = {
        "task_id": "art-origami-viewsync-001",
        "tolerance_frames": TOL_FRAMES,
        "valid_heads": head_labels,
        "valid_wrists": ["left", "right"],
        "max_start_frame": int((HEAD_DUR - WRIST_DUR) * FPS),
        "alignments": gt_alignments,
    }
    (TESTS_DIR / "ground_truth.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")

    # Write deterministic oracle solve.sh
    oracle_payload = json.dumps({"alignments": gt_alignments}, indent=2)
    solve_sh = f"""#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /workspace/answer.json
{oracle_payload}
JSON
"""
    solve_path = SOL_DIR / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    solve_path.chmod(0o755)

    total_bytes = sum(p.stat().st_size for p in ASSETS_DIR.rglob("*") if p.is_file())
    prov = {
        "task_id": "art-origami-viewsync-001",
        "dataset": "BitRobot/RoboCap-Origami-500",
        "license": "CC-BY-4.0",
        "hardware_rig": "5b36bf78449afe26",
        "seed": SEED,
        "tolerance_frames": TOL_FRAMES,
        "total_asset_bytes": total_bytes,
        "total_asset_mib": round(total_bytes / (1024 * 1024), 3),
        "heads": prov_heads,
        "wrists": prov_wrists,
    }
    (AUTH_DIR / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
    print(f"\nDONE! Total assets: {total_bytes / (1024*1024):.2f} MiB (18 clips + manifest.json)")


if __name__ == "__main__":
    main()
