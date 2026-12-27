"""Score all three controls only after predictions have been written."""
import json
from pathlib import Path
import sys

PANELS = ("TL", "TR", "BL", "BR")


def compare(root):
    truth = json.loads((Path(__file__).resolve().parents[1]/"tests/gt.json").read_text())
    for mode in ("sync","cycle","still"):
        answers = json.loads((root/mode/"answer.json").read_text())
        assert set(answers) == set(truth)
        counts = []
        for clip,row in truth.items():
            assert set(answers[clip]) == set(PANELS)
            for i,panel in enumerate(PANELS):
                target = PANELS[i-1] if mode == "cycle" else panel
                expected = row[target].split()
                observed = answers[clip][panel].split()
                counts.append(sum(u == v for u,v in zip(expected,observed,strict=True)))
        print(f"{mode}: {sum(counts)}/240 words, {counts.count(6)}/40 panels")


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
