"""Replay final text from the recorded image trials and a coordinate-only baseline."""

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"


def score(raw):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "answer.json").write_text(raw)
        log = work / "logs"
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(log))
        subprocess.run(["bash", ROOT / "tests/test.sh"], cwd=work, check=True, env=env)
        result = json.loads((log / "report.json").read_text())
        if result["reward"] != int((log / "reward.txt").read_text()):
            raise ValueError("Inconsistent score")
        return result


def main():
    records = json.loads(Path(__file__).with_name("trials.json").read_text())
    for path in [ROOT / "instruction.md", ASSETS / "scan.png", ASSETS / "probes.json"]:
        if sha256(path.read_bytes()).hexdigest() != records["sha256"][path.name]:
            raise ValueError(f"Trial input changed: {path.name}")
    for record in records["trials"]:
        report = score(record["response"])
        if report != record["report"]:
            raise ValueError("Score changed")
        print(record["model"], report)

    # A concentric-circle guess uses no image data.
    probes = json.loads((ASSETS / "probes.json").read_text())
    radii = {k: round(math.dist(probes["center"], pt)) for k, pt in probes["points"].items()}
    order = "".join(sorted(radii, key=radii.get))
    print("Coordinates only", score(json.dumps(dict(order=order, radii=radii))))


if __name__ == "__main__":
    main()
