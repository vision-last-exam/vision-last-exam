#!/usr/bin/env python3
"""Locate the reference notes in the published engraving and final image."""
from collections import Counter
from pathlib import Path
import sys
import fitz
from PIL import Image

from hashlib import sha256
from audit import PAGES, TASK, source

PDF = 'b9bee650a534220d0ac2e48c9a79a516ffe6ca7e80d3a0bb7c3ef0414dcddc8b'
HEAD = {'whole': 0xe0a2, 'half': 0xe0a3}
SIGN = {'flat': 0xe260, 'natural': 0xe261, 'sharp': 0xe262, 'double-sharp': 0xe263}
REST = dict(zip(['whole','half','quarter','eighth','16th'], range(0xe4e3, 0xe4e8)))


def inspect(path):
    score = source(path.with_suffix('.mxl'))
    assert sha256(path.read_bytes()).hexdigest() == PDF
    doc = fitz.open(path)
    counts = Counter()
    for page, selected in PAGES.items():
        pdf = doc[int(page) - 1]
        img = Image.open(TASK / 'environment/assets' / f'score-{page}.png').convert('L')
        scale = 1630/pdf.rect.height
        rows = {}
        for drawing in pdf.get_drawings():
            r = drawing['rect']
            if len(drawing['items']) == 5 and 12.4 < r.height < 12.5 and r.width > 20:
                rows.setdefault(round(r.y0, 2), []).append(r)
        yrows = sorted(rows)
        assert len(rows) == 20
        glyphs = [[] for _ in yrows]
        for run in pdf.get_texttrace():
            for code, _, (x, y), _ in run['chars']:
                if code < 0xe000:
                    continue
                def distance(j):
                    rect = rows[yrows[j]][0]
                    d = (y - rect.y0) * 8 / rect.height
                    return abs(d - 4) + 50 * (abs(d - round(d)) > .01)
                idx = min(range(len(yrows)), key=distance)
                glyphs[idx].append((x, code, y, run['size']))
        for idx, y0 in enumerate(yrows):
            player = idx % 4
            first = selected.start + sum(len(rows[yrows[r]]) for r in range(0, idx - player, 4))
            anchor = [38, 38, 32, 26][player]
            for k, r in enumerate(sorted(rows[y0], key=lambda v: v.x0)):
                n = first + k
                if n not in selected:
                    continue
                fifths, m = score[n][player]
                expected, actual = [], []
                rests, signs = Counter(), Counter()
                dots = 0
                spellings, positions = Counter(), Counter()
                for note in m.findall('note'):
                    if note.find('grace') is not None or note.get('print-object') == 'no':
                        continue
                    typ = note.findtext('type','whole')
                    dots += len(note.findall('dot'))
                    if note.find('rest') is not None:
                        rests[REST[typ]] += 1
                        continue
                    step = 'CDEFGAB'.index(note.findtext('pitch/step'))
                    diatonic = 7 * int(note.findtext('pitch/octave')) + step
                    if note.find('chord') is None:
                        expected.append([])
                    expected[-1].append((diatonic,HEAD.get(typ,0xe0a4)))
                    acc = note.findtext('accidental')
                    if acc:
                        signs[SIGN[acc]] += 1
                        spellings[SIGN[acc], diatonic] += 1
                if k == 0:
                    signs[0xe262] += fifths
                if n == 97:
                    signs[0xe261] += 3
                if n == 106:  # cautionary key at end of system
                    signs[0xe262] += 3
                if n == 84 and player == 1:  # grace notes
                    signs[0xe262] += 2
                printed = sorted(g for g in glyphs[idx] if r.x0 <= g[0] < r.x1)
                for x, code, y, size in printed:
                    if code == 0xe05c and player == 3:
                        anchor = 30
                    if code == 0xe062:
                        anchor = 26
                    if code in range(0xe0a2,0xe0a5) and size > 11:
                        height = (r.y0-y)*8/r.height
                        assert abs(height-round(height)) < .01
                        actual.append((anchor+round(height),code))
                        xpix = int(x*scale) - 54
                        ypix = int(y*scale) - 89
                        assert 0 <= xpix < img.width-6 and 3 <= ypix < img.height-4
                        crop = img.crop((xpix, ypix-3, xpix+6, ypix+4))
                        assert sum(z<100 for z in crop.getdata()) >= 5, (n,player,xpix,ypix)
                        counts['heads'] += 1
                    elif code in SIGN.values():
                        signs[code] -= 1
                        pitch = anchor + round((r.y0 - y)*8/r.height)
                        positions[code, pitch] += 1
                        counts['accidentals_and_key_signs'] += 1
                    elif code == 0xe1e7:
                        dots -= 1
                        counts['dots'] += 1
                    elif code in REST.values():
                        rests[code] -= 1
                        counts['rests'] += 1
                cursor = 0
                aligned = []
                for chord in expected:
                    aligned.append(sorted(actual[cursor:cursor+len(chord)]))
                    cursor += len(chord)
                assert cursor == len(actual), (n, player, expected, actual)
                actual = aligned
                assert expected == actual and not any(rests.values()), (n, player)
                assert not any(signs.values()) and not dots, (n, player)
                assert not (spellings - positions), (n, player, spellings - positions)
    print(counts)


if __name__ == '__main__':
    inspect(Path(sys.argv[1]))
