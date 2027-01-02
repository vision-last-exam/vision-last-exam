"""Ledger reconciliation. Decimal readings and hand actions are viewing notes."""
import json
import sys
import wave
from collections import Counter
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.signal import find_peaks

from witness import frames, ends


def open_video(path):
    return cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])


def tally(gray):
    # Sample the pen strokes just beyond the last printed character
    # in each stock row. Use the blank paper at the right for contrast.
    gray.set(cv.CAP_PROP_POS_FRAMES, 619)
    ok, image = gray.read()
    assert ok
    lengths = [254, 428, 500, 670, 920, 1420, 2050]
    counts = {}
    for length, y in zip(lengths, [89, 97, 106, 115, 123, 132, 141]):
        band = image[y-1:y+2, 146:165, 1].mean(axis=0)
        ink = np.median(band[12:]) - band
        strokes, _ = find_peaks(ink, prominence=10, height=10)
        counts[length] = len(strokes)
    return Counter(counts)


def recount(audio):
    # Transcription checkpoints for the close voice. The other worker's
    # immediate repetitions are confirmations. RMS only checks the windows.
    spoken = [(74, 75.25, 670), (76, 77, 254), (78, 79, 500),
              (79.5, 80.5, 670), (82.25, 83.5, 920), (84.5, 85.5, 920),
              (88.25, 89.75, 1420)]
    with wave.open(str(audio)) as wav:
        pcm = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').astype(float)
        rate = wav.getframerate()
    result = []
    for start, end, length in spoken:
        assert pcm[int(start*rate):int(end*rate)].std() > 25
        result.append(length)
    return result


def recover(black, calls):
    # The caller sweeps right to left across the carpet. In the black
    # view the first item is off at an angle on the right. The last one
    # is the long one nearest the chair legs. See authoring/README.md.
    floor = list(reversed(calls))
    far, near = ends(frames(black))
    print('Far and near end rows', far, near)
    # Excluding the long one added last at left, the four adjacent rails
    # have three nearly common starts and two nearly common farthest ends.
    # The fourth starts later. This identifies the longer pair as the two
    # that were parallel on the floor before the two workers split up.
    assert far[3] > max(far[:3]) and min(near[:2]) > max(near[2:])
    assert floor[1] == floor[2] and floor[2] > floor[3] > floor[4]

    # Trace movements in gray at 11-15 and 18.7-27.2 seconds, and in
    # black at 20-30.5. The second parallel rail goes up for inspection.
    # The first stays. The detached rail returns beside it before the
    # compact piece and the longest one are brought over.
    first_pair = floor[1:3]
    middle = [floor[3], floor[6], floor[4]]
    # Exact ordering within 'middle' has no effect on the discrepancy.
    later = [floor[5], floor[0]]
    return first_pair + middle + [first_pair[1]] + later


def main(workspace):
    cv.setNumThreads(1)
    old = tally(open_video(workspace / 'gray.mp4'))
    calls = recount(workspace / 'black.wav')
    delta = Counter(calls) - old
    assert delta.total() == 1 and not (old - Counter(calls))
    missing, = delta
    events = recover(open_video(workspace / 'black.mp4'), calls)
    print('Tally', old, 'recount', calls)
    assert missing not in events[2:5]
    result = dict(length_mm=missing, placements=[i for i, length in enumerate(events, 1)
                                               if length == missing])
    (workspace / 'answer.json').write_text(json.dumps(result) + '\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
