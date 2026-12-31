"""Score published predictions again and exercise two no-content controls."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLIND = ROOT / "authoring/blind"


def grade(path):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, VLE_LOG_DIR=tmp, VLE_WORKSPACE_DIR=str(path))
        subprocess.run(["bash", str(ROOT / "tests/test.sh")], env=env, check=True)
        report = json.loads((Path(tmp) / "report.json").read_text())
        assert int((Path(tmp) / "reward.txt").read_text()) == report["reward"]
        return report


def controls():
    # Use legal, disjoint starts in file order, then reverse the two inventories.
    # There are no other files or sidecars in /workspace.
    for label, ids in [("prompt", range(1, 23)), ("inventory", range(22, 0, -1))]:
        starts = list(range(0, 14, 2))
        data = [[a, b, starts, starts] for a, b in zip(ids, range(1, 22))] + [[ids[-1]]]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "answer.json").write_text(json.dumps(data))
            result = grade(path)
            print(
                label,
                result["valid_format"],
                result["correct_points"],
                result["reward"],
            )
            assert result["valid_format"] and result["reward"] == 0


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    controls()
    log = json.loads((BLIND / "runs.json").read_text())
    assert log["prompt_hash"] == sha(ROOT / "instruction.md")
    for name, digest in log["assets"].items():
        assert digest == sha(ROOT / "environment/assets" / name)
    for label, trial in log["trials"].items():
        path = BLIND / label
        if trial["digest"]:
            assert sha(path / "answer.json") == trial["digest"]
        result = grade(path)
        assert (
            result["reward"] == trial["reward"]
            and result["correct_points"] == trial["points"]
        )
        print(label, result["valid_format"], result["correct_points"], result["reward"])


if __name__ == "__main__":
    main()
