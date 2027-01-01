"""No-video baselines. Replay genuine logs, but guess the signed correspondence."""

import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from video import table


def guesses(text):
    data = json.loads(Path("environment/assets/recorder.json").read_text())
    logs = data.get("logs", data.get("queries"))
    rng = random.Random(hashlib.sha256(text.encode()).digest())
    for label in ["forward identity", "reverse identity", "random correspondence"]:
        order = list(range(1, 2 * len(logs) + 1))
        if label.startswith("reverse"):
            order = [-i for i in reversed(order)]
        if label.startswith("random"):
            rng.shuffle(order)
            order = [i * rng.choice([-1, 1]) for i in order]
        yield label, table(logs, order)


if __name__ == "__main__":
    for name, obj in guesses(Path("instruction.md").read_text()):
        print(name, json.dumps(obj))
