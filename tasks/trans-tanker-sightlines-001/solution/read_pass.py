"""Guided reading of the continuous passage. See roster.tsv for visual checkpoints."""
import csv
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.io.wavfile import read

cv2.setNumThreads(1)
ws = Path(sys.argv[1])
sr, audio = read(ws / "platform.wav")
frames = np.arange(3, 2898)
w = sr // 20
signal = np.stack([audio[t * sr // 50 - w:t * sr // 50 + w] for t in frames])
spectrum = np.fft.rfft(signal * np.hanning(2 * w)[None, :, None], axis=1)
energy = (abs(spectrum[:, 75:91]) ** 2).sum(axis=(1, 2))
peak = int(frames[energy.argmax()])
target = peak + 15 * 50
print("Peak and target frames", peak, target)

with Path(__file__).with_name("roster.tsv").open() as file:
    rows = list(csv.DictReader(file, delimiter="\t"))
train = [row["tag"] for row in rows]
assert len(train) == len(set(train))
video = cv2.VideoCapture(str(ws / "pass.mp4"), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])


def photo(frame):
    video.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, image = video.read()
    assert ok
    return image.astype(float)


def measure(profile, windows):
    return {name: left + int(profile[left:right].argmin())
            for name, left, right in windows}


# Confirm the easily missed THREE adjacent grey hulls between teal and bronze.
# Each has independent rungs, end rings, underframe and roof railing. Their
# distinct flank numbers come into view at frames 1460, 1490 and 1520.
grey = measure(photo(1540)[125:160].mean(axis=(0, 2)), [
    ("slateA", 494, 516), ("slateB", 545, 570), ("slateC", 678, 702)])
assert train[train.index("tealLogo")+1:train.index("bronze")] == list(grey)
print("Grey ladder columns", grey)

# Follow the continuous black ladder rail on the cool blue hull from frame
# 1779, flanked by ochre and the first of two yellows. The ends of the blue
# tank also give narrow vertical edges. Track its rungs, not those edges.
image = photo(target)
lamp = 128 + int(image[205:208, 128:133].max(axis=(0, 2)).argmax())
profile = image[151:174].mean(axis=(0, 2))
marks = measure(profile, [
    ("ochre", 120, 125), ("blueRail", 129, 134), ("yellowA", 138, 143)])
video.release()
print("Lamp and nearby ladder columns", lamp, marks)
winner = min(marks, key=lambda label: abs(marks[label] - lamp))
(ws / "answer.json").write_text(json.dumps({"car": train.index(winner) + 1}) + "\n")
