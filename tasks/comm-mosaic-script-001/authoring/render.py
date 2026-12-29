"""Render the reference chart from the source font and compose the mosaics.

Run from the task directory. By default use the supplied chart to reproduce
the three targets, independent of any local font or text rendering library.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_SHA256 = "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b"
ALPHABET = "".join(map(chr, range(32, 127))) + "".join(
    bytes((row, col)).decode("gb2312")
    for row in range(0xB0, 0xD8)
    for col in range(0xA1, 0xFA if row == 0xD7 else 0xFF)
)
BLOCK = 30
ADVANCE = 24
DISPLAY = 48


def draw_chart(font_path):
    if hashlib.sha256(font_path.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError("Expected Noto Sans CJK SC Regular 2.004")
    font = ImageFont.truetype(str(font_path), 50, layout_engine=ImageFont.Layout.BASIC)
    out = Image.new("L", (70*64, 55*64), 255)
    draw = ImageDraw.Draw(out)
    assert len(ALPHABET) == len(set(ALPHABET)) == 70*55
    for i, symbol in enumerate(ALPHABET):
        row, col = divmod(i, 70)
        left, top, right, bottom = font.getbbox(symbol, anchor="ms")
        assert -32 <= left <= right <= 32 and -48 <= top <= bottom <= 16
        draw.text((64*col+32, 64*row+48), symbol, 0, font=font, anchor="ms")
    return out


def extract(chart):
    pixels = np.asarray(chart)
    glyphs = {}
    for i, char in enumerate(ALPHABET):
        y, x = divmod(i, 70)
        tile = pixels[64*y:64*y+64, 64*x:64*x+64]
        if char == " ":
            assert tile.min() == 255
            continue
        cols = np.flatnonzero((tile < 255).any(axis=0))
        glyphs[char] = tile[:, cols[0]:cols[-1]+1]
    return glyphs


def compose(glyphs, line, left, top, gaps):
    assert line.strip() == line and "  " not in line
    assert len(gaps) == len(line.replace(" ", ""))-1
    assert 0 <= left < ADVANCE and 0 <= top <= 8
    assert all(7 <= gap <= 13 for gap in gaps)
    x, offsets, steps = left, [], iter(gaps)
    for i, char in enumerate(line):
        if char == " ":
            x += ADVANCE
            continue
        tile = glyphs[char]
        offsets.append((x, tile))
        if i+1 < len(line):
            x += max(ADVANCE, tile.shape[1] + next(steps))
    end = x + tile.shape[1]
    cols = (end + BLOCK - 1)//BLOCK
    canvas = np.full((3*BLOCK, cols*BLOCK), 255, np.uint8)
    for x, tile in offsets:
        canvas[top:top+64, x:x+tile.shape[1]] = tile
    sums = canvas.reshape(3, BLOCK, cols, BLOCK).sum(axis=(1, 3), dtype=np.int32)
    return ((sums + BLOCK**2//2)//BLOCK**2).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="output directory")
    parser.add_argument("--font", type=Path, help="recreate the chart using the original OTF")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    if args.font:
        chart = draw_chart(args.font)
        chart.save(args.directory/"chart.png", compress_level=9)
    else:
        chart = Image.open(ROOT/"environment/assets/chart.png")
    glyphs = extract(chart)
    layout = json.loads((ROOT/"authoring/layout.json").read_text())
    labels = json.loads((ROOT/"tests/gt.json").read_bytes())
    for name, line in labels.items():
        grid = compose(glyphs, line, **layout[name])
        picture = np.repeat(np.repeat(grid, DISPLAY, axis=0), DISPLAY, axis=1)
        Image.fromarray(picture).save(args.directory/(name+".png"))
        print(name, picture.shape[::-1])


if __name__ == "__main__":
    main()
