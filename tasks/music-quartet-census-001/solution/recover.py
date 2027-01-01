#!/usr/bin/env python3
"""Replay the edition's verified transcription at every sixteenth-note onset."""
from itertools import combinations, product
import json
from pathlib import Path
import sys

BARS = [(20, 39), (40, 57), (63, 74), (81, 98), (99, 118), (119, 138), (139, 153)]


def count(parts, lo, hi):
    out = [0] * 7
    for n in range(lo, hi + 1):
        for t in range(0, 48, 3):
            staves = [[pitch for a, b, pitch in staff if a <= t < b]
                      for staff in parts[str(n)]]
            for pair in combinations(staves, 2):
                for p, q in product(*pair):
                    d = abs(p - q) % 12
                    out[min(d, 12-d)] += 1
    return out


if __name__ == '__main__':
    parts = json.loads(Path(__file__).with_name('parts.json').read_text())
    answer = {f'{page:02}': count(parts, *span) for page, span in enumerate(BARS, 2)}
    (Path(sys.argv[1]) / 'answer.json').write_text(json.dumps(answer) + '\n')
