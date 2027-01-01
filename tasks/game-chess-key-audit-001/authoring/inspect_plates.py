#!/usr/bin/env python3
"""Cross-check each transcribed square against the actual cropped plate pixels."""
import ast
import json
from pathlib import Path
import chess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]


def cells():
    games = json.loads((ROOT/'solution/positions.json').read_text())
    # Load just the layout table. Rendering the original PDF is a separate check.
    source = (ROOT/'authoring/render.py').read_text().splitlines()
    layout = ast.literal_eval(next(s[8:] for s in source if s.startswith('ORDER = ')))
    for page, ids in enumerate(layout, 1):
        picture = Image.open(ROOT/f'environment/assets/plate-{page}.png').convert('L')
        im = gaussian_filter(np.asarray(picture, dtype=float), 1.4)
        for tile, game in enumerate(ids):
            board = chess.Board(games[str(game)][0] + ' w - - 0 1')
            for square in chess.SQUARES:
                x, y = square % 8, 7-square//8
                cx = 530*(tile % 2)+259+round((x-3.5)*54.6)
                cy = 780*(tile//2)+464+round((y-3.5)*54.6)
                patch = im[cy-28:cy+28, cx-28:cx+28]
                piece = board.piece_at(square)
                yield game, chess.square_name(square), piece.symbol() if piece else '.', patch


def normalized(images):
    samples = images.reshape(len(images), -1)
    return ((samples-samples.mean(axis=1, keepdims=True))
            / samples.std(axis=1, keepdims=True))


def main():
    rows = list(cells())
    assert len(rows) == 1280
    occupied = [r for r in rows if r[2] != '.']
    contrast = lambda r: r[3][8:48, 8:48].std()
    upper = max(contrast(r) for r in rows if r[2] == '.')
    lower = min(map(contrast, occupied))
    assert upper < 13.5 < lower
    print('Maximum blank and minimum occupied contrast', upper, lower)
    patches = np.stack([r[3] for r in occupied])
    targets = normalized(patches[:, 8:48:2, 8:48:2])
    scores = np.full((len(patches), len(patches)), -np.inf)
    for dx in range(-8, 9):
        for dy in range(-8, 9):
            ref = normalized(patches[:, 8+dy:48+dy:2, 8+dx:48+dx:2])
            scores = np.maximum(scores, (ref @ targets.T)/targets.shape[1])
    ids = [r[0] for r in occupied]
    scores[np.equal.outer(ids, ids)] = -np.inf
    labels = [r[2] for r in occupied]
    same = np.equal.outer(labels, labels)
    true = np.where(same, scores, -np.inf).max(axis=1)
    false = np.where(same, -np.inf, scores).max(axis=1)
    assert np.all(true > false)
    i = int(np.argmin(true-false))
    print('Cross-diagram matches', len(occupied), 'closest case', occupied[i][:3])
    print('Best same and competing correlations', true[i], false[i])


if __name__ == '__main__':
    main()
