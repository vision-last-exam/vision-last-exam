#!/usr/bin/env python3
"""Build watermark-free full clips, truncated clips, and concatenated silent input.mp4
for sport-basketball-shot-001, plus gt.json, solve.sh, and generation_params.json.
"""

import argparse
import csv
import json
import os
import random
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np


def ffprobe_info(path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
        "-show_entries", "format=duration",
        "-of", "json",
        str(path),
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    st = data["streams"][0]
    num, den = map(int, st["r_frame_rate"].split("/"))
    return {
        "width": int(st["width"]),
        "height": int(st["height"]),
        "fps": round(num / den, 3),
        "r_frame_rate": st["r_frame_rate"],
        "duration_sec": round(float(data["format"]["duration"]), 3),
    }


def make_title_card(out_mp4: Path, text: str, duration_s: float, width: int, height: int, fps_str: str) -> None:
    png_path = out_mp4.with_suffix(".png")
    img = np.zeros((height, width, 3), dtype=np.uint8)
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 2.4
    thickness = 4
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    org = ((width - tw) // 2, (height + th) // 2)
    cv2.putText(img, text, org, font, scale, (255, 255, 255), thickness, cv2.LINE_AA)
    cv2.imwrite(str(png_path), img)
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-i", str(png_path),
        "-t", f"{duration_s:.3f}",
        "-r", fps_str,
        "-an", "-map_metadata", "-1", "-map_chapters", "-1",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-video_track_timescale", "60000",
        str(out_mp4),
    ], check=True)
    png_path.unlink(missing_ok=True)


