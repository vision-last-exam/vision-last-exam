"""Apply tracked top-view label smoothing to the prior task video."""
import json
import subprocess
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

regions = json.loads(Path(__file__).with_name("regions.json").read_text())
video = cv.VideoCapture(sys.argv[1])
encoder = subprocess.Popen([
    "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
    "-s", "640x520", "-r", "30", "-i", "-", "-an", "-c:v", "libx264",
    "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[2],
], stdin=subprocess.PIPE)
for i in range(1380):
    ok, frame = video.read()
    assert ok
    for index, x, y, w, h in regions:
        if index != i or x-w >= 640:
            continue
        roi = frame[y-h:y+h, max(0,x-w):x+w]
        # Smooth only bright material. Do not blend the dark backdrop into the slab.
        mask = (roi[:,:,1] > 60).astype(np.float32)
        weight = cv.GaussianBlur(mask, (0,0), 6)
        avg = cv.GaussianBlur(roi * mask[:,:,None], (0,0), 6)
        filtered = avg / np.maximum(weight[:,:,None], 1e-6)
        roi[mask > 0] = np.rint(filtered[mask > 0]).clip(0,255).astype(np.uint8)
    encoder.stdin.write(frame.tobytes())
encoder.stdin.close()
assert encoder.wait() == 0
