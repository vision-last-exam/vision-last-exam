"""Repack the released capture. Requires FFmpeg with libx264 on PATH."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile
import zipfile


def export(flight, target):
    archive = flight / "camera_flight-13p-trackRATM.zip"
    times = flight / "csv_raw/camera_flight-13p-trackRATM.csv"
    with times.open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    assert len(records) == 5354
    stamps = [int(r["timestamp"]) for r in records]
    assert all(i < j for i, j in zip(stamps, stamps[1:]))
    common = "-map 0:v:0 -an -sn -dn -map_metadata -1 -map_chapters -1".split()
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as images:
        intermediate = str(Path(tmp) / "capture.mp4")
        names = sorted(n for n in images.namelist() if n.lower().endswith(".jpg"))
        assert [Path(n).name for n in names] == [r["filename"] for r in records]
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-f", "image2pipe",
            "-framerate", "120", "-vcodec", "mjpeg", "-i", "pipe:0", *common,
            "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt601,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "21",
            "-threads", "3", "-x264-params", "threads=3:lookahead-threads=1:rc-lookahead=32",
            "-fps_mode", "passthrough", "-fflags", "+bitexact", "-flags:v", "+bitexact",
            "-movflags", "+faststart", "-n", intermediate,
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
            for name in names:
                p.stdin.write(images.read(name))
            p.stdin.close()
            if p.wait():
                raise RuntimeError("Video encoding failed")
        subprocess.run([
            "ffmpeg", "-v", "error", "-n", "-i", intermediate, *common,
            "-map_metadata:s:v", "-1", "-c:v", "copy", "-bsf:v", "filter_units=remove_types=6",
            "-fflags", "+bitexact", "-movflags", "+faststart", str(target)
        ], check=True)
    print("Exported", len(names), "frames to", target)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("flight", type=Path, help="Extracted flight directory")
    ap.add_argument("target", type=Path, help="New MP4 path")
    args = ap.parse_args()
    export(args.flight, args.target)