def encode_clip(src: Path, dst: Path, start_s: float, dur_s: float, crop_vf: str, width: int, height: int, fps_str: str) -> None:
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{start_s:.3f}",
        "-i", str(src),
        "-t", f"{dur_s:.3f}",
        "-r", fps_str,
        "-an", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", f"{crop_vf},scale={width}:{height}",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-video_track_timescale", "60000",
        "-movflags", "+faststart",
        str(dst),
    ], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", required=True, help="Directory containing raw downloaded source mp4 files")
    ap.add_argument("--out-full-dir", required=True, help="Output directory for clean full-outcome verification clips")
    ap.add_argument("--out-trunc-dir", required=True, help="Output directory for individual truncated clips")
    ap.add_argument("--cut-after-release", type=float, default=0.38, help="Seconds after release to truncate")
    ap.add_argument("--title-card-s", type=float, default=0.60, help="Title card duration before each shot")
    ap.add_argument("--seed", type=int, default=20260420, help="Random seed for shuffling shot order")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", default="60000/1001")
    args = ap.parse_args()

    task_dir = Path(__file__).resolve().parent.parent
    raw_dir = Path(args.raw_dir)
    out_full_dir = Path(args.out_full_dir)
    out_trunc_dir = Path(args.out_trunc_dir)
    out_full_dir.mkdir(parents=True, exist_ok=True)
    out_trunc_dir.mkdir(parents=True, exist_ok=True)

    ann_path = task_dir / "authoring" / "annotations.csv"
    with ann_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    rng = random.Random(args.seed)
    order = list(range(len(rows)))
    rng.shuffle(order)
    shuffled = [rows[i] for i in order]

    assets_dir = task_dir / "environment" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    input_mp4 = assets_dir / "input.mp4"

    segments = []
    answers = {}
    yt_ids = []
    cur_t = 0.0

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        concat_list = tmp / "concat.txt"
        concat_entries = []

        for idx, row in enumerate(shuffled, start=1):
            shot_key = f"shot_{idx:02d}"
            src = raw_dir / row["source_file"]
            if not src.exists():
                raise FileNotFoundError(f"Missing source video: {src}")

            yt_id = row["youtube_id"].strip()
            if yt_id not in yt_ids:
                yt_ids.append(yt_id)

            rel = float(row["release_time_s"])
            pre = float(row["pre_release_s"])
            full_post = float(row["full_post_s"])
            crop_vf = row["crop_vf"].strip()
            outcome = row["outcome"].strip()
            if outcome not in ("make", "miss"):
                raise ValueError(f"Invalid outcome {outcome!r} for {row['clip_id']}")

            start_s = rel - pre
            cut_post = float(row["cut_after_release_s"]) if row.get("cut_after_release_s") else args.cut_after_release
            full_dur = pre + full_post
            trunc_dur = pre + cut_post

            # 1) Export full clean clip (for human verification, kept outside repo)
            full_out = out_full_dir / f"{shot_key}_{row['clip_id']}_{outcome}_full.mp4"
            encode_clip(src, full_out, start_s, full_dur, crop_vf, args.width, args.height, args.fps)

            # 2) Export individual truncated clip (kept outside repo for inspection)
            trunc_out = out_trunc_dir / f"{shot_key}_{row['clip_id']}_truncated.mp4"
            encode_clip(src, trunc_out, start_s, trunc_dur, crop_vf, args.width, args.height, args.fps)

            # 3) Title card + truncated clip for concatenated input.mp4
            card_mp4 = tmp / f"card_{idx:02d}.mp4"
            make_title_card(card_mp4, f"Shot {idx}", args.title_card_s, args.width, args.height, args.fps)
            card_info = ffprobe_info(card_mp4)
            clip_info = ffprobe_info(trunc_out)

            card_start = round(cur_t, 3)
            shot_start = round(cur_t + card_info["duration_sec"], 3)
            shot_end = round(shot_start + clip_info["duration_sec"], 3)
            cur_t = shot_end

            concat_entries.append(card_mp4)
            concat_entries.append(trunc_out)

            answers[shot_key] = outcome
            segments.append({
                "shot_key": shot_key,
                "shot_number": idx,
                "clip_id": row["clip_id"],
                "category": row["category"],
                "title_card_start_sec": card_start,
                "shot_start_sec": shot_start,
                "shot_end_sec": shot_end,
                "clip_duration_sec": clip_info["duration_sec"],
                "pre_release_sec": pre,
                "cut_after_release_sec": cut_post,
            })

        with concat_list.open("w", encoding="utf-8", newline="\n") as f:
            for p in concat_entries:
                p_str = str(p).replace("\\", "/")
                f.write(f"file '{p_str}'\n")

        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-an", "-map_metadata", "-1", "-map_chapters", "-1",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
            "-r", args.fps,
            "-movflags", "+faststart",
            str(input_mp4),
        ], check=True)

    final_info = ffprobe_info(input_mp4)
    size_mib = round(input_mp4.stat().st_size / (1024 * 1024), 3)

    # Write generation_params.json (authoring-only; per-segment category implies the outcome)
    gen_params = {
        "seed": args.seed,
        "default_cut_after_release_sec": args.cut_after_release,
        "title_card_sec": args.title_card_s,
        "total_shots": len(segments),
        "video": {
            **final_info,
            "size_mib": size_mib,
        },
        "segments": segments,
    }
    gen_path = task_dir / "authoring" / "generation_params.json"
    gen_path.write_text(json.dumps(gen_params, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Write tests/gt.json
    tests_dir = task_dir / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    gt = {
        "task_id": "sport-basketball-shot-001",
        "source_platform": "youtube",
        "source_id": ",".join(yt_ids),
        "total_shots": len(answers),
        "min_correct": len(answers),
        "scoring": {
            "mode": "binary_exact_match",
            "allowed_values": ["make", "miss"],
            "case_sensitive": True,
        },
        "answers": answers,
    }
    (tests_dir / "gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Write solution/solve.sh (LF line endings!)
    sol_dir = task_dir / "solution"
    sol_dir.mkdir(parents=True, exist_ok=True)
    ans_json = json.dumps({"shots": answers}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"\n\n'
        "cat <<'EOF' > ${VLE_WORKSPACE_DIR:-/workspace}/answer.json\n"
        f"{ans_json}\n"
        "EOF\n"
    )
    (sol_dir / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")

    print(f"Built {input_mp4} ({final_info['width']}x{final_info['height']} @ {final_info['fps']}fps, {final_info['duration_sec']}s, {size_mib} MiB)")
    print(f"Full clips: {out_full_dir}")
    print(f"Truncated clips: {out_trunc_dir}")
    for seg in segments:
        print(f"  Shot {seg['shot_number']} ({seg['clip_id']}): {seg['shot_start_sec']:.2f}s - {seg['shot_end_sec']:.2f}s")


if __name__ == "__main__":
    main()
