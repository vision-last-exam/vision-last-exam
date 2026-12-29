"""Certify global transcription margins and locate the cells excluding rivals.

Use only public assets to infer the labels. Read the answer key afterwards
to cross-check the recovered strings and reproduce the recorded render.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import render

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/"environment/assets"
sys.path.insert(0, str(ROOT/"solution"))
import solve

# Each string is a competing reading, not an extra solver input. For each
# one optimize *all* permitted placements, including different line origins.
RIVALS = {
    "A": ["中国人不骗中国入", "中国人不欺中国人"],
    "B": ["S L 4.I", "S L A 1", "S L A l"],
    "C": ["Attention is oll you need.", "Attention is all you need"],
}


def fit(text, target, glyphs):
    """Minimize peak grayscale error over the layouts of this particular text."""
    chars = text.replace(" ", "")
    spaces = [int(text[i+1] == " ") for i in range(len(text)-1) if text[i] != " "]
    W = len(target)*30
    best = (256, None)
    for top in range(9):
        # A key is the next glyph position and the unrounded ink already
        # present in its first column. Keep the minimum cost prefix per key.
        states = {(x, (0, 0, 0)): (0, x, ()) for x in range(24)}
        for n, ch in enumerate(chars):
            tile = glyphs[ch]
            w = tile.shape[1]
            # Independent white-canvas placement, with no solver tables.
            raw = np.full((90, 120), 255, np.int32)
            phases = {}
            following = {}
            for (x, tail), (peak, start, gaps) in states.items():
                if peak >= best[0] or x+w > W:
                    continue
                col, phase = divmod(x, 30)
                if phase not in phases:
                    raw.fill(255)
                    raw[top:top+64, phase:phase+w] = tile
                    phases[phase] = (255-raw).reshape(3, 30, 4, 30).sum((1, 3)).T
                ink = phases[phase].copy()
                ink[0] += tail
                k = min(4, len(target)-col)
                errors = np.abs((ink[:k]+449)//900-target[col:col+k]).max(axis=1)
                running = np.maximum.accumulate(errors)
                if n == len(chars)-1:
                    if x+w > W-30:
                        score = max(peak, int(running[-1]))
                        if score < best[0]:
                            best = score, dict(left=start, top=top, gaps=list(gaps))
                    continue
                for g in range(7, 14):
                    nxt = x + max(24, w+g) + 24*spaces[n]
                    if nxt >= W:
                        break
                    count = nxt//30-col
                    score = max(peak, int(running[count-1])) if count else peak
                    if score >= best[0]:
                        continue
                    carry = tuple(ink[count]) if count < 4 else (0, 0, 0)
                    key = (nxt, carry)
                    candidate = (score, start, gaps+(g,))
                    if key not in following or candidate < following[key]:
                        following[key] = candidate
            states = following
    distance, layout = best
    assert layout is not None
    observed = 255-target.T
    other = render.compose(glyphs, text, **layout)
    delta = np.abs(observed-other)
    assert int(delta.max()) == distance > 0
    peaks = [dict(row=int(r), column=int(c), observed=int(observed[r, c]),
                  alternative=int(other[r, c])) for r, c in zip(*np.where(delta == distance))]
    return dict(text=text, distance=distance, peak_cells=peaks, layout=layout,
                differing_cells=int(np.count_nonzero(delta)))


def main():
    exact = solve.decode(ASSETS)
    result = solve.unique(exact)
    assert result == json.loads((ROOT/"tests/gt.json").read_bytes())
    layout = json.loads((ROOT/"authoring/layout.json").read_bytes())
    glyphs = render.extract(Image.open(ASSETS/"chart.png"))
    assert len({tile.tobytes() for tile in glyphs.values()}) == len(glyphs) == 3849
    evidence = {}
    for name, label in result.items():
        target = solve.grid(ASSETS/(name+".png"))
        replay = render.compose(glyphs, label, **layout[name])
        assert np.array_equal(replay, 255-target.T)
        rivals = [fit(text, target, glyphs) for text in RIVALS[name]]
        margin = min(r["distance"] for r in rivals)
        # The exhaustive search gave uniqueness at zero. A unit-error
        # witness attains the smallest nonzero distance on an integer grid.
        assert margin == 1
        evidence[name] = dict(grid_columns=len(target), text=label,
                              exact_states=sum(n for _, n in exact[name].values()),
                              min_peak_error=margin, alternatives=rivals)
        if name == "B":
            def total(text):
                return sum(int((255-glyphs[c]).sum()) for c in text if c != " ")/900

            # Move the final glyph to a shared legal origin x=188.
            # At the original x=194 the digit would require an extra block.
            shared = dict(left=11, top=3, gaps=[11, 9, 7])
            variants = [label, label.replace("I", "1"), label.replace("I", "l")]
            samples = {}
            for text in variants:
                alternate = render.compose(glyphs, text, **shared)
                assert alternate.shape == replay.shape
                if text == label:
                    assert np.array_equal(alternate, replay)
                samples[text] = dict(
                    ink=total(text), final_width=glyphs[text[-1]].shape[1],
                    last_column=alternate[:, -1].tolist(),
                )
            assert total(variants[1]) > target.sum() + target.size/2
            evidence[name]["ink_check"] = dict(
                observed=int(target.sum()), max_rounding_error=target.size/2,
                shared_layout=shared, readings=samples,
            )
    print(json.dumps(evidence, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
