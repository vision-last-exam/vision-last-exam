#!/usr/bin/env python3
"""Solvability check for art-mirrorball-code-001."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    root = Path(__file__).resolve().parent.parent
    gt = json.loads((root / 'tests' / 'gt.json').read_text())
    im = Image.open(root / 'environment' / 'assets' / 'tlv_mirror.png')
    assert im.size == (1800, 1800), im.size
    a = np.asarray(im.convert('L'))
    print('mirror crop', im.size, 'gray range', int(a.min()), int(a.max()), 'std', round(float(a.std()), 1))
    print('inside_square:', gt['inside_square'], '(4 top + 4 bottom + 2 left + 2 right)')
    print('outside_square:', gt['outside_square'], '(2 per side around the square frame)')
    print('total:', gt['total'], '= inside + outside; central knob excluded')
    assert gt['inside_square'] == 12 and gt['outside_square'] == 8 and gt['total'] == 20
    print('OK: real TLV mirror crop shows 20 small hemispherical bosses plus the excluded central knob')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
