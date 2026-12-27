"""Recreate the public inputs and the private reference from the pinned archive.

Run with Python 3.11 -I. Only the identification frames and survey protocol
are design inputs; no passage labels, video tracker or answer file are inputs.
"""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile


ZIP_SHA = '037c709c2ce059277c669430b83e9b1fad521c98773be90adc874c91cd0e910d'
PREFIX = 'DIGI4ECO_tracking_dataset/SmartBay2/'
ZONE = (440, 360, 1340, 900)
# Public alias -> (manual CVAT identity, one interior sighting)
CUES = {
    'A': (196, 1822), 'B': (48, 590), 'C': (87, 782), 'D': (31, 210),
    'E': (168, 1405), 'F': (210, 2000), 'G': (114, 1010), 'H': (1, 80),
    'I': (8, 782), 'J': (195, 1822), 'K': (42, 275), 'L': (110, 935),
    'M': (38, 210),
}


def read_source(path):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != ZIP_SHA:
            raise ValueError('Not the pinned Zenodo archive')
    with tempfile.TemporaryDirectory(dir='/tmp', prefix='reef-extract.') as tmp:
        src = Path(tmp)
        with zipfile.ZipFile(path) as z:
            for name in ('video.mp4', 'annotations.xml'):
                (src / name).write_bytes(z.read(PREFIX + name))
        root = ET.parse(src / 'annotations.xml').getroot()
        video = (src / 'video.mp4').read_bytes()
    assert root.findtext('meta/job/size') == '2101'
    tracks = {}
    for track in root.findall('track'):
        assert track.get('source') == 'manual' and track.get('label') == 'Fish'
        boxes = {}
        for box in track.findall('box'):
            if box.get('outside') == '1':
                continue
            t = int(box.get('frame'))
            assert t not in boxes
            coords = tuple(float(box.get(key)) for key in ('xtl', 'ytl', 'xbr', 'ybr'))
            boxes[t] = (coords, box.get('keyframe') == '1', box.get('occluded') == '1')
        tracks[int(track.get('id'))] = boxes
    assert len(tracks) == 301 and sum(map(len, tracks.values())) == 55033
    return tracks, video


def sanitized(video):
    # Only for this hash-pinned MP4. Keep atom sizes, offsets and H.264 bytes.
    # Replace the last child of moov (98-byte udta encoder tag) by free space.
    name = b'\x17AJA Video Media Handler'
    assert video[-98:-90] == b'\x00\x00\x00\x62udta' and video.count(name) == 1
    assert video[44:48] == b'mdat' and video.index(name) > video.rindex(b'moov')
    renamed = video[:-98].replace(name, b'VideoHandler'.ljust(len(name), b'\0'))
    return renamed + video[-98:-94] + b'free' + bytes(90)


def distances(box, zone):
    x0, y0, x1, y1 = box[0]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    l, t, r, b = zone
    return (x - l, y - t, r - x, b - y)


def watch(tag, track, cue, zone):
    def inside(t):
        return min(distances(track[t], zone)) >= 0

    assert inside(cue)
    frame = cue
    while inside(frame - 1):
        frame -= 1
    rows = []
    away = 0
    while frame in track and away < 30:
        here = inside(frame)
        if here != inside(frame - 1):
            # Select the violated inequality on the OUTSIDE sample.
            d = distances(track[frame - int(here)], zone)
            gate, = [g for g, gap in zip('LTRB', d) if gap < 0]
            rows.append([tag, 'IN' if here else 'OUT', gate, frame])
        away = 0 if here else away + 1
        frame += 1
    assert rows[-1][1] == 'OUT'
    if away < 30:
        x0, y0, x1, y1 = track[frame - 1][0]
        assert frame == 2101 or min(x0, y0, 1920 - x1, 1080 - y1) <= 1
    return rows


def ledger(tracks, zone):
    rows = [e for tag, (n, k) in CUES.items() for e in watch(tag, tracks[n], k, zone)]
    return sorted(rows, key=lambda e: e[3])


def check(tracks, rows):
    # These are quality checks, not modifications of the extracted labels.
    guard, corner = [], []
    for tag, direction, gate, t in rows:
        a = tracks[CUES[tag][0]]
        assert a[t - 1][1] and a[t][1]
        assert not any(a[f][2] for f in range(t - 4, t + 4))
        side = 'LTRB'.index(gate)
        for f in (t - 1, t):
            corner.extend(x for i, x in enumerate(distances(a[f], ZONE)) if i != side)
        sign = 1 if direction == 'IN' else -1
        guard.extend((-sign * distances(a[t - 4], ZONE)[side],
                      sign * distances(a[t + 3], ZONE)[side]))
    gap = min(b[3] - a[3] for a, b in itertools.pairwise(rows))
    assert min(guard) >= 15 and min(corner) >= 60 and gap > 6
    print(f'{len(rows)} events; min separation {gap} frames; min guard {min(guard):.2f} px; '
          f'min corner clearance {min(corner):.2f} px')
    worst = 0
    for shifts in itertools.product((-10, 0, 10), repeat=4):
        perturbed = ledger(tracks, [x + dx for x, dx in zip(ZONE, shifts)])
        assert [r[:3] for r in rows] == [r[:3] for r in perturbed]
        worst = max(worst, max(abs(x[3] - y[3]) for x, y in zip(rows, perturbed)))
    print('81 gate perturbations: same event sequence; max change in frames:', worst)
    assert worst <= 3


def main(archive, out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError('Use a fresh output directory')
    tracks, video = read_source(archive)
    census = {}
    for tag, (n, k) in CUES.items():
        track = tracks[n]
        assert len(track) == max(track) - min(track) + 1
        box, manual, hidden = track[k]
        assert manual and not hidden
        census[tag] = [k, *map(round, box)]
    rows = ledger(tracks, ZONE)
    check(tracks, rows)
    assets = out / 'assets'
    assets.mkdir()
    (assets / 'dive.mp4').write_bytes(sanitized(video))
    (assets / 'census.json').write_text(json.dumps(census, indent=2) + '\n', encoding='utf-8')
    (out / 'gt.json').write_text(json.dumps({'events': rows}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
