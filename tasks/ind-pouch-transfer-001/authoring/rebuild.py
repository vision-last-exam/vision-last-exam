"""Rebuild the two camera queues and contact audio from one private, continuous phone recording."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess

import cv2
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, firwin, resample_poly

DIGEST = "af095148c06dfce865763e2196a3ad820dc5b05f6a36170319e514582441b78a"
# Rough framing cues only. Every pick-and-place cycle in this take is included.
PICK_REGION = [211, 919, 1865, 2820, 3747]
RATE, SIZE = 24000, 240000
VIDEO_LEN, MIDDLE_LEN = 60, 18
GAPS = (78, 84, 90, 96, 102)


def permutation(tag):
    result = list(range(5))
    random.Random(DIGEST+tag).shuffle(result)
    return result


def listen(source):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(source), "-map", "0:a:0",
        "-ac", "1", "-ar", "44100", "-f", "f32le", "-",
    ])
    x = np.frombuffer(raw, dtype="<f4")
    # Retain the foil transients above speech. Centered, symmetric filters keep their timing.
    taps = firwin(321, [14000, 19000], pass_zero=False, fs=44100)
    upper = fftconvolve(x, taps, "same")
    audible = 2 * upper * np.cos(2*np.pi*(13000/44100)*np.arange(len(x)))
    return resample_poly(audible, 80, 147)


def encode(target, images, width, height, audio=None):
    streams = ["-an"] if audio is None else [
        "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "pcm_s16le",
    ]
    # A fixed access-unit budget prevents compressed packet lengths from acting
    # as a second timing sensor. Only the reviewer reel uses predictive coding.
    coding = ["-g", "300", "-crf", "22"] if audio is not None else [
        "-g", "1", "-b:v", "4320k", "-maxrate", "4320k", "-minrate", "4320k",
        "-bufsize", "144k", "-x264-params", "nal-hrd=cbr:force-cfr=1:vbv-init=1",
    ]
    args = [
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", "30", "-i", "pipe:0", *streams, "-map_metadata", "-1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-threads", "3",
        *coding, "-bf", "0", "-sc_threshold", "0", str(target),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in images:
            assert frame.shape == (height, width, 3)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


def quiet_pixels(clip):
    """Protect every edge with a change greater than 18 levels in any color plane."""
    return np.ptp(clip, axis=0).max(axis=2) <= 18


def crop_origin(stage, index):
    # Independent subpixel framing per window breaks the camera's small
    # common shift across queues. The framing never moves inside a window.
    rng = random.Random(f"{DIGEST}/crop/{stage}/{index}")
    return [rng.randint(-96, 96)/32 for _ in range(2)]


def rebuild(source, out):
    with source.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != DIGEST:
            raise ValueError("The original recording does not match")
    assets, authoring = out/"environment/assets", out/"authoring"
    out.mkdir(parents=True, exist_ok=False)
    for directory in (assets, authoring, out/"tests"):
        directory.mkdir(parents=True)

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=time_base:packet=pts", "-of", "json", str(source),
    ]))
    assert probe["streams"][0]["time_base"] == "1/600"
    pts = sorted(int(p["pts"]) for p in probe["packets"])
    assert len(pts) == 4069 and pts[0] == 0
    pick, place, flight, sound = map(permutation, ("pick", "place", "inflight", "sound"))
    gaps = [GAPS[i] for i in permutation("gap")]
    delay = random.Random(DIGEST+"trigger").sample(range(49), 5)
    records = []
    audio = listen(source)
    sounds = []
    for n, center in enumerate(PICK_REGION):
        first = center - random.Random(DIGEST+"camera"+str(n)).randint(27, 52)
        origin = first-delay[n]
        sample = (RATE//600)*pts[origin]
        drift = max(abs(pts[origin+j]-pts[origin]-20*j)/600 for j in range(300))
        assert drift < 0.005
        sounds.append(audio[sample:sample+SIZE])
        records.append(dict(pick=f"P{pick.index(n)+1}", place=f"D{place.index(n)+1}",
                            flight=f"F{flight.index(n)+1}", sound=f"S{sound.index(n)+1}",
                            origin=origin, sample=sample, pick_first=first,
                            flight_first=first+VIDEO_LEN+(gaps[n]-MIDDLE_LEN)//2,
                            place_first=first+VIDEO_LEN+gaps[n],
                            max_clock_error_ms=round(1000*drift, 4)))
    for r in records:
        r["ticks_600hz"] = {field: pts[r[field]] for field in
                            ("origin", "pick_first", "flight_first", "place_first")}
    sounds = np.asarray(sounds)
    pcm = np.rint(18000*sounds/np.max(np.abs(sounds))).astype("<i2")
    wavfile.write(assets/"microphone.wav", RATE, pcm[sound].reshape(-1))

    # Keep the same face-free part of the workbench for all reviewer clips.
    wanted = {j for r in records for j in range(r["origin"], r["origin"]+300)}
    video = cv2.VideoCapture(str(source))
    video.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
    seen = {}
    for j in range(len(pts)):
        ok, frame = video.read()
        assert ok and frame.shape == (1920, 1080, 3)
        if j in wanted:
            seen[j] = frame[720:1232, 160:800].copy()
    video.release()

    framing = {}

    def queues():
        for order, field, x, y, count in [
            (pick, "pick_first", 256, 256, VIDEO_LEN),
            (place, "place_first", 120, 202, VIDEO_LEN),
            (flight, "flight_first", 178, 148, MIDDLE_LEN),
        ]:
            for n in order:
                start = records[n][field]
                dx, dy = crop_origin(field, n)
                framing[records[n][field.split("_")[0]]] = [dx, dy]
                transform = np.array([[1., 0., x+dx], [0., 1., y+dy]])
                clip = np.stack([
                    cv2.warpAffine(seen[j], transform, (288, 128),
                                   flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
                    for j in range(start, start+count)
                ])
                # Suppress the source codec's periodic refresh in quiet pixels.
                # Do not blend across moving edges or between different clips.
                quiet = quiet_pixels(clip)
                clip[:, quiet] = np.median(clip[:, quiet], axis=0).astype(np.uint8)
                yield from clip

    encode(assets/"bench.mp4", queues(), 288, 128)
    (authoring/"framing.json").write_text(json.dumps(framing, sort_keys=True, indent=2)+"\n")
    # The reviewer reel restores the gaps and the optical clock for each trace.
    reel = (seen[records[n]["origin"]+k] for n in sound for k in range(300))
    encode(authoring/"continuity.mov", reel, 640, 512, assets/"microphone.wav")
    (authoring/"timeline.json").write_text(json.dumps(records, indent=2)+"\n")
    rows = {r["pick"]: {"place": r["place"], "flight": r["flight"], "sound": r["sound"],
                         "pickup_sample": 40*r["ticks_600hz"]["pick_first"]-r["sample"],
                         "placement_sample": 40*r["ticks_600hz"]["place_first"]-r["sample"]}
            for r in records}
    gt = {"cycles": dict(sorted(rows.items()))}
    (out/"tests/gt.json").write_text(json.dumps(gt, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    rebuild(args.source, args.out)
