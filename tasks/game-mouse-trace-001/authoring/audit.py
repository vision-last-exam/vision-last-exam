"""Check controls against the shipped verifier. Only run outside the agent environment."""
import csv
import itertools
import json
import random
import runpy
from pathlib import Path


TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
verifier = runpy.run_path(str(TASK / "tests" / "evaluate.py"))
truth = verifier["read"](TASK / "tests" / "gt.json")
manifest = json.loads((ASSETS / "manifest.json").read_text())


def check(name, answer, expected):
    result = verifier["grade"](answer, truth)
    print(f"{name:22s} {result['mean_position']:.4f} "
          f"{result['mean_change']:.4f} {result['reward']}")
    assert result["reward"] == expected


def scaled(scale_x, scale_y):
    return {k: [(scale_x*x, scale_y*y) for x, y in path] for k, path in truth.items()}


if __name__ == "__main__":
    print("control                position change reward")
    check("stationary", scaled(0, 0), 0)
    check("exact horizontal only", scaled(1, 0), 0)
    check("gain x1.5", scaled(1.5, 1.5), 1)
    check("gain x3", scaled(3, 3), 0)
    check("one sample late", {k: [p[0]] + p[:-1] for k, p in truth.items()}, 0)
    stretched = {}
    for pair in manifest["pairs"]:
        file = ASSETS / (pair["calibration"] + ".csv")
        with file.open(encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
        for k in pair["clips"]:
            stretched[k] = [
                tuple(float(rows[round(i * (len(rows)-1) / 39)][a]) for a in ("x", "y"))
                for i in range(40)
            ]
    check("replay demonstration", stretched, 0)
    rng = random.Random(2026)
    passed = 0
    for _ in range(1000):
        guess = {}
        for key in truth:
            x = y = 0
            path = [(x, y)]
            for i in range(39):
                x += rng.gauss(0, 250)
                y += rng.gauss(0, 50)
                path.append((x, y))
            guess[key] = path
        passed += verifier["grade"](guess, truth)["reward"]
    print("random walks passed", passed, "of 1000")
    # Keep all four real paths but remove the association with the test videos.
    assignments = list(itertools.permutations(truth.values()))
    passed = sum(verifier["grade"](dict(zip(truth, p)), truth)["reward"] for p in assignments)
    print("unlabeled full tracks passed", passed, "of", len(assignments))
