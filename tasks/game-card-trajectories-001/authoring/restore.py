"""Write reviewer flipbooks from public pixels alone, with no landmark files."""

import json
from pathlib import Path
import sys

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))


def restore(path, folder):
    from decode import chronological

    with av.open(str(path)) as video:
        video.streams.video[0].thread_count = 1
        frames = np.stack([f.to_ndarray() for f in video.decode(video=0)])
    count = 16 if path.stem in "ABCDE" else 24
    order, source = chronological(frames[:, :504], count)
    # One decoded input per output frame, preserving even the edges of each crop.
    # FFV1 avoids further compression loss. The slower clock is for inspection.
    with av.open(str(folder / (path.stem + ".mkv")), "w") as out:
        stream = out.add_stream("ffv1", rate=10)
        stream.width, stream.height = 896, 504
        stream.pix_fmt = "yuv420p"
        stream.thread_count = 1
        for i, k in enumerate(source):
            f = av.VideoFrame.from_ndarray(frames[k], format="yuv420p")
            f.pts = i
            for pkt in stream.encode(f):
                out.mux(pkt)
        for pkt in stream.encode():
            out.mux(pkt)
    return dict(order=order, stored_index=source)


def main(assets, folder, letters="ABCDEFGH"):
    folder.mkdir(parents=True, exist_ok=True)
    for c in letters:
        assert c in "ABCDEFGH"
        mapping = restore(assets / (c + ".mp4"), folder)
        (folder / (c + ".json")).write_text(json.dumps(mapping, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
