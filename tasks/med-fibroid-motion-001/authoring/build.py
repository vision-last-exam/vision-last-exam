#!/usr/bin/env python3
"""Build tasks/med-fibroid-motion-001 from UFUV.zip (MIT, MICCAI 2024 LGRNet).

Deterministic seed: 2026123126.
Selects 10 query sweeps + 6 deduplicated decoy sweeps (max mean-frame corr < 0.70)
from the 49 clean 768x576 UFUV B-mode ultrasound videos (no shortcut-based filtering).
"""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

SEED = 2026123126
EXPECTED_ZIP_SHA256 = "57DD9BA39C640EFEA04460E3A0014DA972FDE55D8715EC883EB89BDD253F7BDF"
ZIP_PATH = Path(
    r"C:\Users\user\.gemini\antigravity\brain\7f11a3a8-b368-4fbd-9c5d-8d199101790e\scratch\ufuv_raw\UFUV.zip"
)
FFMPEG_BIN = r"C:\Users\user\anaconda3\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOLUTION_DIR = TASK_DIR / "solution"
AUTHORING_DIR = TASK_DIR / "authoring"

# Tight interior crop removing probe-head semicircle, bottom pictograms, and side icons
CROP_Y0, CROP_Y1 = 100, 460
CROP_X0, CROP_X1 = 120, 648
OUT_W, OUT_H = 352, 240
FPS = 6
CLIP_START, CLIP_END = 0, 17   # 18 frames (inclusive)
CAND_START, CAND_END = 32, 49  # 18 frames (inclusive), 14-frame blind gap [18..31]
DEDUP_CORR_MAX = 0.70
N_QUERIES = 10
N_DECOYS = 6
N_CANDS = N_QUERIES + N_DECOYS


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def load_crop(z: zipfile.ZipFile, name: str) -> np.ndarray:
    arr = np.array(Image.open(io.BytesIO(z.read(name))).convert("L"))
    return arr[CROP_Y0:CROP_Y1, CROP_X0:CROP_X1]


def standardize_clip(frames: list[np.ndarray]) -> np.ndarray:
    arr = np.stack([cv2.resize(f, (OUT_W, OUT_H), interpolation=cv2.INTER_AREA) for f in frames], axis=0).astype(np.float32)
    arr = (arr - arr.mean()) / (arr.std() + 1e-6) * 48.0 + 128.0
    return np.clip(arr, 0, 255).astype(np.uint8)


def encode_mp4(frames: np.ndarray, out_path: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        for i, fr in enumerate(frames):
            Image.fromarray(fr, mode="L").save(tdir / f"{i:03d}.png")
        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(FPS),
            "-i", str(tdir / "%03d.png"),
            "-an", "-sn", "-dn", "-map_metadata", "-1",
            "-c:v", "libx264", "-preset", "medium", "-crf", "24",
            "-pix_fmt", "yuv420p", "-g", "6",
            "-movflags", "+faststart",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)


