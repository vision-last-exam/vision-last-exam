#!/usr/bin/env python3
"""Rasterize the original score, retaining every system on each selected page."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from audit import PAGES, TASK, sha256

DIGEST = 'b9bee650a534220d0ac2e48c9a79a516ffe6ca7e80d3a0bb7c3ef0414dcddc8b'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--out', type=Path, help='Write new images here instead of verifying the bundle.')
    args = parser.parse_args()
    assert sha256(args.pdf.read_bytes()).hexdigest() == DIGEST
    with TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        out.mkdir(exist_ok=True, parents=True)
        subprocess.run([
            'pdftoppm', '-f', '2', '-l', '8', '-scale-to', '1630', '-x', '54', '-y', '89',
            '-W', '1044', '-H', '1427', '-gray', '-png', str(args.pdf), str(out/'score')
        ], check=True)
        for pg in PAGES:
            name = f'score-{pg}.png'
            img = Image.open(out/name).convert('RGB')
            assert img.size == (1044, 1427)
            if not args.out:
                bundled = Image.open(TASK/'environment/assets'/name).convert('RGB')
                assert img.size == bundled.size and img.tobytes() == bundled.tobytes(), pg
        print('Rendered seven pages.' if args.out else 'All seven pages match pixel for pixel.')


if __name__ == '__main__':
    main()
