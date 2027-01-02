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
    data = load(ROOT / "inspection.json")
    result = {}
    for name in data["specimens"]:
        tray = data["cards"]
        dims = rec[name]
        hits = [key for key in tray if tray[key] == dims]
        assert len(hits) == 1 and hits[0] not in result.values()
        result[name] = hits[0]
    assert len(result) == 21

    (ROOT / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
