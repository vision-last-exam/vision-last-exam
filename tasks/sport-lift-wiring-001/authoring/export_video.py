"""Re-encode both released camera views with FFmpeg 7.1 and libx264."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def export(source, output):
    recordings = {v: source / f"set_0013_{v}.mp4" for v in ("front", "side")}
    for path in recordings.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        for view, path in recordings.items():
            common = [
                "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(path),
                "-map", "0:v:0", "-an", "-map_metadata", "-1", "-map_chapters", "-1",
                "-vf", "scale=720:1280:flags=lanczos", "-pix_fmt", "yuv420p",
                "-c:v", "libx264", "-threads", "5", "-preset", "medium",
                "-b:v", "1700k", "-fps_mode", "passthrough",
            ]
            log = ["-passlogfile", str(Path(scratch) / view)]
            subprocess.run(common + ["-pass", "1"] + log + ["-f", "null", "-"], check=True)
            target = output / f"{view}.mp4"
            subprocess.run(common + ["-pass", "2"] + log +
                           ["-movflags", "+faststart", str(target)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", type=Path, help="Extracted videos directory from Videos.zip")
    parser.add_argument("output", type=Path, help="New directory for both silent MP4 files")
    args = parser.parse_args()
    export(args.videos, args.output)
