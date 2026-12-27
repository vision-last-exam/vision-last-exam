"""Render the selected four-way mixtures, one mono track and four mouth tiles each."""
import argparse
import hashlib
import json
from pathlib import Path

import av
import numpy as np

RATE = 44100
PANELS = ("TL", "TR", "BL", "BR")
CENTERS = {"s1": (157,209), "s2": (176,204), "s3": (181,207), "s4": (168,216)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path, center):
    x, y = center
    with av.open(str(path)) as src:
        frames = list(src.decode(video=0))
        assert len(frames) == 75 and all(abs(f.time-i/25) < .001 for i, f in enumerate(frames))
        rgb = np.stack([f.to_ndarray(format="rgb24")[y-32:y+32,x-56:x+56] for f in frames])
        assert rgb.shape == (75,64,112,3)
    with av.open(str(path)) as src:
        records = list(src.decode(audio=0))
        assert all(r.sample_rate == RATE and r.format.name == "s16p" for r in records)
        assert abs(records[0].time) < .001
        wave = np.concatenate([r.to_ndarray().mean(0) for r in records])
        assert 2.92*RATE <= len(wave) <= 3*RATE
    wave -= wave.mean()
    wave /= np.sqrt((wave**2).mean())
    return rgb, np.pad(wave, (0,3*RATE-len(wave)))


def encode(out, tracks):
    images, waves = zip(*tracks, strict=True)
    grid = np.concatenate([np.concatenate(images[k:k+2], axis=2) for k in (0,2)], axis=1)
    mono = np.sum(waves, axis=0)
    mono = (mono*(.85/np.max(np.abs(mono)))).astype("float32")
    with av.open(str(out), "w") as dst:
        video = dst.add_stream("libx264", rate=25)
        video.width, video.height = 672,384
        video.pix_fmt = "yuv420p"
        video.thread_count = 2
        video.options = {"crf":"15", "preset":"fast"}
        audio = dst.add_stream("aac", rate=RATE)
        audio.layout = "mono"
        audio.bit_rate = 160000
        for i, pixels in enumerate(grid):
            frame = av.VideoFrame.from_ndarray(pixels, format="rgb24")
            frame = frame.reformat(672,384, format="yuv420p")
            frame.pts = i
            for packet in video.encode(frame):
                dst.mux(packet)
            start = i*(RATE//25)
            samples = mono[None,start:start+RATE//25]
            wave = av.AudioFrame.from_ndarray(samples, format="fltp", layout="mono")
            wave.sample_rate, wave.pts = RATE, start
            for packet in audio.encode(wave):
                dst.mux(packet)
        for stream in (video,audio):
            for packet in stream.encode():
                dst.mux(packet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    records = json.loads(Path(__file__).with_name("sources.json").read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    for clip, row in records.items():
        tracks = []
        for key in PANELS:
            record = row["panels"][key]
            path = args.source / record["path"]
            assert digest(path) == record["sha256"]
            tracks.append(load(path, record["center"]))
        movie = args.output / (clip+".mp4")
        encode(movie, tracks)
        print(clip, digest(movie), "identical" if digest(movie) == row["sha256"] else "re-encoded")


if __name__ == "__main__":
    main()
