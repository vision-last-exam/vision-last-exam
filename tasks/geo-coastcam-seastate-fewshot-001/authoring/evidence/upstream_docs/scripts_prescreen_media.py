#!/usr/bin/env python3
"""Zero-API local media & prompt pre-screen helper for VLE reviewers.

Inspects a task directory without executing submitted task code:
1. Summarizes media files (resolution, fps, duration, audio streams, size, motion score).
2. Generates a 3x3 keyframe contact sheet in /tmp for every video asset so a human
   reviewer (or multimodal agent) can inspect visual quality & authenticity in seconds.
3. Runs scripts/audit_prompt_examples.py for literal GT example leaks & periodic labels.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    import audit_prompt_examples as prompt_audit
except Exception:
    prompt_audit = None

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
AUDIO_SUFFIXES = {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac"}


def ffprobe_info(ffprobe: str, path: Path) -> dict | None:
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def motion_score(ffmpeg: str, video_path: Path, duration: float) -> float | None:
    if duration < 1.0:
        return None
    sample_fps = min(1.0, 5.0 / max(duration, 1.0))
    cmd = [
        ffmpeg,
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"fps={sample_fps:.4f},scale=16:16,format=gray",
        "-frames:v",
        "5",
        "-f",
        "rawvideo",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, timeout=20)
    if proc.returncode != 0 or len(proc.stdout) < 256 * 2:
        return None
    raw = proc.stdout
    n = len(raw) // 256
    frames = [raw[i * 256 : (i + 1) * 256] for i in range(n)]
    diffs = [
        sum(abs(a - b) for a, b in zip(frames[i], frames[i + 1])) / 256.0
        for i in range(len(frames) - 1)
    ]
    return max(diffs) if diffs else None


def build_contact_sheet(ffmpeg: str, video_path: Path, duration: float, out_path: Path) -> bool:
    """Render a 3x3 keyframe contact sheet guaranteed to include first & final frames."""
    dur = max(duration, 0.2)
    # 9 timestamps: t=0.05s (first), 7 interior points, t=max(0, dur-0.2s) (final reveal check)
    t_start = min(0.05, dur * 0.05)
    t_end = max(t_start, dur - 0.2)
    timestamps = [
        t_start + (t_end - t_start) * (i / 8.0)
        for i in range(9)
    ]
    with tempfile.TemporaryDirectory() as td:
        frame_paths: list[Path] = []
        for idx, ts in enumerate(timestamps):
            fp = Path(td) / f"f{idx:02d}.jpg"
            cmd = [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                "scale=426:240:force_original_aspect_ratio=decrease,pad=426:240:(ow-iw)/2:(oh-ih)/2:black",
                "-q:v",
                "4",
                str(fp),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            if proc.returncode == 0 and fp.is_file() and fp.stat().st_size > 0:
                frame_paths.append(fp)
        if not frame_paths:
            return False
        # Pad up to 9 frames with the last valid frame if seek near EOF missed a frame
        while len(frame_paths) < 9:
            dup = Path(td) / f"pad{len(frame_paths):02d}.jpg"
            shutil.copyfile(frame_paths[-1], dup)
            frame_paths.append(dup)
        # Rename sequentially for ffmpeg image2 input
        seq_dir = Path(td) / "seq"
        seq_dir.mkdir()
        for i, fp in enumerate(frame_paths[:9], 1):
            shutil.copyfile(fp, seq_dir / f"img_{i:02d}.jpg")
        tile_cmd = [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            str(seq_dir / "img_%02d.jpg"),
            "-vf",
            "tile=3x3:padding=4:margin=4:color=black",
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_path),
        ]
        proc = subprocess.run(tile_cmd, capture_output=True, text=True, timeout=20)
        return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task_dir", type=Path, help="Path to tasks/<task-id>")
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(tempfile.gettempdir()) / "vle-prescreen",
        help="Output directory for generated 3x3 keyframe contact sheets (outside git repo)",
    )
    ap.add_argument("--no-sheets", action="store_true", help="Skip generating contact sheets")
    args = ap.parse_args()

    task_dir = args.task_dir.resolve()
    if not (task_dir / "task.toml").is_file():
        ap.error(f"Not a valid task directory (missing task.toml): {task_dir}")

    print(f"=== VLE Pre-Screen: {task_dir.name} ===")

    # 1. Prompt example & label periodicity audit
    if prompt_audit is not None:
        rep = prompt_audit.inspect_task(task_dir)
        status = "WARN" if (rep.example_lines or rep.periodic_series) else "OK"
        print(
            f"[Prompt Audit] {status} | coverage={rep.coverage} "
            f"| example_leak_lines={rep.example_lines} | periodic_series={rep.periodic_series}"
        )

    # 2. Media inventory & 3x3 keyframe contact sheets
    assets_dir = task_dir / "environment" / "assets"
    if not assets_dir.is_dir():
        print("[Media] No local environment/assets/ directory (may use HF large-asset staging in Dockerfile).")
        return 0

    files = [p for p in sorted(assets_dir.rglob("*")) if p.is_file() and p.name != ".DS_Store"]
    videos = [p for p in files if p.suffix.lower() in VIDEO_SUFFIXES]
    images = [p for p in files if p.suffix.lower() in IMAGE_SUFFIXES]
    audios = [p for p in files if p.suffix.lower() in AUDIO_SUFFIXES]
    total_mb = sum(p.stat().st_size for p in files) / (1024 * 1024)
    print(f"[Assets] {len(files)} files ({total_mb:.2f} MiB): {len(videos)} video(s), {len(images)} image(s), {len(audios)} audio(s)")

    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not videos:
        return 0

    if not args.no_sheets:
        args.out_dir.mkdir(parents=True, exist_ok=True)

    for vf in videos:
        rel = vf.relative_to(task_dir).as_posix()
        size_mb = vf.stat().st_size / (1024 * 1024)
        info = ffprobe_info(ffprobe, vf) if ffprobe else None
        dur = 0.0
        res_s = "?"
        fps_s = "?"
        aud_n = 0
        if info:
            dur = float((info.get("format") or {}).get("duration") or 0.0)
            vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
            astreams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
            aud_n = len(astreams)
            if vstreams:
                res_s = f"{vstreams[0].get('width', '?')}x{vstreams[0].get('height', '?')}"
                fps_s = str(vstreams[0].get("avg_frame_rate") or vstreams[0].get("r_frame_rate") or "?")
        mscore = motion_score(ffmpeg, vf, dur) if ffmpeg else None
        m_txt = f"{mscore:.2f}/255" if mscore is not None else "n/a"
        flag = " [NEAR-STATIC!]" if (mscore is not None and mscore < 0.5) else ""
        print(f"  - {rel}: {size_mb:.2f} MiB | {res_s} | fps={fps_s} | dur={dur:.2f}s | audio_streams={aud_n} | motion={m_txt}{flag}")

        if ffmpeg and not args.no_sheets:
            sheet_name = f"{task_dir.name}__{vf.stem}_3x3.jpg"
            out_path = args.out_dir / sheet_name
            if build_contact_sheet(ffmpeg, vf, dur, out_path):
                print(f"    -> 3x3 contact sheet: {out_path}")
            else:
                print(f"    -> failed to render 3x3 contact sheet for {rel}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
