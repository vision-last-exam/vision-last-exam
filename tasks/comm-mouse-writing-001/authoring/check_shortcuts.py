"""Probe text recovery from sound or packet sizes without decoding video frames."""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import find_peaks

TASK = Path(__file__).resolve().parents[1]
MEDIA = TASK / "environment/assets/input.mp4"
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
# Relative path lengths for one or two strokes per lowercase letter.
# The scale is estimated from the median duration in each round.
LENGTHS = dict(zip(ALPHABET, [
    (4,), (5,), (2,), (5,), (3,), (3, 1), (5,), (4,), (1, 0.4), (3, 0.4),
    (3, 2), (2,), (5,), (3,), (3,), (4,), (4,), (2,), (2,), (3, 1),
    (3,), (2,), (4,), (1.5, 1.5), (4,), (3,),
]))


def language_model(dictionary):
    # A smoothed character model lets the decoder spell unseen words.
    pairs = {letter: Counter() for letter in "^" + ALPHABET}
    for word in dictionary.read_text(encoding="utf-8").lower().splitlines():
        if word.isascii() and word.isalpha():
            for a, b in zip("^" + word, word + "$"):
                pairs[a][b] += 1
    return {(a, b): -math.log((counts[b] + 1) / (sum(counts.values()) + 27))
            for a, counts in pairs.items() for b in ALPHABET + "$"}


def guess_word(durations, prior):
    # Viterbi over stroke durations and the preceding character.
    states = [{} for _ in range(len(durations) + 1)]
    states[0]["^"] = (0, "")
    for i, options in enumerate(states[:-1]):
        for letter, lengths in LENGTHS.items():
            end = i + len(lengths)
            if end > len(durations):
                continue
            error = sum(math.log(t / size) ** 2 for t, size in zip(durations[i:end], lengths))
            states[end][letter] = min((cost + prior[prev, letter] + 2 * error, text + letter)
                                      for prev, (cost, text) in options.items())
    return min((cost + prior[last, "$"], text) for last, (cost, text) in states[-1].items())[1]


def sound():
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-filter_threads", "1",
        "-i", str(MEDIA), "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "24000",
        "-threads", "1", "-f", "s16le", "-",
    ])
    pcm = np.frombuffer(raw, "<i2").astype(float)
    peaks = np.abs(pcm[:len(pcm) // 240 * 240].reshape(-1, 240)).max(axis=1)
    return np.arange(len(peaks)) / 100, peaks


def packets(stream):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", stream, "-show_packets",
        "-show_entries", "packet=pts_time,size", "-of", "json", str(MEDIA),
    ])
    items = json.loads(raw)["packets"]
    return np.array(sorted((float(p["pts_time"]), int(p["size"])) for p in items)).T


def predict(times, values, floor, prior, audio=False):
    # Long silent or nearly static spans delimit rounds. Drop short title spikes.
    active = np.flatnonzero(values > floor)
    spans = np.split(active, np.flatnonzero(np.diff(times[active]) > 1) + 1)
    answer, counts = {}, []
    for span in spans:
        if times[span[-1]] - times[span[0]] < 1:
            continue
        sl = slice(span[0], span[-1] + 1)
        t, y = times[sl], values[sl]
        threshold = 0.30 * np.percentile(y, 99) if audio else np.percentile(y, 90)
        peaks, _ = find_peaks(y, height=threshold, distance=0.06 / np.median(np.diff(t)))
        # Treat successive peaks as a press and a release. Ignore a trailing singleton.
        pairs = t[peaks[:len(peaks) // 2 * 2]].reshape(-1, 2)
        counts.append(len(pairs))
        lengths = pairs[:, 1] - pairs[:, 0]
        gaps = pairs[1:, 0] - pairs[:-1, 1]
        words = np.split(3 * lengths / np.median(lengths),
                         np.flatnonzero(gaps > 2 * np.median(gaps)) + 1)
        answer[f"round{len(counts)}"] = " ".join(guess_word(w, prior) for w in words)
    if len(answer) != 3:
        raise ValueError("Expected three active spans")
    return answer, counts


def grade(prediction):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "answer.json").write_text(json.dumps(prediction), encoding="utf-8")
        env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=tmp, VLE_PYTHON=sys.executable)
        subprocess.run(["bash", TASK / "tests/test.sh"], env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=30)
        report = json.loads((root / "report.json").read_text())
        if not report["valid_format"] or report["reward"] != int((root / "reward.txt").read_text()):
            raise ValueError("Invalid baseline or inconsistent verifier output")
        return report


if __name__ == "__main__":
    dictionary = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/dict/american-english")
    model = language_model(dictionary)
    # Finish all predictions before invoking the verifier.
    guesses = {
        "audio_only": predict(*sound(), 10, model, audio=True),
        "aac_packet_sizes": predict(*packets("a:0"), 30, model),
        "video_packet_sizes": predict(*packets("v:0"), 150, model),
    }
    result = {"dictionary_sha256": hashlib.sha256(dictionary.read_bytes()).hexdigest()}
    for name, (prediction, counts) in guesses.items():
        result[name] = dict(peak_pairs=counts, prediction=prediction, **grade(prediction))
    print(json.dumps(result, indent=2))
