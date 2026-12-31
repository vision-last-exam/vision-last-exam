"""Prediction from the prompt and non-image data alone. Run from the task root."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "environment" / "assets"


def load(filename):
    return json.loads((A / filename).read_text(encoding="utf-8"))


def run():
    from itertools import combinations
    result = {}
    for key, record in load("journal.json").items():
        pool = record["amounts_both"]
        for ids in combinations(range(len(pool)), record["U"]["length"]):
            if sum(pool[i] for i in ids) != record["U"]["subtotal"]:
                continue
            result[key + "U"] = [pool[i] for i in ids]
            result[key + "R"] = [p for i, p in enumerate(pool) if i not in ids]
            break
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