def main() -> None:
    print("Verifying UFUV.zip SHA-256...")
    zsha = sha256_file(ZIP_PATH)
    assert zsha == EXPECTED_ZIP_SHA256, f"SHA-256 mismatch: {zsha}"

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOLUTION_DIR.mkdir(parents=True, exist_ok=True)
    AUTHORING_DIR.mkdir(parents=True, exist_ok=True)
    for old in ASSETS_DIR.glob("*.mp4"):
        old.unlink()

    with zipfile.ZipFile(ZIP_PATH) as z:
        vids: dict[tuple[str, str], list[str]] = defaultdict(list)
        for n in z.namelist():
            if n.endswith(".png") and "/images/" in n:
                parts = n.split("/")
                vids[(parts[1], parts[3])].append(n)

        clean: list[tuple[tuple[str, str], list[str], np.ndarray]] = []
        for k in sorted(vids.keys()):
            fs = sorted(vids[k])
            if len(fs) != 50:
                continue
            im0 = Image.open(io.BytesIO(z.read(fs[0])))
            if im0.size != (768, 576):
                continue
            a = load_crop(z, fs[0])
            d = load_crop(z, fs[49])
            if max((a < 3).mean(), (d < 3).mean()) < 0.08:
                # 10-frame temporal mean across full sweep for strict duplicate/same-patient deduplication
                sample_fs = [load_crop(z, fs[j]).astype(np.float32) for j in range(0, 50, 5)]
                mean_f = cv2.resize(np.mean(sample_fs, axis=0), (176, 120))
                mean_n = (mean_f - mean_f.mean()) / (mean_f.std() + 1e-6)
                clean.append((k, fs, mean_n))

        print(f"Eligible clean 768x576 sweeps: {len(clean)}")
        rng = np.random.default_rng(SEED)
        order = rng.permutation(len(clean))

        # Deduplicate only (objective acquisition rule: max endpoint mean-frame corr < 0.70)
        chosen: list[tuple[tuple[str, str], list[str], np.ndarray]] = []
        for idx in order:
            cand = clean[int(idx)]
            if all(float(np.mean(cand[2] * prev[2])) < DEDUP_CORR_MAX for prev in chosen):
                chosen.append(cand)
            if len(chosen) == N_CANDS:
                break
        assert len(chosen) == N_CANDS, f"Only found {len(chosen)} deduplicated videos"

        # First 10 are true queries (sorted by source ID for reproducibility); next 6 are decoys
        true_vids = sorted(chosen[:N_QUERIES], key=lambda x: x[0])
        decoy_vids = sorted(chosen[N_QUERIES:], key=lambda x: x[0])

        # Load & standardize all 16 volumes
        true_vols = []
        for k, fs, _ in true_vids:
            frames = [load_crop(z, f) for f in fs]
            true_vols.append((k, standardize_clip(frames)))
        decoy_vols = []
        for k, fs, _ in decoy_vids:
            frames = [load_crop(z, f) for f in fs]
            decoy_vols.append((k, standardize_clip(frames)))

    # Shuffle candidate labels A..P
    cand_letters = [chr(ord("A") + i) for i in range(N_CANDS)]
    cand_pool = [(f"true_{i:02d}", i, k, vol[CAND_START:CAND_END + 1]) for i, (k, vol) in enumerate(true_vols)]
    cand_pool += [(f"decoy_{i:02d}", -1, k, vol[CAND_START:CAND_END + 1]) for i, (k, vol) in enumerate(decoy_vols)]
    perm = rng.permutation(N_CANDS)
    shuffled_cands = [cand_pool[int(i)] for i in perm]

    gt_matches: dict[str, str] = {}
    asset_hashes: dict[str, dict] = {}

    for i, (k, vol) in enumerate(true_vols):
        clip_id = f"clip_{i + 1:02d}"
        out_p = ASSETS_DIR / f"{clip_id}.mp4"
        encode_mp4(vol[CLIP_START:CLIP_END + 1], out_p)
        asset_hashes[out_p.name] = {
            "role": "query",
            "source_split": k[0],
            "source_video": k[1],
            "frame_range": [CLIP_START, CLIP_END],
            "bytes": out_p.stat().st_size,
            "sha256": sha256_file(out_p),
        }

    for letter, (tag, q_idx, k, frames) in zip(cand_letters, shuffled_cands):
        cand_id = f"cand_{letter}"
        out_p = ASSETS_DIR / f"{cand_id}.mp4"
        encode_mp4(frames, out_p)
        asset_hashes[out_p.name] = {
            "role": "true_continuation" if q_idx >= 0 else "decoy",
            "source_split": k[0],
            "source_video": k[1],
            "frame_range": [CAND_START, CAND_END],
            "bytes": out_p.stat().st_size,
            "sha256": sha256_file(out_p),
        }
        if q_idx >= 0:
            gt_matches[f"clip_{q_idx + 1:02d}"] = cand_id

    # Verify strict 10-entry injective bijection
    assert len(gt_matches) == N_QUERIES
    assert len(set(gt_matches.values())) == N_QUERIES

    # Write tests/gt.json
    (TESTS_DIR / "gt.json").write_text(
        json.dumps({"matches": dict(sorted(gt_matches.items()))}, indent=2) + "\n",
        encoding="utf-8",
    )

    # Write inline literal solution/solve.sh (NOT copying tests/gt.json) with LF endings
    inline_json = json.dumps({"matches": dict(sorted(gt_matches.items()))}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "WORKSPACE_DIR=\"${VLE_WORKSPACE_DIR:-/workspace}\"\n"
        "mkdir -p \"${WORKSPACE_DIR}\"\n"
        "cat <<'EOF' > \"${WORKSPACE_DIR}/answer.json\"\n"
        f"{inline_json}\n"
        "EOF\n"
    )
    (SOLUTION_DIR / "solve.sh").write_bytes(solve_sh.encode("utf-8"))

    # Pairwise mean-frame correlation audit among all 16 chosen videos
    mean_norms = []
    for _, vol in true_vols + decoy_vols:
        m = vol.astype(np.float32).mean(axis=0)
        mean_norms.append((m - m.mean()) / (m.std() + 1e-6))
    max_off = -1.0
    max_pair = None
    all_keys = [f"{k[0]}/{k[1]}" for k, _ in true_vols + decoy_vols]
    for i in range(N_CANDS):
        for j in range(i + 1, N_CANDS):
            r = float(np.mean(mean_norms[i] * mean_norms[j]))
            if r > max_off:
                max_off = r
                max_pair = [all_keys[i], all_keys[j]]

    total_bytes = sum(v["bytes"] for v in asset_hashes.values())
    manifest = {
        "task_id": "med-fibroid-motion-001",
        "seed": SEED,
        "source_platform": "HuggingFace",
        "source_id": "huihuixu/uterine_fibroid_ultrasound_video_segmentation",
        "source_license": "MIT",
        "source_archive": "UFUV.zip",
        "source_archive_sha256": zsha,
        "crop_box_yx": [CROP_Y0, CROP_Y1, CROP_X0, CROP_X1],
        "output_resolution": [OUT_W, OUT_H],
        "fps": FPS,
        "clip_frame_range": [CLIP_START, CLIP_END],
        "blind_gap_frames": [CLIP_END + 1, CAND_START - 1],
        "cand_frame_range": [CAND_START, CAND_END],
        "dedup_corr_max": DEDUP_CORR_MAX,
        "actual_max_pairwise_mean_corr": round(max_off, 4),
        "actual_max_pairwise_pair": max_pair,
        "total_asset_bytes": total_bytes,
        "total_asset_mib": round(total_bytes / (1024 * 1024), 3),
        "gt_matches": dict(sorted(gt_matches.items())),
        "assets": asset_hashes,
    }
    (AUTHORING_DIR / "provenance_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    # Render gt_proof.jpg: 10 matched rows (4 query frames | gap | 4 true continuation frames)
    rows = []
    q_idx_s = [0, 6, 12, 17]
    c_idx_s = [32, 38, 44, 49]
    for i, (k, vol) in enumerate(true_vols):
        clip_id = f"clip_{i + 1:02d}"
        cand_id = gt_matches[clip_id]
        row_imgs = []
        for fi in q_idx_s:
            im = cv2.cvtColor(cv2.resize(vol[fi], (180, 122)), cv2.COLOR_GRAY2RGB)
            cv2.putText(im, f"{clip_id} f{fi:02d}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1)
            row_imgs.append(im)
        div = np.full((122, 6, 3), [255, 200, 0], dtype=np.uint8)
        for fi in c_idx_s:
            im = cv2.cvtColor(cv2.resize(vol[fi], (180, 122)), cv2.COLOR_GRAY2RGB)
            cv2.putText(im, f"{cand_id} f{fi:02d}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (80, 255, 120), 1)
            row_imgs.append(im)
        lbl = Image.new("RGB", (175, 122), (18, 18, 18))
        dr = ImageDraw.Draw(lbl)
        dr.text((8, 28), f"{clip_id} -> {cand_id}", fill=(255, 255, 100))
        dr.text((8, 52), f"{k[0]}/{k[1]}", fill=(180, 220, 255))
        dr.text((8, 76), "gap: f18..f31 (14f)", fill=(200, 200, 200))
        row_imgs.insert(0, np.array(lbl))
        row_imgs.insert(5, div)
        rows.append(np.concatenate(row_imgs, axis=1))
    sheet = Image.fromarray(np.concatenate(rows, axis=0))
    proof_p = AUTHORING_DIR / "gt_proof.jpg"
    sheet.save(proof_p, quality=90)

    print(f"Built {len(asset_hashes)} MP4s, total={total_bytes / (1024 * 1024):.2f} MiB")
    print(f"Max off-diag mean-frame corr: {max_off:.3f} {max_pair}")
    print(f"GT: {json.dumps(dict(sorted(gt_matches.items())))}")
    print(f"Proof sheet: {proof_p}")


if __name__ == "__main__":
    main()
