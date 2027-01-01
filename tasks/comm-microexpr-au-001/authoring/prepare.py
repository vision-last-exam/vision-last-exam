"""Rebuild the three local evaluation clips from a user-provided MEVIEW ZIP."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import zipfile

import imageio_ffmpeg

ARCHIVE = "83710110d7cacfac8a4a43cf79321dc46f2d33daa1076c821e8999d1c5fd298a"
# Source, first frame, exclusive end, crop side, left, top, reference SHA-256.
CLIPS = {
    "F": (
        "sub01-1", 42, 65, 520, 406, 80,
        "b911d00d5a23246c2ccd6fd6cea10d1a38b0833854148acdbd0bfba277239ab5",
    ),
    "G": (
        "sub16-2", 37, 63, 500, 678, 24,
        "5cfb2016971e37fb889bc8c5c1196386358fd69a24bdb500392f66bac9e3d88a",
    ),
    "H": (
        "sub06-1", 9, 30, 552, 380, 26,
        "9aa664f017020f9c48b86623ee75f1a4e4789fe2463e41e12c43e3b25de6f8ed",
    ),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if digest(args.archive) != ARCHIVE:
        parser.error("unexpected archive SHA-256")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("choose a new or empty output directory")
    args.output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.archive) as archive, tempfile.TemporaryDirectory() as tmp:
        for key, (source, start, end, side, x, y, expected) in CLIPS.items():
            video = Path(tmp) / "input.mp4"
            video.write_bytes(archive.read(f"me-cuts/cuts/{source}.mp4"))
            out = args.output / f"{key}.mp4"
            filters = (
                f"trim=start_frame={start}:end_frame={end},"
                f"setpts=PTS-STARTPTS,crop={side}:{side}:{x}:{y}"
            )
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(video),
                "-an", "-map_metadata", "-1", "-vf", filters, "-c:v", "libx264",
                "-crf", "10", str(out),
            ], check=True)
            if digest(out) != expected:
                raise SystemExit(f"{key}: different encoding. Check the FFmpeg build.")
            print(f"{key}: matched pilot SHA-256")


if __name__ == "__main__":
    main()
