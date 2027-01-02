#!/usr/bin/env python3
"""
Deterministic builder for VLE task: phys-pool-boiling-power-001.

Source dataset:
  UARK-NED3/PoolBoiling-HighSpeedVideo (Dryad DOI: 10.5061/dryad.kh18932mw)
  Primary article: International Journal of Heat and Mass Transfer 255, 127894 (2025)
  License: CC0 1.0 (Public Domain Dedication)

Outputs (inside task root):
  - environment/assets/rig_a.mp4        (SSi-HFE, 600x864, 30 fps, 35 s, silent, 7x150 frames)
  - environment/assets/rig_b.mp4        (FCu-H2O, 832x632, 30 fps, 35 s, silent, 7x150 frames)
  - environment/assets/clip_manifest.csv
  - tests/gt.json
  - authoring/audit_frames.png
  - authoring/asset_verification.json
"""
import csv
import hashlib
import json
import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HF_BASE = "https://huggingface.co/datasets/UARK-NED3/PoolBoiling-HighSpeedVideo/resolve/main"
TASK_DIR = Path(os.environ.get("TASK_DIR", "/vle/tasks/phys-pool-boiling-power-001"))
CACHE_DIR = Path(os.environ.get("CACHE_DIR", "/cache"))

RIG_A_CLIPS = [
    ("A_CAL_1",   "calibration", "6W",  6.0,  "nucleate"),
    ("A_CAL_2",   "calibration", "18W", 18.0, "nucleate"),
    ("A_CAL_3",   "calibration", "42W", 42.0, "nucleate"),
    ("A_TEST_01", "test",        "30W", 30.0, "nucleate"),
    ("A_TEST_02", "test",        "12W", 12.0, "nucleate"),
    ("A_TEST_03", "test",        "36W", 36.0, "nucleate"),
    ("A_TEST_04", "test",        "24W", 24.0, "nucleate"),
]

RIG_B_CLIPS = [
    ("B_CAL_1",   "calibration", "15W",  15.0,  "nucleate"),
    ("B_CAL_2",   "calibration", "100W", 100.0, "nucleate"),
    ("B_CAL_3",   "calibration", "200W", 200.0, "nucleate"),
    ("B_TEST_01", "test",        "150W", 150.0, "nucleate"),
    ("B_TEST_02", "test",        "220W", 220.0, "film_boiling"),
    ("B_TEST_03", "test",        "30W",  30.0,  "nucleate"),
    ("B_TEST_04", "test",        "60W",  60.0,  "nucleate"),
]

FRAMES_PER_CLIP = 150
BAR_H = 32


def ensure_contiguous_clip(regime: str, load_str: str, ss_sec: str, dur_sec: str, stride: int) -> Path:
    cdir = CACHE_DIR / f"{regime}_contig"
    cdir.mkdir(parents=True, exist_ok=True)
    dst = cdir / f"{load_str}_s{stride}_n{FRAMES_PER_CLIP}.mp4"
    if dst.exists() and dst.stat().st_size > 10000:
        return dst
    url = f"{HF_BASE}/{regime}/{load_str}.mp4"
    cmd = [
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-ss", ss_sec, "-i", url,
        "-t", dur_sec,
        "-vf", f"select='not(mod(n,{stride}))',setpts=N/30/TB",
        "-frames:v", str(FRAMES_PER_CLIP),
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-an",
        str(dst),
    ]
    print(f"Fetching contiguous {regime}/{load_str} (ss={ss_sec}s, dur={dur_sec}s, stride={stride})...", flush=True)
    subprocess.run(cmd, check=True)
    return dst


def read_gray_frames(path: Path) -> np.ndarray:
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(path),
    ]).decode().strip()
    w, h = map(int, probe.split("x"))
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
        "-f", "rawvideo", "-pix_fmt", "gray", "-",
    ])
    t = len(raw) // (w * h)
    return np.frombuffer(raw[: t * w * h], dtype=np.uint8).reshape(t, h, w)


def render_bar(width: int, text: str) -> np.ndarray:
    im = Image.new("L", (width, BAR_H), color=18)
    dr = ImageDraw.Draw(im)
    dr.line([(0, 0), (width - 1, 0)], fill=80, width=1)
    dr.text((12, 9), text, fill=235)
    return np.asarray(im, dtype=np.uint8)


