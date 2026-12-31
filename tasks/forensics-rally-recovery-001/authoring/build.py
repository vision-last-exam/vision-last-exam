"""Rebuild the two logs and the independent edit ledger from the CC BY-SA recording."""

import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import av
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

SOURCE = "226250d5ff1234ecf235b462a6aa55f2de1b77f4d2565180e70bca6791dd34c6"
N = 22
rng = random.Random(0x9CAB0814D54E64437EA33DED06600246)


def blocks():
    # Compress away each selected pair's second slot, sample, then restore it.
    pairs = [x + i for i, x in enumerate(sorted(rng.sample(range(14), 7)))]
    rng.shuffle(pairs)
    return pairs


def retain(starts):
    return [k + j for k in starts for j in range(2)]


def plan(out):
    ids = rng.sample(range(N), N)
    links = rng.sample(range(N - 1), N - 1)
    order = []
    for i, j in enumerate(links):
        order.append([ids[i] + 1, j + 1, blocks(), blocks()])
    order.append([ids[-1] + 1])
    (out / "gt.json").write_text(json.dumps({"chain": order}, indent=None) + "\n")
    return order


def read(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SOURCE
    with av.open(str(path)) as video:
        video.streams.video[0].thread_count = 2
        frames = []
        for frame in video.decode(video=0):
            y = frame.to_ndarray(format="gray")
            frames.append(np.stack([y[720:976], y[1072:1328]]))
    with av.open(str(path)) as audio:
        samples = list(audio.decode(audio=0))
        offset = round(samples[0].time * 48000)
        pcm = np.concatenate([f.to_ndarray() for f in samples], axis=1)
    assert len(frames) == 573 and offset == 2592 and pcm.shape == (2, 1051648)
    return np.array(frames), pcm, offset


def make(out, order, frames, pcm, offset):
    # Real channels, no generated masker. Preserve all source windows and labels.
    # Apply the two channel responses BEFORE segmentation so cuts have no filter resets.
    heads = random.Random(0x730FDA4C113857B1)
    pcm = pcm.astype(float)
    pcm[1] = sosfiltfilt(
        butter(4, 2500, fs=48000, btype="highpass", output="sos"), pcm[1]
    )
    # Units in the archive are slots. Playback at 25 fps, 48 kHz.
    for rail, count, n in [("A", 22, 21), ("B", 21, 14)]:
        lo = int(rail == "B")
        wav = out / (rail + ".wav")
        clips = [None] * count
        sounds = [None] * count
        for i, row in enumerate(order[:count]):
            j = row[lo] - 1
            vslot = retain(row[2]) if lo else list(range(21))
            aslot = retain(row[3]) if lo else list(range(21))
            clips[j] = frames[26 * i + np.array(vslot) + 2, lo]
            first = round((26 * (i + lo) + 2) * 12 * 48000 / 313) - offset
            z = (
                pcm[lo, first : first + 21 * 1920]
                .reshape(21, 1920)[aslot]
                .astype(float)
            )
            # Remove short-term level cues. Positive gains retain phase within each cell.
            z = z.reshape(-1, 60)
            z *= 1850 / np.sqrt(np.mean(z * z, axis=1, keepdims=True))
            if lo:
                z = np.stack(
                    [
                        np.roll(block, -heads.randrange(3840))
                        for block in z.reshape(-1, 3840)
                    ]
                )
            assert np.abs(z).max() < 32767
            sounds[j] = np.rint(z).astype("<i2")
        wavfile.write(wav, 48000, np.stack(sounds).ravel())
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-s",
            "1080x256",
            "-r",
            "25",
            "-i",
            "-",
            "-i",
            str(wav),
            "-map_metadata",
            "-1",
            "-fflags",
            "+bitexact",
            "-c:v",
            "libx264",
            "-flags:v",
            "+bitexact",
            "-threads",
            "1",
            "-preset",
            "fast",
            "-crf",
            "13",
            "-pix_fmt",
            "yuv420p",
            "-x264-params",
            f"keyint={n}:min-keyint={n}:scenecut=0:bframes=0:threads=1",
            "-bsf:v",
            "filter_units=remove_types=6",
            "-c:a",
            "pcm_s16le",
            "-flags:a",
            "+bitexact",
            str(out / (rail + ".mov")),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
            for clip in clips:
                for y in clip:
                    z = (y.astype(float) - y.mean()) * (38 / y.std()) + 120
                    proc.stdin.write(np.clip(np.rint(z), 0, 255).astype("u1").tobytes())
            proc.stdin.close()
            assert proc.wait() == 0
        wav.unlink()
        path = out / (rail + ".mov")
        raw = path.read_bytes()
        enc = b"Lavc libx264"
        assert raw.count(enc) == 1
        path.write_bytes(raw.replace(bytes([len(enc)]) + enc, bytes(len(enc) + 1)))


if __name__ == "__main__":
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)
    ledger = plan(dest)
    make(dest, ledger, *read(Path(sys.argv[1])))
