"""Reconstruct the key from the reviewer reel independently of its JSON timeline."""
import json
from pathlib import Path
import subprocess
import wave

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT/"environment/assets"
REEL = ROOT/"authoring/continuity.mov"
CROPS = {"P": (256, 256, 60), "D": (120, 202, 60), "F": (178, 148, 18)}


def frame_vector(image):
    gray = cv2.cvtColor(image[8:-8, 8:-8], cv2.COLOR_BGR2GRAY)
    return cv2.resize(gray, (34, 14), interpolation=cv2.INTER_AREA).ravel()


def read_frame(cap):
    ok, frame = cap.read()
    assert ok
    return frame


def reconstruct():
    with wave.open(str(MEDIA/"microphone.wav")) as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getnframes()) == (1, 24000, 1200000)
        expected = wav.readframes(wav.getnframes())
    audio = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(REEL), "-map", "0:a:0", "-f", "s16le", "pipe:1"])
    assert audio == expected

    cap = cv2.VideoCapture(str(REEL))
    strips = {name: [] for name in CROPS}
    for _ in range(1500):
        frame = read_frame(cap)
        for name, (x, y, _) in CROPS.items():
            strips[name].append(frame_vector(frame[y:y+128, x:x+288]))
    assert not cap.read()[0]
    cap.release()

    # Untimed offsets are recorded separately for each crop. Bring it back to
    # the nominal field of view before searching all five records and starts.
    framing = json.loads((ROOT/"authoring/framing.json").read_text())
    recovered = [{} for _ in range(5)]
    cap = cv2.VideoCapture(str(MEDIA/"bench.mp4"))
    for name, (_, _, length) in CROPS.items():
        records = np.asarray(strips[name]).reshape(5, 300, -1)
        for k in range(5):
            label = f"{name}{k+1}"
            dx, dy = framing[label]
            transform = np.array([[1., 0., dx], [0., 1., dy]])
            query = np.stack([frame_vector(cv2.warpAffine(read_frame(cap), transform, (288, 128),
                                                          flags=cv2.INTER_LANCZOS4))
                              for _ in range(length)])
            # Search all five continuous clips at every possible whole-exposure start.
            score = np.stack([cv2.matchTemplate(r, query, cv2.TM_SQDIFF)[:, 0]
                              for r in records])/(length*query.shape[1])
            order = np.argsort(score, axis=None)
            s, start = (int(i) for i in np.unravel_index(order[0], score.shape))
            best, runner = score.flat[order[0]], score.flat[order[1]]
            assert runner > best and name not in recovered[s]
            print(f"{label} -> S{s+1} at {start:3d}, MSE {best:.2f} vs {runner:.2f}")
            recovered[s][name] = (label, start)
    assert not cap.read()[0]
    cap.release()
    # Only after locating the crops read the tick log for the sub-frame correction.
    logs = {r["sound"]: r for r in json.loads((ROOT/"authoring/timeline.json").read_text())}
    cycles = {}
    for s, row in enumerate(recovered):
        tag, d = row["P"]
        gap = row["D"][1]-d-60
        assert row["F"][1] == d+60+(gap-18)//2
        log = logs[f"S{s+1}"]
        clock = log["ticks_600hz"]
        assert log["sample"] == 40*clock["origin"]
        for name, field in [("P", "pick_first"), ("F", "flight_first"), ("D", "place_first")]:
            assert log[field]-log["origin"] == row[name][1]
            assert abs(clock[field]-clock["origin"]-20*row[name][1]) <= 2
        cycles[tag] = {"flight": row["F"][0], "place": row["D"][0], "sound": f"S{s+1}",
                       "pickup_sample": 40*(clock["pick_first"]-clock["origin"]),
                       "placement_sample": 40*(clock["place_first"]-clock["origin"])}
    return {"cycles": cycles}


if __name__ == "__main__":
    result = reconstruct()
    assert result == json.loads((ROOT/"tests/gt.json").read_text())
    print("All 15 windows, all clocks and all 1,200,000 audio samples verified.")
