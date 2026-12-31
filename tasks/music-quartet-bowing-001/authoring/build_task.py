#!/usr/bin/env python3
"""Deterministic, reproducible builder for music-quartet-bowing-001.

Pre-registered selection rule (ZERO solver-score or residual reverse-filtering):
  1. Start from Movement IV (Finale: Adagio-Presto-Adagio) of The Danish String
     Quartet's CC-BY-3.0 performance of Haydn Op. 54, No. 2 (t in [765.0, 1115.0] s).
  2. Detect the canonical locked wide-stage camera framing (4 musicians visible,
     mean L1 distance < 20/255 to reference frame at t=850.0 s in Movement IV)
     and require cut-free contiguous runs >= 4.0 s (keeping 0.5 s safety margin
     on both ends so no frame borders a camera cut).
  3. Greedily slice non-overlapping 3.000 s windows left-to-right from each run.
  4. Apply an objective continuous-playing non-silence gate to remove silent rests
     and page turns: total RMS >= 0.015 and min(1s_RMS) / total_RMS >= 0.45.
  5. Take the first 24 ascending qualifying windows as the candidate pool.
  6. Select the 8 query windows by strict uniform stride-3 indexing
     [0, 3, 6, 9, 12, 15, 18, 21]; the remaining 16 windows serve as interleaved
     same-movement hard decoys.
  7. Shuffle video and audio labels independently with fixed RNG seed 20261231
     (ensuring 0/8 positional/alphabetical matches).
  8. Encode exact-size silent CBR-encoded H.264 MP4s (1280x576, 30 fps
     container / ~25 fps native cadence, cropped 1640x740+120+90, zero audio,
     zero metadata, padded with a zero-filled free box) and exact-size mono
     (-ac 1) loudness-normalized (-16 LUFS) 44.1 kHz 16-bit PCM WAVs
     (exact 132,300 samples = 264,644 bytes each, zero metadata).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOLUTION_DIR = TASK_DIR / "solution"
AUTHORING_DIR = TASK_DIR / "authoring"

MOV4_START_SEC = 765.0
MOV4_DUR_SEC = 350.0  # [765.0, 1115.0] s
REF_OFFSET_SEC = 85.0  # t = 850.0 s in original video (locked wide shot)
CLIP_DUR_SEC = 3.0
CUT_MARGIN_SEC = 0.5
MIN_RUN_SEC = CLIP_DUR_SEC + 2.0 * CUT_MARGIN_SEC  # 4.0 s
RMS_MIN = 0.015
MIN_1S_RATIO_MIN = 0.45
POOL_SIZE = 24
QUERY_INDICES = [0, 3, 6, 9, 12, 15, 18, 21]
RNG_SEED = 20261231
CROP_FILTER = "crop=1640:740:120:90,scale=1280:576:flags=lanczos"
TARGET_VIDEO_BYTES = 1_300_000  # ~1.24 MiB each; 8 clips = 9.92 MiB + 24*0.252 MiB WAV = 15.98 MiB
SAMPLE_RATE = 44100
TARGET_SAMPLES = int(CLIP_DUR_SEC * SAMPLE_RATE)  # 132,300
TARGET_WAV_BYTES = TARGET_SAMPLES * 2 + 44  # 264,644 bytes
TARGET_LUFS = -16.0
SOURCE_URL = "https://upload.wikimedia.org/wikipedia/commons/0/06/The_Danish_String_Quartet_-_Haydn%27s_String_Quartet_No._42_in_C_major%2C_Op._54%2C_No._2%2C_Hob.III-57_%28video%29.webm"
EXPECTED_SOURCE_SHA256_BYTES = 325201900


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_mezzanine(src_webm: Path, work_dir: Path) -> tuple[Path, Path]:
    """Decode Movement IV [765.0, 1115.0] s once using accurate output seek."""
    mez_vid = work_dir / "mov4_mezzanine.mp4"
    mez_wav = work_dir / "mov4_mono_44k.wav"
    if not mez_vid.is_file():
        print(f"Extracting Movement IV mezzanine video ({MOV4_START_SEC}s +{MOV4_DUR_SEC}s)...")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(src_webm),
                "-ss", f"{MOV4_START_SEC:.3f}", "-t", f"{MOV4_DUR_SEC:.3f}",
                "-map", "0:v:0",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
                "-pix_fmt", "yuv420p", "-r", "30", "-fps_mode", "cfr", "-g", "15",
                "-an", str(mez_vid),
            ],
            check=True,
        )
    if not mez_wav.is_file():
        print(f"Extracting Movement IV audio ({MOV4_START_SEC}s +{MOV4_DUR_SEC}s)...")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(src_webm),
                "-ss", f"{MOV4_START_SEC:.3f}", "-t", f"{MOV4_DUR_SEC:.3f}",
                "-map", "0:a:0",
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
                str(mez_wav),
            ],
            check=True,
        )
    return mez_vid, mez_wav


def _find_qualifying_windows(mez_vid: Path, mez_wav: Path) -> list[dict]:
    """Apply the pre-registered locked-camera & non-silence window selection."""
    raw = subprocess.check_output(
        [
            "ffmpeg", "-v", "error", "-i", str(mez_vid),
            "-vf", "fps=2,scale=80:45", "-f", "rawvideo", "-pix_fmt", "gray", "-",
        ]
    )
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 45, 80).astype(np.float32)
    ref_idx = int(REF_OFFSET_SEC * 2)
    ref_frame = frames[ref_idx]

    is_wide = [float(np.mean(np.abs(fr - ref_frame))) < 20.0 for fr in frames]
    runs: list[tuple[float, float]] = []
    start: int | None = 0 if is_wide[0] else None
    for i in range(1, len(is_wide)):
        jump = float(np.mean(np.abs(frames[i] - frames[i - 1]))) > 14.0
        if start is not None and (not is_wide[i] or jump):
            s_sec = start / 2.0
            e_sec = i / 2.0
            if e_sec - s_sec >= MIN_RUN_SEC:
                runs.append((s_sec + CUT_MARGIN_SEC, e_sec - CUT_MARGIN_SEC))
            start = i if is_wide[i] else None
        elif start is None and is_wide[i]:
            start = i
    if start is not None:
        s_sec = start / 2.0
        e_sec = len(is_wide) / 2.0
        if e_sec - s_sec >= MIN_RUN_SEC:
            runs.append((s_sec + CUT_MARGIN_SEC, e_sec - CUT_MARGIN_SEC))

    y, sr = sf.read(str(mez_wav), always_2d=False)
    assert sr == SAMPLE_RATE and y.ndim == 1

    qualifying: list[dict] = []
    rejected: list[dict] = []
    for run_s, run_e in runs:
        t = run_s
        while t + CLIP_DUR_SEC <= run_e + 1e-9:
            i0 = int(round(t * sr))
            i1 = i0 + TARGET_SAMPLES
            if i1 > len(y):
                break
            seg = y[i0:i1]
            rms = float(np.sqrt(np.mean(seg**2)))
            r1 = [float(np.sqrt(np.mean(seg[k * sr : (k + 1) * sr] ** 2))) for k in range(int(CLIP_DUR_SEC))]
            min_ratio = float(min(r1) / (rms + 1e-12))
            rec = {
                "offset_sec": round(t, 3),
                "orig_start_sec": round(MOV4_START_SEC + t, 3),
                "orig_end_sec": round(MOV4_START_SEC + t + CLIP_DUR_SEC, 3),
                "raw_rms": round(rms, 6),
                "min_1s_ratio": round(min_ratio, 4),
            }
            if rms >= RMS_MIN and min_ratio >= MIN_1S_RATIO_MIN:
                qualifying.append(rec)
            else:
                rejected.append(rec)
            t += CLIP_DUR_SEC

    print(f"Movement IV wide runs >= {MIN_RUN_SEC}s: {len(runs)}")
    print(f"Qualifying {CLIP_DUR_SEC:.2f}s windows: {len(qualifying)} (rejected by non-silence gate: {len(rejected)})")
    if len(qualifying) < POOL_SIZE:
        raise RuntimeError(f"Expected >= {POOL_SIZE} qualifying windows, found {len(qualifying)}")
    return qualifying[:POOL_SIZE]


def _encode_silent_cbr_mp4(mez_vid: Path, offset_sec: float, out_path: Path) -> None:
    """Encode a silent, cropped, metadata-stripped, exact-size CBR H.264 MP4."""
    tmp_raw = out_path.with_suffix(".tmp.mp4")
    # Video stream bitrate chosen slightly below target container size so we can pad strictly to TARGET_VIDEO_BYTES
    # 3.0s at 3100 kbps ~ 1,100,000 B + MP4 container overhead (~2 KB) < 1,300,000 B (padded via zero-filled 'free' box)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{offset_sec:.3f}", "-t", f"{CLIP_DUR_SEC:.3f}",
            "-i", str(mez_vid),
            "-vf", CROP_FILTER,
            "-frames:v", "90",
            "-r", "30", "-fps_mode", "cfr",
            "-c:v", "libx264", "-preset", "medium",
            "-b:v", "3100k", "-minrate", "3100k", "-maxrate", "3100k", "-bufsize", "6200k",
            "-x264-params", "nal-hrd=cbr:force-cfr=1:scenecut=0",
            "-pix_fmt", "yuv420p",
            "-an",
            "-map_metadata", "-1", "-map_chapters", "-1",
            "-fflags", "+bitexact",
            "-flags:v", "+bitexact",
            "-metadata:s:v:0", "handler_name=",
            "-movflags", "+faststart",
            str(tmp_raw),
        ],
        check=True,
    )
    raw_bytes = tmp_raw.read_bytes()
    tmp_raw.unlink()
    if len(raw_bytes) > TARGET_VIDEO_BYTES:
        raise RuntimeError(f"Encoded {out_path.name} is {len(raw_bytes)} bytes > {TARGET_VIDEO_BYTES}")
    # Append ISO BMFF 'free' box so every MP4 is strictly byte-identical in length and carries zero metadata
    pad_len = TARGET_VIDEO_BYTES - len(raw_bytes)
    if pad_len < 8:
        raise RuntimeError(f"Insufficient pad headroom ({pad_len} bytes) for MP4 free box")
    free_box = pad_len.to_bytes(4, "big") + b"free" + (b"\x00" * (pad_len - 8))
    out_path.write_bytes(raw_bytes + free_box)
    assert out_path.stat().st_size == TARGET_VIDEO_BYTES


def _encode_mono_loudnorm_wav(mez_wav: Path, offset_sec: float, out_path: Path, tmp_dir: Path) -> dict:
    """Two-pass loudness normalization to -16 LUFS, exact 132,300 samples mono PCM WAV."""
    seg_tmp = tmp_dir / "seg_in.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{offset_sec:.3f}", "-t", f"{CLIP_DUR_SEC:.3f}",
            "-i", str(mez_wav),
            "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
            str(seg_tmp),
        ],
        check=True,
    )
    # Pass 1: measure loudnorm stats
    p1 = subprocess.run(
        [
            "ffmpeg", "-v", "info", "-i", str(seg_tmp),
            "-af", f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    s_idx = p1.stderr.rfind("{")
    e_idx = p1.stderr.rfind("}") + 1
    stats = json.loads(p1.stderr[s_idx:e_idx])
    ln_filter = (
        f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    )
    norm_tmp = tmp_dir / "seg_norm.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(seg_tmp),
            "-af", ln_filter,
            "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
            "-map_metadata", "-1", "-fflags", "+bitexact",
            str(norm_tmp),
        ],
        check=True,
    )
    # Force exact sample count (132,300 samples) and clean 44-byte RIFF/WAVE header (zero LIST/INFO chunks)
    y, sr = sf.read(str(norm_tmp), dtype="int16", always_2d=False)
    assert sr == SAMPLE_RATE and y.ndim == 1
    if len(y) > TARGET_SAMPLES:
        y = y[:TARGET_SAMPLES]
    elif len(y) < TARGET_SAMPLES:
        y = np.pad(y, (0, TARGET_SAMPLES - len(y)))
    sf.write(str(out_path), y, SAMPLE_RATE, subtype="PCM_16", format="WAV")
    assert out_path.stat().st_size == TARGET_WAV_BYTES, f"Got {out_path.stat().st_size} != {TARGET_WAV_BYTES}"
    yf = y.astype(np.float64) / 32768.0
    return {
        "input_i_lufs": float(stats["input_i"]),
        "norm_rms": round(float(np.sqrt(np.mean(yf**2))), 6),
        "norm_peak": round(float(np.max(np.abs(yf))), 6),
    }


def _strip_exif_if_available(directory: Path) -> None:
    if os.environ.get("SKIP_EXIFTOOL"):
        return
    # Verify ffprobe reports zero leaking tags (exiftool -overwrite_original breaks byte-size on MP4 if it rewrites atoms)
    for f in sorted(directory.iterdir()):
        if not f.is_file():
            continue
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(f)],
            text=True,
        )
        info = json.loads(out)
        for k, v in (info.get("format", {}).get("tags") or {}).items():
            if k.lower() in {"title", "artist", "comment", "copyright", "location", "creation_time"}:
                raise RuntimeError(f"Metadata tag leaked in {f.name}: {k}={v}")


def _write_solve_sh(gt_matches: dict[str, str]) -> None:
    payload = json.dumps({"matches": gt_matches}, indent=2)
    content = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        'WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$WORKSPACE_DIR"\n\n'
        "cat <<'JSON_EOF' > \"$WORKSPACE_DIR/answer.json\"\n"
        f"{payload}\n"
        "JSON_EOF\n"
    )
    solve_path = SOLUTION_DIR / "solve.sh"
    solve_path.write_text(content, encoding="utf-8")
    solve_path.chmod(0o755)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True, help="Path to full 1080p Danish SQ WebM")
    ap.add_argument("--work-dir", type=Path, default=Path("/Volumes/SSD/tmp/vle_task10/build"))
    args = ap.parse_args()

    src = args.source.resolve()
    if src.stat().st_size != EXPECTED_SOURCE_SHA256_BYTES:
        print(f"WARNING: source size {src.stat().st_size} != expected {EXPECTED_SOURCE_SHA256_BYTES}")
    args.work_dir.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOLUTION_DIR.mkdir(parents=True, exist_ok=True)
    AUTHORING_DIR.mkdir(parents=True, exist_ok=True)

    # Clear previous generated assets
    for old in list(ASSETS_DIR.iterdir()):
        if old.is_file():
            old.unlink()

    mez_vid, mez_wav = _extract_mezzanine(src, args.work_dir)
    pool = _find_qualifying_windows(mez_vid, mez_wav)

    # Fixed independent shuffle into a strict derangement (0/8 positional matches)
    rng = random.Random(RNG_SEED)
    audio_order = list(range(POOL_SIZE))
    rng.shuffle(audio_order)
    audio_labels = [f"audio_{chr(ord('A') + i)}.wav" for i in range(POOL_SIZE)]
    pool_idx_to_audio = {pool_idx: audio_labels[pos] for pos, pool_idx in enumerate(audio_order)}

    # Shuffle query order so video_01..video_08 are neither chronological nor aligned with audio_A..audio_H
    while True:
        query_order = list(QUERY_INDICES)
        rng.shuffle(query_order)
        # Ensure 0/8 positional overlap with audio_A..audio_H (index 0..7)
        if all(pool_idx_to_audio[p] != audio_labels[i] for i, p in enumerate(query_order)):
            # Also ensure not sorted chronologically
            if query_order != sorted(query_order):
                break

    print(f"Encoding {POOL_SIZE} exact-size mono -16 LUFS WAV files...")
    audio_stats: dict[str, dict] = {}
    for pos, pool_idx in enumerate(audio_order):
        label = audio_labels[pos]
        rec = pool[pool_idx]
        st = _encode_mono_loudnorm_wav(mez_wav, rec["offset_sec"], ASSETS_DIR / label, args.work_dir)
        audio_stats[label] = {"pool_idx": pool_idx, **rec, **st, "is_query_target": pool_idx in QUERY_INDICES}
        print(f"  {label}: pool[{pool_idx:02d}] {rec['orig_start_sec']:.1f}-{rec['orig_end_sec']:.1f}s | norm_rms={st['norm_rms']:.4f} peak={st['norm_peak']:.3f}")

    print("Encoding 8 exact-size silent CBR-encoded H.264 MP4 files...")
    video_labels = [f"video_{i:02d}.mp4" for i in range(1, len(QUERY_INDICES) + 1)]
    gt_matches: dict[str, str] = {}
    video_stats: dict[str, dict] = {}
    for i, pool_idx in enumerate(query_order):
        vlabel = video_labels[i]
        alabel = pool_idx_to_audio[pool_idx]
        rec = pool[pool_idx]
        _encode_silent_cbr_mp4(mez_vid, rec["offset_sec"], ASSETS_DIR / vlabel)
        gt_matches[vlabel] = alabel
        video_stats[vlabel] = {"pool_idx": pool_idx, **rec, "sha256": _sha256(ASSETS_DIR / vlabel)}
        print(f"  {vlabel}: pool[{pool_idx:02d}] {rec['orig_start_sec']:.1f}-{rec['orig_end_sec']:.1f}s -> {alabel}")

    _strip_exif_if_available(ASSETS_DIR)

    # Verify byte counts
    total_bytes = sum(p.stat().st_size for p in ASSETS_DIR.iterdir() if p.is_file())
    v_sizes = sorted({(ASSETS_DIR / v).stat().st_size for v in video_labels})
    a_sizes = sorted({(ASSETS_DIR / a).stat().st_size for a in audio_labels})
    assert len(v_sizes) == 1 and v_sizes[0] == TARGET_VIDEO_BYTES
    assert len(a_sizes) == 1 and a_sizes[0] == TARGET_WAV_BYTES

    (TESTS_DIR / "gt.json").write_text(json.dumps({"matches": gt_matches}, indent=2) + "\n", encoding="utf-8")
    _write_solve_sh(gt_matches)

    prov = {
        "task_id": "music-quartet-bowing-001",
        "source_title": "The Danish String Quartet - Haydn's String Quartet No. 42 in C major, Op. 54, No. 2, Hob.III-57 (video)",
        "source_performer": "The Danish String Quartet",
        "source_venue_date": "Tel Aviv Museum of Art, May 2015",
        "source_youtube_id": "dGgmFFMFICc",
        "source_wikimedia_url": SOURCE_URL,
        "source_license": "CC-BY-3.0",
        "source_size_bytes": src.stat().st_size,
        "source_sha256": _sha256(src),
        "composition": "Joseph Haydn (1732-1809), String Quartet No. 42 in C major, Op. 54, No. 2, Hob.III:57, IV. Finale (Adagio - Presto - Adagio) [Public Domain]",
        "selection_rule": {
            "movement_window_sec": [MOV4_START_SEC, MOV4_START_SEC + MOV4_DUR_SEC],
            "camera_template_ref_sec": MOV4_START_SEC + REF_OFFSET_SEC,
            "camera_l1_threshold": 20.0,
            "cut_jump_threshold": 14.0,
            "cut_margin_sec": CUT_MARGIN_SEC,
            "clip_duration_sec": CLIP_DUR_SEC,
            "rms_min": RMS_MIN,
            "min_1s_ratio_min": MIN_1S_RATIO_MIN,
            "pool_size": POOL_SIZE,
            "query_indices_in_pool": QUERY_INDICES,
            "decoy_indices_in_pool": [i for i in range(POOL_SIZE) if i not in QUERY_INDICES],
            "rng_seed": RNG_SEED,
            "reverse_filtering": False,
        },
        "video_spec": {
            "count": len(video_labels),
            "resolution": "1280x576",
            "source_crop": CROP_FILTER,
            "fps": 30,
            "frames": 90,
            "duration_sec": CLIP_DUR_SEC,
            "native_cadence_note": "Upstream YouTube/Wikimedia source is a 30 fps container carrying ~25 fps native cadence (12-13 baked-in duplicate frames per 90-frame clip; 77-78 unique frames). Deduplicate onto 25 Hz before computing raw motion curves.",
            "encoding_note": "CBR-encoded H.264 padded with a zero-filled trailing ISO BMFF free box to exact 1,300,000 bytes (mdat varies ~24.7 KB across clips).",
            "audio_streams": 0,
            "bytes_each": TARGET_VIDEO_BYTES,
        },
        "audio_spec": {
            "count": len(audio_labels),
            "channels": 1,
            "sample_rate_hz": SAMPLE_RATE,
            "subtype": "PCM_16",
            "target_lufs": TARGET_LUFS,
            "samples_each": TARGET_SAMPLES,
            "duration_sec": CLIP_DUR_SEC,
            "bytes_each": TARGET_WAV_BYTES,
        },
        "total_assets_bytes": total_bytes,
        "total_assets_mib": round(total_bytes / (1024 * 1024), 3),
        "random_guess_chance": "1 / P(24, 8) = 1 / 29654190720 = 3.372e-11",
        "pool": pool,
        "audio_mapping": audio_stats,
        "video_mapping": video_stats,
    }
    (AUTHORING_DIR / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
    print(f"DONE: {total_bytes / (1024 * 1024):.2f} MiB total assets | MP4={TARGET_VIDEO_BYTES} B each | WAV={TARGET_WAV_BYTES} B each")
    return 0


if __name__ == "__main__":
    sys.exit(main())
