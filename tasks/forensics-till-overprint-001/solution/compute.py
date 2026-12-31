"""Recompute the oracle from the independent annotation records."""
import json
import os
from pathlib import Path

ROOT = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
HERE = Path(__file__).resolve().parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def run():
    rec = load(HERE / "records.json")
    journal = load(ROOT / "journal.json")
    result = {}
    for name, data in journal.items():
        both = []
        for side in ("U", "R"):
            key = name + side
            order = sorted(rec[key], key=lambda word: sum(p[1] for p in word["quad"]))
            line = [q["amount"] for q in order]
            assert (len(line), sum(line)) == (data[side]["length"], data[side]["subtotal"])
            result[key] = line
            both.extend(line)
        assert sorted(both) == data["amounts_both"]

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