def build_rig_video(
    rig_label: str,
    regime: str,
    clips_spec: list,
    ss_sec: str,
    dur_sec: str,
    stride: int,
    out_mp4: Path,
    crf: int,
) -> tuple[list[dict], list[Image.Image]]:
    manifest_rows = []
    audit_thumbs = []
    raw_clips = []
    for clip_id, role, load_str, power_w, b_regime in clips_spec:
        src = ensure_contiguous_clip(regime, load_str, ss_sec, dur_sec, stride)
        frames = read_gray_frames(src)
        assert frames.shape[0] == FRAMES_PER_CLIP, f"{clip_id}: got {frames.shape[0]} frames"
        raw_clips.append((clip_id, role, load_str, power_w, b_regime, frames))

    h, w = raw_clips[0][5].shape[1], raw_clips[0][5].shape[2]
    out_h = h + BAR_H
    assert out_h % 2 == 0 and w % 2 == 0

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "gray",
        "-s", f"{w}x{out_h}", "-r", "30", "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-map_metadata", "-1", "-fflags", "+bitexact", "-an",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cur_frame = 0
    for clip_id, role, load_str, power_w, b_regime, frames in raw_clips:
        start_f = cur_frame
        end_f = cur_frame + FRAMES_PER_CLIP - 1
        label_suffix = f" | CAL {power_w:.1f} W" if role == "calibration" else " | TEST"
        for i in range(FRAMES_PER_CLIP):
            bar = render_bar(w, f"{rig_label} | {clip_id}{label_suffix} | FRAME {i+1:03d}/{FRAMES_PER_CLIP}")
            stacked = np.vstack([frames[i], bar])
            proc.stdin.write(stacked.tobytes())
        cur_frame += FRAMES_PER_CLIP
        manifest_rows.append({
            "video_file": out_mp4.name,
            "rig": rig_label,
            "clip_id": clip_id,
            "role": role,
            "start_frame": start_f,
            "end_frame": end_f,
            "num_frames": FRAMES_PER_CLIP,
            "playback_fps": 30,
            "native_frame_stride": stride,
            "known_power_w": f"{power_w:.1f}" if role == "calibration" else "",
        })
        # Audit thumbnail (mid frame with bar)
        mid = np.vstack([frames[FRAMES_PER_CLIP // 2], render_bar(w, f"{clip_id} ({load_str})")])
        audit_thumbs.append(Image.fromarray(mid).convert("RGB"))

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed with rc={rc} for {out_mp4}")
    return manifest_rows, audit_thumbs


def extract_features_from_encoded(mp4_path: Path, manifest_rows: list[dict], crop_y: int) -> dict:
    full = read_gray_frames(mp4_path)
    out = {}
    for row in manifest_rows:
        cid = row["clip_id"]
        s, e = int(row["start_frame"]), int(row["end_frame"])
        roi = full[s : e + 1, :crop_y, :].astype(np.float32)
        T = roi.shape[0]
        p95 = float(np.percentile(roi, 95))
        mean_dark = float(p95 - roi.mean())
        diff_l1 = float(np.abs(roi[1:] - roi[:-1]).mean())
        grad = float(
            0.5 * (
                np.abs(roi[:, :, 1:] - roi[:, :, :-1]).mean()
                + np.abs(roi[:, 1:, :] - roi[:, :-1, :]).mean()
            )
        )
        thr = p95 - 30.0
        vafs = [
            ndimage.binary_fill_holes(ndimage.binary_closing(roi[t] < thr, iterations=2)).mean()
            for t in range(0, T, 3)
        ]
        vaf = float(np.mean(vafs))
        ds = roi[:, ::4, ::4]
        ds0 = ds - ds.mean(axis=(1, 2), keepdims=True)
        Fmean = (np.abs(np.fft.rfft2(ds0)) ** 2).mean(axis=0)
        fy = np.fft.fftfreq(ds0.shape[1])[:, None]
        fx = np.fft.rfftfreq(ds0.shape[2])[None, :]
        kr = np.sqrt(fx ** 2 + fy ** 2)
        ratio_lh = float(
            Fmean[(kr > 0.01) & (kr <= 0.06)].mean()
            / (Fmean[(kr > 0.12) & (kr <= 0.35)].mean() + 1e-6)
        )
        mat = ds.reshape(T, -1)
        mat = mat - mat.mean(axis=0, keepdims=True)
        _, sv, _ = np.linalg.svd(mat, full_matrices=False)
        Da = float(sv[0] / np.sqrt(T))
        pc5 = float(np.sqrt(np.sum(sv[:5] ** 2) / T))
        phys_idx = float(np.sqrt(ratio_lh) * np.sqrt(pc5))
        out[cid] = {
            "p95": round(p95, 2),
            "mean_dark": round(mean_dark, 3),
            "vaf": round(vaf, 4),
            "diff_l1": round(diff_l1, 3),
            "grad": round(grad, 3),
            "ratio_lh": round(ratio_lh, 3),
            "Da": round(Da, 2),
            "pc5": round(pc5, 2),
            "phys_idx": round(phys_idx, 3),
        }
    return out


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    assets_dir = TASK_DIR / "environment" / "assets"
    tests_dir = TASK_DIR / "tests"
    auth_dir = TASK_DIR / "authoring"
    assets_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)
    auth_dir.mkdir(parents=True, exist_ok=True)

    rig_a_mp4 = assets_dir / "rig_a.mp4"
    rig_b_mp4 = assets_dir / "rig_b.mp4"

    # Rig A: 100s playback (3000 native frames), stride 20 -> 150 frames
    rows_a, thumbs_a = build_rig_video("RIG_A", "SSi-HFE", RIG_A_CLIPS, "0", "100", 20, rig_a_mp4, crf=26)
    # Rig B: 200s contiguous playback (6000 native frames starting at t=100s), stride 40 -> 150 frames
    rows_b, thumbs_b = build_rig_video("RIG_B", "FCu-H2O", RIG_B_CLIPS, "100", "200", 40, rig_b_mp4, crf=24)

    manifest_path = assets_dir / "clip_manifest.csv"
    all_rows = rows_a + rows_b
    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    # Save audit contact sheet
    tw, th = 260, 260
    grid = Image.new("RGB", (7 * tw, 2 * th), (15, 15, 15))
    for i, im in enumerate(thumbs_a):
        grid.paste(im.resize((tw, th)), (i * tw, 0))
    for i, im in enumerate(thumbs_b):
        grid.paste(im.resize((tw, th)), (i * tw, th))
    grid.save(auth_dir / "audit_frames.png")

    # Build tests/gt.json
    gt = {
        "rig_a_ascending_order": ["A_TEST_02", "A_TEST_04", "A_TEST_01", "A_TEST_03"],
        "rig_b_ascending_order": ["B_TEST_03", "B_TEST_04", "B_TEST_01", "B_TEST_02"],
        "film_boiling_clip": "B_TEST_02",
        "heater_power_w": {
            "A_TEST_01": 30.0,
            "A_TEST_02": 12.0,
            "A_TEST_03": 36.0,
            "A_TEST_04": 24.0,
            "B_TEST_01": 150.0,
            "B_TEST_03": 30.0,
            "B_TEST_04": 60.0,
        },
        "tolerances": {
            "mre_max_pct": 12.0,
            "max_clip_rel_err_pct": 20.0,
        },
        "source_ground_truth": {
            "dataset": "UARK-NED3/PoolBoiling-HighSpeedVideo",
            "dryad_doi": "10.5061/dryad.kh18932mw",
            "paper_doi": "10.1016/j.ijheatmasstransfer.2025.127894",
            "license": "CC0-1.0",
            "rig_a_regime": "SSi-HFE",
            "rig_b_regime": "FCu-H2O",
            "rig_b_film_boiling_power_w": 220.0,
        },
    }
    with open(tests_dir / "gt.json", "w", encoding="utf-8") as f:
        json.dump(gt, f, indent=2)
        f.write("\n")

    # Verify directly on final encoded MP4s
    feats_a = extract_features_from_encoded(rig_a_mp4, rows_a, crop_y=720)
    feats_b = extract_features_from_encoded(rig_b_mp4, rows_b, crop_y=480)

    def eval_reg(feats, cal_map, test_map, feat_name):
        cals_sorted = sorted(cal_map.items(), key=lambda kv: kv[1])
        xs = np.array([feats[k][feat_name] for k, _ in cals_sorted])
        ys = np.array([v for _, v in cals_sorted])
        mono_cal = bool(np.all(np.diff(xs) > 0))
        preds = {}
        errs = []
        for cid, true_w in test_map.items():
            pw = float(np.interp(feats[cid][feat_name], xs, ys)) if mono_cal else 0.0
            preds[cid] = round(pw, 2)
            errs.append(abs(pw - true_w) / true_w * 100.0)
        pred_order = sorted(test_map.keys(), key=lambda cid: feats[cid][feat_name])
        true_order = sorted(test_map.keys(), key=lambda cid: test_map[cid])
        return {
            "mono_cal": mono_cal,
            "rank_ok": pred_order == true_order,
            "mre_pct": round(float(np.mean(errs)), 2) if mono_cal else 999.0,
            "max_err_pct": round(float(np.max(errs)), 2) if mono_cal else 999.0,
            "preds": preds,
        }

    cal_a = {"A_CAL_1": 6.0, "A_CAL_2": 18.0, "A_CAL_3": 42.0}
    test_a = {"A_TEST_01": 30.0, "A_TEST_02": 12.0, "A_TEST_03": 36.0, "A_TEST_04": 24.0}
    cal_b = {"B_CAL_1": 15.0, "B_CAL_2": 100.0, "B_CAL_3": 200.0}
    test_b_nuc = {"B_TEST_01": 150.0, "B_TEST_03": 30.0, "B_TEST_04": 60.0}

    bench = {"rig_a": {}, "rig_b_nucleate": {}}
    print("\n=== FINAL ENCODED ASSET BENCHMARK ===")
    print(f"rig_a.mp4: {rig_a_mp4.stat().st_size / (1024*1024):.2f} MiB | sha256={sha256_file(rig_a_mp4)[:16]}...")
    print(f"rig_b.mp4: {rig_b_mp4.stat().st_size / (1024*1024):.2f} MiB | sha256={sha256_file(rig_b_mp4)[:16]}...")
    print(f"TOTAL ASSETS: {(rig_a_mp4.stat().st_size + rig_b_mp4.stat().st_size) / (1024*1024):.2f} MiB")

    for fn in ["mean_dark", "vaf", "diff_l1", "grad", "Da", "pc5", "ratio_lh", "phys_idx"]:
        ra = eval_reg(feats_a, cal_a, test_a, fn)
        rb = eval_reg(feats_b, cal_b, test_b_nuc, fn)
        bench["rig_a"][fn] = ra
        bench["rig_b_nucleate"][fn] = rb
        print(f"  {fn:10s} | RigA: rank={str(ra['rank_ok']):5s} MRE={ra['mre_pct']:6.2f}% Max={ra['max_err_pct']:6.2f}% | RigB: rank={str(rb['rank_ok']):5s} MRE={rb['mre_pct']:6.2f}% Max={rb['max_err_pct']:6.2f}%")

    # Combined phys_idx score across all 7 nucleate clips
    pa = bench["rig_a"]["phys_idx"]["preds"]
    pb = bench["rig_b_nucleate"]["phys_idx"]["preds"]
    all_errs = [abs(pa[k] - v) / v * 100.0 for k, v in test_a.items()] + [
        abs(pb[k] - v) / v * 100.0 for k, v in test_b_nuc.items()
    ]
    print(f"\nPRINCIPLED SOLVER (phys_idx) ALL 7 NUCLEATE CLIPS: MRE={np.mean(all_errs):.2f}%, MaxRE={np.max(all_errs):.2f}%")
    print("Rig B film boiling check (B_TEST_02 vs B_CAL_1=15W):", feats_b["B_TEST_02"], "vs", feats_b["B_CAL_1"])

    summary = {
        "rig_a_bytes": rig_a_mp4.stat().st_size,
        "rig_b_bytes": rig_b_mp4.stat().st_size,
        "rig_a_sha256": sha256_file(rig_a_mp4),
        "rig_b_sha256": sha256_file(rig_b_mp4),
        "features_rig_a": feats_a,
        "features_rig_b": feats_b,
        "baselines": bench,
        "phys_idx_combined_mre_pct": round(float(np.mean(all_errs)), 2),
        "phys_idx_combined_max_err_pct": round(float(np.max(all_errs)), 2),
    }
    with open(auth_dir / "asset_verification.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print("BUILD COMPLETE.")


if __name__ == "__main__":
    main()
