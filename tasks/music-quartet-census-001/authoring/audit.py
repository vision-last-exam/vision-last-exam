#!/usr/bin/env python3
"""Audit the notes encoded in the reference against two readings of the edition."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

TASK = Path(__file__).resolve().parents[1]
RANGES = [(20, 39), (40, 57), (63, 74), (81, 98), (99, 118), (119, 138), (139, 153)]
PAGES = {f'{index:02}': range(a, b+1) for index, (a, b) in enumerate(RANGES, 2)}
INCLUDE = {n for bars in PAGES.values() for n in bars}
DIGEST = '1b2a1671dfd441c2ed97ab6f06bf75921c357a2f9e4d7d889e2f5eee7ba434cb'
SIGNS = {'flat': -1, 'natural': 0, 'sharp': 1, 'double-sharp': 2}
LENGTH = {'whole': 48, 'half': 24, 'quarter': 12, 'eighth': 6, '16th': 3}
PC = dict(zip('CDEFGAB', [0, 2, 4, 5, 7, 9, 11]))


def source(path):
    assert sha256(path.read_bytes()).hexdigest() == DIGEST
    root = ET.fromstring(ZipFile(path).read('sq7313978.xml'))
    out = {bar: [] for bar in sorted(INCLUDE)}
    assert len(root.findall('part')) == 4
    for staff, part in enumerate(root.findall('part')):
        page = 1
        for bar in part.findall('measure'):
            if bar.find("print[@new-page='yes']") is not None:
                page += 1
            if bar.find('attributes/divisions') is not None:
                assert bar.findtext('attributes/divisions') == '12'
            if bar.find('attributes/key') is not None:
                fifths = int(bar.findtext('attributes/key/fifths'))
            if bar.find('attributes/time') is not None:
                assert (bar.findtext('attributes/time/beats'), bar.findtext('attributes/time/beat-type')) == ('4', '4')
            if not bar.get('number').isdigit():
                continue
            n = int(bar.get('number'))
            if n >= 154:
                break
            if n not in INCLUDE:
                continue
            assert n in PAGES[f'{page:02}']
            assert len(out[n]) == staff
            out[n].append((fifths, bar))
    assert all(len(rows) == 4 for rows in out.values())
    return out


def timed_events(bar):
    """Concert pitch and time directly from the archive's numeric fields."""
    pos = 0
    events = []
    for e in bar:
        if e.tag == 'backup':
            pos -= int(e.findtext('duration'))
        elif e.tag == 'forward':
            pos += int(e.findtext('duration'))
        elif e.tag == 'note' and e.find('grace') is None:
            length = int(e.findtext('duration'))
            if e.find('chord') is None:
                start = pos
                pos += length
            pitch = e.find('pitch')
            if pitch is not None:
                assert e.get('print-object') != 'no'
                number = 12 * (1 + int(pitch.findtext('octave')))
                number += PC[pitch.findtext('step')] + int(pitch.findtext('alter', '0'))
                assert 0 <= start < start + length <= 48
                events.append([start, start + length, number])
    return events


def read_notation(n, staff, fifths, bar, previous, counts):
    """Infer pitch spellings from printed accidentals and values from notation types."""
    local, ties, result = {}, {}, []
    elapsed = 0
    assert fifths in (0, 3)
    for e in bar.findall('note'):
        if e.get('print-object') == 'no':
            assert e.find('rest') is not None
            continue
        if e.find('grace') is not None:
            assert n == 84 and staff == 1
            counts['grace'] += 1
            continue
        kind = e.findtext('type')
        if kind is None:
            assert e.find("rest[@measure='yes']") is not None
            kind = 'whole'
        length = Fraction(LENGTH[kind])
        for i, dot in enumerate(e.findall('dot')):
            length += Fraction(LENGTH[kind], 2**(i + 1))
        if e.find('time-modification') is not None:
            assert 140 <= n <= 153 and staff == 2 and kind == 'eighth'
            counts['triplet'] += 1
            length *= Fraction(2, 3)
        if e.find('chord') is None:
            start = elapsed
            elapsed += length
        else:
            counts['extra_chord_pitch'] += 1
        if e.find('rest') is not None:
            counts['rest'] += 1
            continue
        letter = e.findtext('pitch/step')
        octave = int(e.findtext('pitch/octave'))
        key = (letter, octave)
        symbol = e.findtext('accidental')
        if symbol:
            local[key] = SIGNS[symbol]
            counts[symbol] += 1
        shift = local.get(key, int(letter in 'FCG'[:fifths]))
        if e.find("notations/tied[@type='stop']") is not None:
            counts['tie_stop'] += 1
            if start == 0 and n - 1 in INCLUDE:
                shift = previous[key]
        if e.find("notations/tied[@type='start']") is not None and start + length == 48:
            ties[key] = shift
        midi = 12 * (octave + 1) + PC[letter] + shift
        result.append([start, start + length, midi])
        counts['heads'] += 1
    assert elapsed == 48, (n, staff, elapsed)
    return result, ties


def tally(ledger):
    totals = {}
    for page, bars in PAGES.items():
        hist = [0] * 7
        for n in bars:
            for left, right in combinations(ledger[n], 2):
                for (a, b, p), (c, d, q) in product(left, right):
                    first, after = max(a, c), min(b, d)
                    weight = max(0, (after+2)//3 - (first+2)//3)
                    hist[min((p-q) % 12, (q-p) % 12)] += weight
        totals[page] = hist
    return totals


def audit(path):
    counts = Counter()
    ledger = {}
    ties = [{} for _ in range(4)]
    for n, staves in source(path).items():
        ledger[n] = []
        for staff, (fifths, bar) in enumerate(staves):
            events = timed_events(bar)
            visible, ties[staff] = read_notation(n, staff, fifths, bar, ties[staff], counts)
            assert visible == events, (n, staff, visible, events)
            ledger[n].append(events)
    print(len(ledger), counts)
    return ledger, tally(ledger)


if __name__ == '__main__':
    ledger, totals = audit(Path(sys.argv[1]))
    print(totals)
    targets = {TASK/'solution'/'parts.json': ledger, TASK/'tests'/'gt.json': totals}
    for path, data in targets.items():
        text = '{\n' + ',\n'.join(f'  "{n}": {json.dumps(v)}' for n, v in data.items()) + '\n}\n'
        if '--write' in sys.argv:
            path.write_text(text)
        else:
            assert path.read_text() == text, path
