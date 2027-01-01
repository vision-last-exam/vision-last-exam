"""Check packaged recordings and optionally reproduce all four from one local file."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
MANIFEST = json.loads((HERE / "media.json").read_bytes())
SOURCE_SHA256 = "0c19961a3886a3641a10e591e5aa9785dc54131a720eda86d077fe6aa35c5288"
STARTS = {"sample_chain": 252, "chain": 1872}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe(path):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-of", "json", "-show_entries",
        "stream=codec_type,width,height,pix_fmt:frame=best_effort_timestamp_time",
        str(path),
    ])
    info = json.loads(data)
    stream, = info["streams"]
    assert stream["codec_type"] == "video" and stream["pix_fmt"] == "yuv420p"
    return [stream["width"], stream["height"]], [
        float(frame["best_effort_timestamp_time"]) for frame in info["frames"]
    ]


def encode(src, dst, start, filters, crf):
    graph = (f"trim=start_frame={start}:end_frame={start + 600},"
             f"settb=expr=1/30,setpts=N,{filters},setsar=1")
    subprocess.run([
        "ffmpeg", "-nostdin", "-n", "-v", "error", "-threads", "3", "-i", str(src),
        "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", graph, "-fps_mode", "cfr", "-r", "30", "-c:v", "libx264", "-threads", "3",
        "-crf", str(crf), "-preset", "fast", "-pix_fmt", "yuv420p", "-g", "15",
        "-movflags", "+faststart", str(dst),
    ], check=True)


def verify(source=None, output=None):
    if source is not None:
        assert digest(source) == SOURCE_SHA256, "Source encoding differs from the measured recording."
        size, timeline = probe(source)
        output.mkdir(parents=True, exist_ok=True)
        if any(output.iterdir()):
            raise ValueError("Choose an empty output directory outside the task.")
    for stem, start in STARTS.items():
        row = MANIFEST[stem]
        if source is not None:
            assert size == row["source_size"]
            assert [timeline[start], timeline[start + 600]] == row["pts"]
        for path, kind, graph, crf in (
            (ASSETS / (stem + ".mp4"), "game", "video_filter", 15),
            (HERE / (stem + "_pad.mp4"), "controller", "evidence_filter", 0),
        ):
            assert digest(path) == row[kind]["sha256"], path
            dimensions, pts = probe(path)
            assert dimensions == row[kind]["size"] and len(pts) == row["count"] == 600
            assert all(abs(t - i / 30) < 0.000002 for i, t in enumerate(pts))
            if source is not None:
                dest = output / path.name
                encode(source, dest, start, row[graph], crf)
                assert digest(dest) == digest(path), f"Encoding differs for {dest.name}. Check FFmpeg and libx264."
            print(path.name, start, start + 600, "rebuilt" if source is not None else "verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if (args.source is None) != (args.output is None):
        parser.error("Supply both --source and --output, or neither.")
    verify(args.source, args.output)
