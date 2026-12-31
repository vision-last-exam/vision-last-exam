"""Guided reconstruction. The visual observations below use the released frames."""
import json
import os
import wave
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

cv2.setNumThreads(1)
ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))

# Each row gives the frame, four plate corners going clockwise starting
# immediately before the white label, then the bit contact point (x,y).
# These are approximate readings. Carry covered landmarks from adjacent
# frames along the visible edges. See authoring for the difficult cases.
manual = [
    (8, 207,112, 250,68, 306,105, 268,163, 207,112),
    (118, 190,112, 245,59, 314,108, 259,184, 224,81),
    (207, 179,79, 246,32, 313,88, 246,155, 213,109),
    (314, 172,104, 233,53, 304,106, 242,182, 234,56),
    (388, 131,106, 188,44, 266,89, 208,175, 222,65),
    (457, 178,54, 248,9, 317,66, 256,138, 256,132),
    (544, 130,61, 193,17, 254,68, 191,133, 223,91),
    (687, 118,50, 193,22, 231,81, 150,128, 228,77),
]
powered = [
    (37, 329,47, 334,135, 253,135, 253,38, 258,133),
    (101, 290,48, 300,141, 211,153, 205,46, 258,142),
    (140, 240,48, 268,134, 177,165, 153,56, 263,132),
    (175, 335,94, 344,191, 253,185, 255,82, 260,133),
    (225, 311,19, 313,125, 221,125, 226,20, 229,23),
    (258, 212,10, 237,104, 138,132, 118,24, 220,55),
    (293, 253,124, 263,247, 140,254, 142,124, 253,131),
    (341, 311,118, 302,229, 183,220, 204,100, 260,120),
]


def slots(points):
    corners = points[:4]
    ring = np.stack([corners, (corners+np.roll(corners,-1,axis=0))/2],axis=1)
    dist = np.linalg.norm(ring.reshape(8,2)-points[4],axis=1)
    return int(dist.argmin()), np.sort(dist)[:2]


def positions(movie, obs):
    video = cv2.VideoCapture(str(ws/movie), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS,1])
    route = []
    for index, *xy in obs:
        video.set(cv2.CAP_PROP_POS_FRAMES,index)
        ok, frame = video.read()
        assert ok
        points = np.array(xy).reshape(5,2)
        x,y = np.mean(points[:4],axis=0).astype(int)
        assert np.median(frame[y-5:y+6,x-5:x+6]) < 120
        slot, distances = slots(points)
        print(movie, index, slot, distances)
        route.append(slot)
    video.release()
    assert len(set(route)) == 8
    return route


def whirs(path, threshold=0.6, width=7, gap=2):
    # A conservative lower bound is enough. Ignore extremely short sounds.
    with wave.open(str(path)) as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels()) == (16000,2,1)
        y = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)
    spectrum = abs(np.fft.rfft(y[:len(y)//320*320].reshape(-1,320)*np.hanning(320))) / 160
    high = np.median(spectrum[:,45:125],axis=1)
    mask = ndimage.binary_closing(high > threshold, np.ones(gap+1,dtype=bool))
    return [(s.start/50,s.stop/50) for s, in ndimage.find_objects(ndimage.label(mask)[0])
            if s.stop-s.start >= width]


def solve():
    labels = dict(zip(positions("loosen.mp4", manual), "ABCDEFGH"))
    route = [labels[s] for s in positions("tighten.mp4", powered)]
    # Frames in the movement between contacts, verified by the withdrawal
    # of the tip, including the passage behind the pole.
    edges = [0, 74, 115, 152, 180, 241, 281, 330, 378]
    runs = whirs(ws/"tighten.wav")
    counts = np.histogram([5*(a+b) for a,b in runs],bins=edges)[0]
    print(route, runs, counts)
    return [h for h,n in zip(route,counts) if n>=2]


if __name__ == "__main__":
    (ws/"answer.json").write_text(json.dumps({"holes":solve()})+"\n")
