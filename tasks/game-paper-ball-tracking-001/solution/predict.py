"""Reference replay from the clear openings and private source annotations."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


# Frame showing the paper and exchanges recorded from the unmasked source.
# Each pair names two current positions, with M denoting the center.
ROUNDS = [
    (90, "LR LM LR MR MR MR LR LM LM MR LR LM LR LM"),
    (815, "LR LM MR LM LR MR LR LM LM LM LM MR LR LM LR LM LR"),
    (1681, "LR LM LM LM MR LR LM LM MR MR LM LR LR LM MR MR LM LM MR LR"),
    (2737, "MR MR LM LR LM LM LM LR MR LR LM LM LM MR LM LR LM LM LM MR LR"),
    (3611, "MR LM LM LM LM MR LM LR LM LR MR MR LR LM LR LM LR"),
]
LABELS = ("left", "center", "right")


def openings(video):
    select = "+".join(f"eq(n,{frame})" for frame, _ in ROUNDS)
    data = subprocess.check_output([
        "ffmpeg", "-v", "error", "-nostdin", "-threads", "1", "-filter_threads", "1",
        "-i", str(video), "-an", "-vf", f"select='{select}',scale=320:180:flags=area",
        "-vsync", "0", "-pix_fmt", "rgb24", "-threads", "1", "-f", "rawvideo", "-",
    ])
    return np.frombuffer(data, np.uint8).reshape(len(ROUNDS), 180, 320, 3)


def track(frame, exchanges):
    # The paper starts below the row, aligned with the cup that covers it.
    opening = frame[80:136, 60:270]
    blue = opening[..., 2].astype(np.int16)
    paper = (blue > 110) & (blue - opening[..., 0] >= 8)
    initial = int(paper.reshape(-1, 3, 70).sum(axis=(0, 2)).argmax())
    cups = [0, 1, 2]
    for pair in exchanges.split():
        a, b = ("LMR".index(slot) for slot in pair)
        cups[a], cups[b] = cups[b], cups[a]
    return LABELS[cups.index(initial)]


def main(workspace):
    frames = openings(workspace / "input.mp4")
    rounds = [track(frame, pairs) for frame, (_, pairs) in zip(frames, ROUNDS)]
    (workspace / "answer.json").write_text(json.dumps({"rounds": rounds}) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
